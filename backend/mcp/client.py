"""
backend/mcp/client.py
MCP JSON-RPC 2.0 Client implementation.
Per ADR-0003:
  - Implements initialize handshake, ping, tools/list, tools/call.
  - Delegates physical I/O to a BaseTransport (stdio or SSE).
  - Fully async — no asyncio.run() or blocking calls.
"""
from __future__ import annotations

import asyncio
from typing import Any

from backend.mcp.types import (
    InitializeParams,
    InitializeResult,
    JsonRpcRequest,
    McpToolDefinition,
    ToolCallParams,
    ToolCallResult,
    ToolsListResult,
)
from backend.mcp.transport.base import BaseTransport
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class MCPClient:
    """
    High-level MCP protocol client.
    Manages the JSON-RPC 2.0 handshake and request lifecycle
    over a pluggable transport.
    """

    def __init__(self, server_name: str, transport: BaseTransport) -> None:
        self._server_name = server_name
        self._transport = transport
        self._request_id = 0
        self._initialized = False
        self._server_capabilities: dict[str, Any] = {}
        self._server_info: dict[str, str] = {}

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def server_name(self) -> str:
        return self._server_name

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    @property
    def is_connected(self) -> bool:
        return self._transport.is_connected

    @property
    def server_capabilities(self) -> dict[str, Any]:
        return self._server_capabilities

    @property
    def server_info(self) -> dict[str, str]:
        return self._server_info

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def connect(self) -> InitializeResult:
        """
        Start the transport and perform the MCP initialize handshake.
        Returns the InitializeResult from the server.
        """
        await self._transport.start()
        logger.info("[MCPClient:%s] Transport started, initializing...", self._server_name)

        init_params = InitializeParams()
        response = await self._send_request("initialize", init_params.model_dump())

        if response.error:
            raise ConnectionError(
                f"MCP initialize failed: {response.error.message} "
                f"(code={response.error.code})"
            )

        result = InitializeResult(**response.result)
        self._server_capabilities = result.capabilities.model_dump(exclude_none=True)
        self._server_info = result.serverInfo
        self._initialized = True

        # Send initialized notification (required by MCP spec)
        await self._transport.send_notification("notifications/initialized")
        logger.info(
            "[MCPClient:%s] Initialized | server=%s protocol=%s",
            self._server_name,
            self._server_info.get("name", "unknown"),
            result.protocolVersion,
        )
        return result

    async def disconnect(self) -> None:
        """Cleanly shut down the client and transport."""
        self._initialized = False
        await self._transport.stop()
        logger.info("[MCPClient:%s] Disconnected", self._server_name)

    # ------------------------------------------------------------------
    # Protocol methods
    # ------------------------------------------------------------------
    async def ping(self) -> bool:
        """Send a ping request and return True if the server responds."""
        try:
            await self._send_request("ping", {})
            return True
        except Exception as exc:
            logger.warning("[MCPClient:%s] Ping failed: %s", self._server_name, exc)
            return False

    async def list_tools(self) -> list[McpToolDefinition]:
        """
        Request the list of available tools from the MCP server.
        Returns a list of McpToolDefinition objects.
        """
        self._ensure_initialized()
        response = await self._send_request("tools/list", {})

        if response.error:
            raise RuntimeError(
                f"tools/list failed: {response.error.message}"
            )

        result = ToolsListResult(**response.result)
        logger.info(
            "[MCPClient:%s] Discovered %d tools",
            self._server_name,
            len(result.tools),
        )
        return result.tools

    async def call_tool(
        self, tool_name: str, arguments: dict[str, Any] | None = None
    ) -> ToolCallResult:
        """
        Invoke a tool on the MCP server.
        Returns the ToolCallResult containing content blocks.
        """
        self._ensure_initialized()
        params = ToolCallParams(name=tool_name, arguments=arguments or {})
        response = await self._send_request("tools/call", params.model_dump())

        if response.error:
            return ToolCallResult(
                content=[],
                isError=True,
            )

        return ToolCallResult(**response.result)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _ensure_initialized(self) -> None:
        if not self._initialized:
            raise RuntimeError(
                f"MCPClient '{self._server_name}' is not initialized. "
                "Call connect() first."
            )

    def _next_id(self) -> int:
        self._request_id += 1
        return self._request_id

    async def _send_request(
        self, method: str, params: dict[str, Any] | None = None
    ) -> Any:
        """Build and send a JSON-RPC request, return the raw response."""
        request = JsonRpcRequest(
            id=self._next_id(),
            method=method,
            params=params,
        )
        logger.debug(
            "[MCPClient:%s] -> %s (id=%s)",
            self._server_name,
            method,
            request.id,
        )
        response = await self._transport.send_request(request)
        logger.debug(
            "[MCPClient:%s] <- %s (id=%s) error=%s",
            self._server_name,
            method,
            response.id,
            response.error is not None,
        )
        return response
