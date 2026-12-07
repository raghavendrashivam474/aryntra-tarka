"""
backend/mcp/adapters/tool_adapter.py
MCPToolAdapter — wraps an MCP tool definition as a canonical BaseTool.
Per ADR-0003:
  - Converts MCP ToolDefinition into ToolDescriptor.
  - Routes execute() through MCPClient.call_tool().
  - Normalizes MCP ToolCallResult into Tarka's structured output.
  - Assigns risk level based on server trust configuration.
"""
from __future__ import annotations

from typing import Any

from backend.agent.tools.base import BaseTool, RiskLevel, ToolDescriptor, ToolError
from backend.mcp.client import MCPClient
from backend.mcp.types import McpToolDefinition
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Mapping from MCP server trust levels to default risk tiers (ADR-0009).
_TRUST_RISK_MAP: dict[str, RiskLevel] = {
    "built-in": RiskLevel.READ_ONLY,
    "verified": RiskLevel.LOW_RISK,
    "user-trusted": RiskLevel.LOW_RISK,
    "unverified": RiskLevel.HIGH_RISK,
}


def _infer_risk_level(
    tool_def: McpToolDefinition,
    trust_level: str,
) -> RiskLevel:
    """
    Infer the risk level for an MCP tool based on server trust
    and tool name heuristics.
    """
    base = _TRUST_RISK_MAP.get(trust_level, RiskLevel.HIGH_RISK)

    # Heuristic: read-only tool names get downgraded if server is at least verified
    if trust_level in ("built-in", "verified", "user-trusted"):
        read_only_hints = (
            "read", "list", "get", "search", "find", "query",
            "describe", "show", "fetch", "lookup",
        )
        name_lower = tool_def.name.lower()
        if any(name_lower.startswith(hint) for hint in read_only_hints):
            return RiskLevel.READ_ONLY

    return base


class MCPToolAdapter(BaseTool):
    """
    Wraps a single MCP tool as a canonical Tarka BaseTool.
    Registered in the authoritative ToolRegistry so that the
    planner and scheduler treat it identically to native tools.
    """

    def __init__(
        self,
        client: MCPClient,
        tool_def: McpToolDefinition,
        trust_level: str = "unverified",
        namespace: str | None = None,
    ) -> None:
        self._client = client
        self._tool_def = tool_def
        self._trust_level = trust_level
        self._namespace = namespace

        # Compute the registered name
        if namespace:
            self._name = f"{namespace}__{tool_def.name}"
        else:
            self._name = tool_def.name

        # Compute risk level
        self.risk_level = _infer_risk_level(tool_def, trust_level)
        self.timeout_seconds = 30.0

    # ------------------------------------------------------------------
    # BaseTool interface
    # ------------------------------------------------------------------
    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._tool_def.description or f"MCP tool: {self._tool_def.name}"

    def get_schema(self) -> ToolDescriptor:
        """
        Convert the MCP inputSchema into a canonical ToolDescriptor.
        The MCP inputSchema is already JSON Schema Draft 7 compatible.
        """
        return ToolDescriptor(
            name=self._name,
            description=self.description,
            parameters=self._tool_def.inputSchema,
            risk_level=self.risk_level,
            timeout_seconds=self.timeout_seconds,
            source=f"mcp:{self._client.server_name}",
        )

    async def execute(self, **kwargs: Any) -> str:
        """
        Execute the MCP tool via the client and return a string result.
        """
        if not self._client.is_connected:
            raise ToolError(
                f"MCP server '{self._client.server_name}' is not connected"
            )

        logger.info(
            "[MCPToolAdapter] Executing '%s' on server '%s' | params=%s",
            self._tool_def.name,
            self._client.server_name,
            list(kwargs.keys()),
        )

        try:
            result = await self._client.call_tool(
                tool_name=self._tool_def.name,
                arguments=kwargs,
            )
        except Exception as exc:
            raise ToolError(
                f"MCP tool '{self._name}' execution failed: {exc}"
            ) from exc

        if result.isError:
            error_text = self._extract_text(result)
            raise ToolError(f"MCP tool '{self._name}' error: {error_text}")

        return self._extract_text(result)

    async def execute_structured(self, **kwargs: Any) -> dict[str, Any]:
        """
        Execute the MCP tool and return a structured dict result
        compatible with ToolRegistry.execute_structured().
        """
        if not self._client.is_connected:
            raise ToolError(
                f"MCP server '{self._client.server_name}' is not connected"
            )

        try:
            result = await self._client.call_tool(
                tool_name=self._tool_def.name,
                arguments=kwargs,
            )
        except Exception as exc:
            raise ToolError(
                f"MCP tool '{self._name}' execution failed: {exc}"
            ) from exc

        text = self._extract_text(result)

        if result.isError:
            return {
                "error": text,
                "result": "",
                "formatted": f"Error: {text}",
                "source": f"mcp:{self._client.server_name}",
                "tool": self._tool_def.name,
            }

        return {
            "result": text,
            "formatted": text,
            "source": f"mcp:{self._client.server_name}",
            "tool": self._tool_def.name,
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_text(result) -> str:
        """Extract concatenated text from ToolCallResult content blocks."""
        parts = []
        for block in result.content:
            if block.type == "text" and block.text:
                parts.append(block.text)
            elif block.type == "image" and block.data:
                parts.append(f"[image: {block.mimeType or 'unknown'}]")
            elif block.data:
                parts.append(f"[{block.type}: {block.data[:100]}]")
        return "\n".join(parts) if parts else "(no content)"
