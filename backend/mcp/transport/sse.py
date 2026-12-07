"""
backend/mcp/transport/sse.py
SSE (Server-Sent Events) transport for remote MCP servers.
Per ADR-0003: supports HTTP/SSE connections to remote MCP endpoints.
Uses httpx (already in project dependencies) for async HTTP.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx

from backend.mcp.types import JsonRpcRequest, JsonRpcResponse
from backend.mcp.transport.base import BaseTransport
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class SSETransport(BaseTransport):
    """
    Connects to a remote MCP server over HTTP with SSE for server-to-client
    messages and HTTP POST for client-to-server requests.
    """

    def __init__(self, url: str, headers: dict[str, str] | None = None) -> None:
        self._url = url.rstrip("/")
        self._headers = headers or {}
        self._client: httpx.AsyncClient | None = None
        self._connected = False
        self._pending: dict[int | str, asyncio.Future[JsonRpcResponse]] = {}
        self._sse_task: asyncio.Task | None = None
        self._message_endpoint: str | None = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def start(self) -> None:
        """Open the HTTP client and SSE connection."""
        if self._connected:
            return

        self._client = httpx.AsyncClient(
            headers=self._headers,
            timeout=httpx.Timeout(30.0, connect=10.0),
        )
        self._connected = True
        self._sse_task = asyncio.create_task(self._sse_loop())
        logger.info("[SSETransport] Connected to %s", self._url)

    async def stop(self) -> None:
        """Close the HTTP client and SSE stream."""
        self._connected = False

        if self._sse_task and not self._sse_task.done():
            self._sse_task.cancel()
            try:
                await self._sse_task
            except asyncio.CancelledError:
                pass

        if self._client:
            await self._client.aclose()
            self._client = None

        for fut in self._pending.values():
            if not fut.done():
                fut.set_exception(ConnectionError("SSE transport closed"))
        self._pending.clear()
        logger.info("[SSETransport] Stopped")

    # ------------------------------------------------------------------
    # Send
    # ------------------------------------------------------------------
    async def send_request(self, request: JsonRpcRequest) -> JsonRpcResponse:
        """Send a JSON-RPC request via HTTP POST and await the SSE response."""
        if not self._connected or not self._client:
            raise ConnectionError("SSETransport is not connected")

        endpoint = self._message_endpoint or self._url
        loop = asyncio.get_running_loop()
        future: asyncio.Future[JsonRpcResponse] = loop.create_future()
        self._pending[request.id] = future

        try:
            await self._client.post(
                endpoint,
                json=request.model_dump(exclude_none=True),
                headers={"Content-Type": "application/json"},
            )
        except httpx.HTTPError as exc:
            self._pending.pop(request.id, None)
            raise ConnectionError(f"SSE POST failed: {exc}") from exc

        try:
            return await asyncio.wait_for(future, timeout=30.0)
        except asyncio.TimeoutError:
            self._pending.pop(request.id, None)
            raise TimeoutError(
                f"MCP SSE request '{request.method}' (id={request.id}) timed out"
            )

    async def send_notification(
        self, method: str, params: dict[str, Any] | None = None
    ) -> None:
        """Send a JSON-RPC notification via HTTP POST."""
        if not self._connected or not self._client:
            raise ConnectionError("SSETransport is not connected")

        endpoint = self._message_endpoint or self._url
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params

        try:
            await self._client.post(
                endpoint,
                json=message,
                headers={"Content-Type": "application/json"},
            )
        except httpx.HTTPError as exc:
            logger.warning("[SSETransport] Notification failed: %s", exc)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def is_connected(self) -> bool:
        return self._connected and self._client is not None

    # ------------------------------------------------------------------
    # Internal SSE reader
    # ------------------------------------------------------------------
    async def _sse_loop(self) -> None:
        """Read SSE events and dispatch JSON-RPC responses."""
        try:
            async with self._client.stream("GET", self._url) as response:
                async for line in response.aiter_lines():
                    if not self._connected:
                        break
                    if line.startswith("data: "):
                        data_str = line[6:].strip()
                        if not data_str:
                            continue
                        try:
                            data = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue

                        # SSE endpoint discovery
                        if "endpoint" in data:
                            self._message_endpoint = data["endpoint"]
                            logger.info(
                                "[SSETransport] Message endpoint: %s",
                                self._message_endpoint,
                            )
                            continue

                        self._dispatch(data)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.error("[SSETransport] SSE loop error: %s", exc)
        finally:
            self._connected = False

    def _dispatch(self, message: dict) -> None:
        """Route an incoming message to the matching pending future."""
        msg_id = message.get("id")
        if msg_id is not None and msg_id in self._pending:
            future = self._pending.pop(msg_id)
            if not future.done():
                future.set_result(JsonRpcResponse(**message))
        else:
            logger.debug(
                "[SSETransport] Unmatched message: %s",
                message.get("method", f"id={msg_id}"),
            )
