"""
backend/mcp/client_manager.py
MCPClientManager — manages MCP server connections and tool registration.
Per ADR-0003 / ADR-0004:
  - Reads mcp_servers.json configuration.
  - Spawns transports, initializes clients, discovers tools.
  - Registers discovered tools in the authoritative ToolRegistry.
  - Manages server lifecycle (connect, disconnect, cleanup).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from backend.agent.tools.registry import ToolRegistry
from backend.mcp.client import MCPClient
from backend.mcp.adapters.tool_adapter import MCPToolAdapter
from backend.mcp.transport.stdio import StdioTransport
from backend.mcp.transport.sse import SSETransport
from backend.mcp.types import McpServerConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Default config path per ADR-0012
_DEFAULT_CONFIG_PATH = Path("config/mcp_servers.json")


def _resolve_env_vars(value: str) -> str:
    """
    Resolve ${ENV_VAR} placeholders in configuration strings.
    Per ADR-0012: environment variable substitution.
    """
    def _replacer(match: re.Match) -> str:
        var_name = match.group(1)
        env_val = os.environ.get(var_name)
        if env_val is None:
            logger.warning(
                "[MCPClientManager] Environment variable '%s' not found",
                var_name,
            )
            return match.group(0)  # Leave unresolved
        return env_val

    return re.sub(r"\$\{([^}]+)\}", _replacer, value)


def _resolve_config_env(env: dict[str, str]) -> dict[str, str]:
    """Resolve all environment variable placeholders in a config env dict."""
    resolved = {}
    for key, value in env.items():
        resolved[key] = _resolve_env_vars(value)
    return resolved


class MCPClientManager:
    """
    Central manager for all MCP server connections.
    Coordinates transport creation, client initialization,
    tool discovery, and ToolRegistry integration.
    """

    def __init__(self, tool_registry: ToolRegistry) -> None:
        self._registry = tool_registry
        self._clients: dict[str, MCPClient] = {}
        self._configs: dict[str, McpServerConfig] = {}
        self._server_tools: dict[str, list[str]] = {}  # server -> [tool_names]

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------
    def load_config(self, config_path: str | Path | None = None) -> int:
        """
        Load MCP server configurations from a JSON file.
        Returns the number of servers loaded.
        """
        path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
        if not path.exists():
            logger.info(
                "[MCPClientManager] Config file not found: %s (no servers to load)",
                path,
            )
            return 0

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("[MCPClientManager] Failed to read config: %s", exc)
            return 0

        servers = data.get("mcpServers", {})
        loaded = 0
        for name, server_data in servers.items():
            try:
                config = McpServerConfig(**server_data)
                if config.disabled:
                    logger.info(
                        "[MCPClientManager] Server '%s' is disabled, skipping",
                        name,
                    )
                    continue
                self._configs[name] = config
                loaded += 1
                logger.info("[MCPClientManager] Loaded config for '%s'", name)
            except Exception as exc:
                logger.error(
                    "[MCPClientManager] Invalid config for '%s': %s",
                    name,
                    exc,
                )

        logger.info("[MCPClientManager] Loaded %d server configs", loaded)
        return loaded

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------
    async def connect_server(self, server_name: str) -> int:
        """
        Connect to a single configured MCP server, discover its tools,
        and register them in the ToolRegistry.
        Returns the number of tools registered.
        """
        config = self._configs.get(server_name)
        if config is None:
            raise ValueError(f"No configuration for server '{server_name}'")

        if server_name in self._clients:
            logger.warning(
                "[MCPClientManager] Server '%s' already connected",
                server_name,
            )
            return 0

        # Build transport
        transport = self._build_transport(server_name, config)
        client = MCPClient(server_name=server_name, transport=transport)

        try:
            await client.connect()
        except Exception as exc:
            logger.error(
                "[MCPClientManager] Failed to connect '%s': %s",
                server_name,
                exc,
            )
            return 0

        self._clients[server_name] = client

        # Discover and register tools
        return await self._discover_and_register(server_name, client, config)

    async def connect_all(self) -> int:
        """
        Connect to all configured (non-disabled) MCP servers.
        Returns total number of tools registered.
        """
        total = 0
        for name in list(self._configs.keys()):
            try:
                count = await self.connect_server(name)
                total += count
            except Exception as exc:
                logger.error(
                    "[MCPClientManager] Error connecting '%s': %s",
                    name,
                    exc,
                )
        return total

    async def disconnect_server(self, server_name: str) -> None:
        """
        Disconnect from an MCP server and unregister its tools.
        """
        client = self._clients.pop(server_name, None)
        if client is None:
            logger.warning(
                "[MCPClientManager] Server '%s' not connected",
                server_name,
            )
            return

        # Unregister all tools from this server
        tool_names = self._server_tools.pop(server_name, [])
        for tool_name in tool_names:
            self._registry.unregister(tool_name)

        try:
            await client.disconnect()
        except Exception as exc:
            logger.warning(
                "[MCPClientManager] Error disconnecting '%s': %s",
                server_name,
                exc,
            )

        logger.info(
            "[MCPClientManager] Disconnected '%s' (%d tools removed)",
            server_name,
            len(tool_names),
        )

    async def disconnect_all(self) -> None:
        """Disconnect from all connected MCP servers."""
        for name in list(self._clients.keys()):
            await self.disconnect_server(name)

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------
    def connected_servers(self) -> list[str]:
        """Return names of all currently connected servers."""
        return list(self._clients.keys())

    def server_tool_count(self, server_name: str) -> int:
        """Return the number of registered tools for a server."""
        return len(self._server_tools.get(server_name, []))

    def status(self) -> dict[str, dict[str, Any]]:
        """Return health status for all configured servers."""
        result = {}
        for name, config in self._configs.items():
            client = self._clients.get(name)
            if client and client.is_connected:
                state = "HEALTHY"
            elif name in self._clients:
                state = "DEGRADED"
            else:
                state = "STOPPED"
            result[name] = {
                "status": state,
                "trust_level": config.trust_level,
                "tools": self.server_tool_count(name),
            }
        return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _build_transport(self, server_name: str, config: McpServerConfig):
        """Create the appropriate transport for a server configuration."""
        if config.url:
            logger.info(
                "[MCPClientManager] Using SSE transport for '%s'",
                server_name,
            )
            return SSETransport(url=config.url)

        if config.command:
            resolved_env = _resolve_config_env(config.env)
            logger.info(
                "[MCPClientManager] Using stdio transport for '%s' (%s)",
                server_name,
                config.command,
            )
            return StdioTransport(
                command=config.command,
                args=config.args,
                env=resolved_env,
            )

        raise ValueError(
            f"Server '{server_name}' has neither 'command' nor 'url' configured"
        )

    async def _discover_and_register(
        self,
        server_name: str,
        client: MCPClient,
        config: McpServerConfig,
    ) -> int:
        """Discover tools from a connected server and register them."""
        try:
            tool_defs = await client.list_tools()
        except Exception as exc:
            logger.error(
                "[MCPClientManager] Failed to list tools for '%s': %s",
                server_name,
                exc,
            )
            return 0

        registered_names: list[str] = []
        for tool_def in tool_defs:
            # Determine if we need namespacing to avoid collisions
            namespace = None
            if self._registry.has_tool(tool_def.name):
                namespace = server_name
                logger.info(
                    "[MCPClientManager] Name collision for '%s', "
                    "namespacing as '%s__%s'",
                    tool_def.name,
                    server_name,
                    tool_def.name,
                )

            adapter = MCPToolAdapter(
                client=client,
                tool_def=tool_def,
                trust_level=config.trust_level,
                namespace=namespace,
            )

            try:
                self._registry.register(adapter)
                registered_names.append(adapter.name)
                if tool_def.name in config.auto_approve or adapter.name in config.auto_approve:
                    self._registry.add_auto_approved(adapter.name)
                logger.info(
                    "[MCPClientManager] Registered MCP tool: '%s' "
                    "(risk=%s, source=mcp:%s)",
                    adapter.name,
                    adapter.risk_level.value,
                    server_name,
                )
            except ValueError as exc:
                logger.warning(
                    "[MCPClientManager] Could not register '%s': %s",
                    adapter.name,
                    exc,
                )

        self._server_tools[server_name] = registered_names
        logger.info(
            "[MCPClientManager] Server '%s': %d tools registered",
            server_name,
            len(registered_names),
        )
        return len(registered_names)

