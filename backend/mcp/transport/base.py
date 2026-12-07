"""
backend/mcp/transport/base.py
Abstract base transport for MCP communication.
Per ADR-0003: transports are separated from protocol and tool logic.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from backend.mcp.types import JsonRpcRequest, JsonRpcResponse


class BaseTransport(ABC):
    """
    Abstract transport layer for MCP JSON-RPC communication.
    Implementations handle the physical message framing and I/O
    (stdio subprocess, SSE/HTTP, etc.).
    """

    @abstractmethod
    async def start(self) -> None:
        """Initialize the transport connection or subprocess."""
        ...

    @abstractmethod
    async def stop(self) -> None:
        """Cleanly shut down the transport and release resources."""
        ...

    @abstractmethod
    async def send_request(self, request: JsonRpcRequest) -> JsonRpcResponse:
        """Send a JSON-RPC request and return the response."""
        ...

    @abstractmethod
    async def send_notification(self, method: str, params: dict[str, Any] | None = None) -> None:
        """Send a JSON-RPC notification (no response expected)."""
        ...

    @property
    @abstractmethod
    def is_connected(self) -> bool:
        """Return True if the transport is currently active."""
        ...
