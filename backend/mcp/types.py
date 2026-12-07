"""
backend/mcp/types.py
MCP Protocol data models (Pydantic).
Implements JSON-RPC 2.0 message types and MCP-specific payloads
per ADR-0003 and the Model Context Protocol specification.
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# JSON-RPC 2.0 base types
# ---------------------------------------------------------------------------
class JsonRpcRequest(BaseModel):
    """JSON-RPC 2.0 request message."""
    jsonrpc: str = "2.0"
    id: int | str
    method: str
    params: dict[str, Any] | list[Any] | None = None


class JsonRpcResponse(BaseModel):
    """JSON-RPC 2.0 response message."""
    jsonrpc: str = "2.0"
    id: int | str | None = None
    result: Any | None = None
    error: Optional[JsonRpcError] = None


class JsonRpcError(BaseModel):
    """JSON-RPC 2.0 error object."""
    code: int
    message: str
    data: Any | None = None


class JsonRpcNotification(BaseModel):
    """JSON-RPC 2.0 notification (no id, no response expected)."""
    jsonrpc: str = "2.0"
    method: str
    params: dict[str, Any] | list[Any] | None = None


# ---------------------------------------------------------------------------
# MCP Initialize handshake
# ---------------------------------------------------------------------------
class InitializeParams(BaseModel):
    """Parameters for the MCP initialize request."""
    protocolVersion: str = "2024-11-05"
    capabilities: dict[str, Any] = Field(default_factory=lambda: {})
    clientInfo: dict[str, str] = Field(default_factory=lambda: {
        "name": "aryntra-tarka",
        "version": "0.1.0",
    })


class ServerCapabilities(BaseModel):
    """Capabilities advertised by an MCP server during initialize."""
    tools: dict[str, Any] | None = None
    resources: dict[str, Any] | None = None
    prompts: dict[str, Any] | None = None
    logging: dict[str, Any] | None = None


class InitializeResult(BaseModel):
    """Result of the MCP initialize handshake."""
    protocolVersion: str
    capabilities: ServerCapabilities = Field(default_factory=ServerCapabilities)
    serverInfo: dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# MCP Tool types
# ---------------------------------------------------------------------------
class McpToolDefinition(BaseModel):
    """A single tool definition returned by tools/list."""
    name: str
    description: str = ""
    inputSchema: dict[str, Any] = Field(default_factory=lambda: {
        "type": "object",
        "properties": {},
        "required": [],
    })


class ToolsListResult(BaseModel):
    """Result of a tools/list request."""
    tools: list[McpToolDefinition] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# MCP Tool call types
# ---------------------------------------------------------------------------
class ToolCallParams(BaseModel):
    """Parameters for a tools/call request."""
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallContent(BaseModel):
    """A single content block in a tool call result."""
    type: str = "text"
    text: str | None = None
    data: str | None = None
    mimeType: str | None = None


class ToolCallResult(BaseModel):
    """Result of a tools/call request."""
    content: list[ToolCallContent] = Field(default_factory=list)
    isError: bool = False


# ---------------------------------------------------------------------------
# MCP Server configuration (from mcp_servers.json per ADR-0012)
# ---------------------------------------------------------------------------
class McpServerConfig(BaseModel):
    """Configuration for a single MCP server."""
    command: str | None = None
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    url: str | None = None
    disabled: bool = False
    trust_level: str = "unverified"
    auto_approve: list[str] = Field(default_factory=list, alias="autoApprove")

    model_config = {"populate_by_name": True}
