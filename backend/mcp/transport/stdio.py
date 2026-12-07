"""
backend/mcp/transport/stdio.py
Stdio transport for MCP servers spawned as child processes.
Per ADR-0010:
  - Uses asyncio.create_subprocess_exec (never shell=True).
  - Explicit argument vectors.
  - Environment variable allow-listing.
  - Clean process lifecycle with zombie prevention.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

from backend.mcp.types import JsonRpcRequest, JsonRpcResponse
from backend.mcp.transport.base import BaseTransport
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Minimal safe environment keys passed to child processes per ADR-0010.
_ENV_ALLOWLIST = frozenset({
    "PATH", "SYSTEMROOT", "TEMP", "TMP", "HOME", "USERPROFILE",
    "APPDATA", "LOCALAPPDATA", "PROGRAMDATA",
    "COMSPEC", "PATHEXT", "OS", "PROCESSOR_ARCHITECTURE",
})


def _build_child_env(
    extra_env: dict[str, str] | None = None,
) -> dict[str, str]:
    """
    Build a sanitized environment for the child MCP server process.
    Only allow-listed system variables are inherited; everything else
    is injected explicitly from the server configuration.
    """
    env: dict[str, str] = {}
    for key in _ENV_ALLOWLIST:
        val = os.environ.get(key)
        if val is not None:
            env[key] = val
    if extra_env:
        env.update(extra_env)
    return env


class StdioTransport(BaseTransport):
    """
    Manages an MCP server as a child process communicating over stdin/stdout.
    Message framing uses Content-Length headers (LSP-style).
    """

    def __init__(
        self,
        command: str,
        args: list[str] | None = None,
        env: dict[str, str] | None = None,
    ) -> None:
        self._command = command
        self._args = args or []
        self._extra_env = env or {}
        self._process: asyncio.subprocess.Process | None = None
        self._connected = False
        self._pending: dict[int | str, asyncio.Future[JsonRpcResponse]] = {}
        self._reader_task: asyncio.Task | None = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def start(self) -> None:
        """Spawn the child process and start the response reader."""
        if self._connected:
            return

        child_env = _build_child_env(self._extra_env)
        cmd_vector = [self._command] + self._args

        logger.info(
            "[StdioTransport] Spawning: %s",
            " ".join(cmd_vector),
        )

        # ADR-0010: shell=False strictly enforced
        self._process = await asyncio.create_subprocess_exec(
            *cmd_vector,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=child_env,
        )
        self._connected = True
        self._reader_task = asyncio.create_task(self._read_loop())
        logger.info(
            "[StdioTransport] Process started (pid=%s)",
            self._process.pid,
        )

    async def stop(self) -> None:
        """Terminate the child process and clean up resources."""
        self._connected = False

        if self._reader_task and not self._reader_task.done():
            self._reader_task.cancel()
            try:
                await self._reader_task
            except asyncio.CancelledError:
                pass

        if self._process and self._process.returncode is None:
            logger.info(
                "[StdioTransport] Terminating process pid=%s",
                self._process.pid,
            )
            try:
                self._process.terminate()
                try:
                    await asyncio.wait_for(self._process.wait(), timeout=5.0)
                except asyncio.TimeoutError:
                    logger.warning(
                        "[StdioTransport] Process did not exit, killing pid=%s",
                        self._process.pid,
                    )
                    self._process.kill()
                    await self._process.wait()
            except ProcessLookupError:
                pass

        # Fail any pending requests
        for fut in self._pending.values():
            if not fut.done():
                fut.set_exception(
                    ConnectionError("Transport closed before response received")
                )
        self._pending.clear()
        self._process = None
        logger.info("[StdioTransport] Stopped")

    # ------------------------------------------------------------------
    # Send
    # ------------------------------------------------------------------
    async def send_request(self, request: JsonRpcRequest) -> JsonRpcResponse:
        """Send a JSON-RPC request and await the matching response."""
        if not self._connected or not self._process or not self._process.stdin:
            raise ConnectionError("StdioTransport is not connected")

        loop = asyncio.get_running_loop()
        future: asyncio.Future[JsonRpcResponse] = loop.create_future()
        self._pending[request.id] = future

        await self._write_message(request.model_dump(exclude_none=True))

        try:
            return await asyncio.wait_for(future, timeout=30.0)
        except asyncio.TimeoutError:
            self._pending.pop(request.id, None)
            raise TimeoutError(
                f"MCP request '{request.method}' (id={request.id}) timed out"
            )

    async def send_notification(
        self, method: str, params: dict[str, Any] | None = None
    ) -> None:
        """Send a JSON-RPC notification (fire-and-forget)."""
        if not self._connected or not self._process or not self._process.stdin:
            raise ConnectionError("StdioTransport is not connected")

        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        await self._write_message(message)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def is_connected(self) -> bool:
        return self._connected and self._process is not None and self._process.returncode is None

    # ------------------------------------------------------------------
    # Internal I/O
    # ------------------------------------------------------------------
    async def _write_message(self, data: dict) -> None:
        """Write a Content-Length framed JSON message to stdin."""
        assert self._process and self._process.stdin
        body = json.dumps(data).encode("utf-8")
        header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
        self._process.stdin.write(header + body)
        await self._process.stdin.drain()

    async def _read_loop(self) -> None:
        """Continuously read Content-Length framed messages from stdout."""
        try:
            while self._connected and self._process and self._process.stdout:
                message = await self._read_message()
                if message is None:
                    break
                self._dispatch(message)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.error("[StdioTransport] Reader error: %s", exc)
        finally:
            self._connected = False

    async def _read_message(self) -> dict | None:
        """Read a single Content-Length framed message from stdout."""
        assert self._process and self._process.stdout

        # Read headers
        content_length = -1
        while True:
            line = await self._process.stdout.readline()
            if not line:
                return None
            decoded = line.decode("utf-8").strip()
            if not decoded:
                break  # Empty line = end of headers
            if decoded.lower().startswith("content-length:"):
                try:
                    content_length = int(decoded.split(":", 1)[1].strip())
                except ValueError:
                    logger.warning("[StdioTransport] Invalid Content-Length header")

        if content_length < 0:
            return None

        # Read body
        body = await self._process.stdout.readexactly(content_length)
        return json.loads(body.decode("utf-8"))

    def _dispatch(self, message: dict) -> None:
        """Route an incoming message to the matching pending future."""
        msg_id = message.get("id")
        if msg_id is not None and msg_id in self._pending:
            future = self._pending.pop(msg_id)
            if not future.done():
                future.set_result(JsonRpcResponse(**message))
        else:
            logger.debug(
                "[StdioTransport] Unmatched message: %s",
                message.get("method", f"id={msg_id}"),
            )
