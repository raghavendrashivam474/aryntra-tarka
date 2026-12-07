"""
backend/tests/test_mcp_subsystem.py
Comprehensive test suite for the T-MCP-04 MCP subsystem.
Covers:
  - Tool contract (ToolDescriptor.source, unregister, validate_input)
  - MCP types (Pydantic models)
  - MCPToolAdapter (schema mapping, execution, risk inference)
  - MCPClientManager (config loading, env resolution, lifecycle)
  - Security (redaction, env allow-list, trust tiers)
  - Regression (existing native tools unaffected)
"""
import asyncio
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.agent.tools.base import BaseTool, RiskLevel, ToolDescriptor, ToolError
from backend.agent.tools.registry import ToolRegistry
from backend.agent.tools.calculator import CalculatorTool
from backend.agent.tools.datetime_tool import DateTimeTool

from backend.mcp.types import (
    JsonRpcRequest,
    JsonRpcResponse,
    McpServerConfig,
    McpToolDefinition,
    ToolCallContent,
    ToolCallResult,
    ToolsListResult,
    InitializeResult,
    ServerCapabilities,
)
from backend.mcp.adapters.tool_adapter import MCPToolAdapter, _infer_risk_level
from backend.mcp.client import MCPClient
from backend.mcp.client_manager import MCPClientManager, _resolve_env_vars
from backend.mcp.audit import redact_sensitive, audit_event


# ===========================================================================
# 1. Tool Contract Enhancements (Phase 1)
# ===========================================================================
class TestToolDescriptorSource:
    def test_default_source_is_native(self):
        desc = ToolDescriptor(name="test", description="test")
        assert desc.source == "native"

    def test_custom_source(self):
        desc = ToolDescriptor(name="test", description="test", source="mcp:myserver")
        assert desc.source == "mcp:myserver"

    def test_native_tool_has_native_source(self):
        tool = CalculatorTool()
        schema = tool.get_schema()
        assert schema.source == "native"


class TestToolRegistryUnregister:
    @pytest.fixture
    def registry(self):
        reg = ToolRegistry()
        reg.register(CalculatorTool())
        reg.register(DateTimeTool())
        return reg

    def test_unregister_existing(self, registry):
        assert registry.has_tool("calculator")
        result = registry.unregister("calculator")
        assert result is True
        assert not registry.has_tool("calculator")

    def test_unregister_nonexistent(self, registry):
        result = registry.unregister("nonexistent")
        assert result is False

    def test_unregister_by_source(self, registry):
        # Register a mock MCP tool
        mock_tool = MagicMock(spec=BaseTool)
        mock_tool.name = "mcp_read_file"
        mock_tool.get_schema.return_value = ToolDescriptor(
            name="mcp_read_file",
            description="Read file",
            source="mcp:filesystem",
        )
        registry.register(mock_tool)

        removed = registry.unregister_by_source("mcp:filesystem")
        assert removed == 1
        assert not registry.has_tool("mcp_read_file")
        assert registry.has_tool("calculator")  # Native tools untouched


class TestToolRegistryValidation:
    @pytest.fixture
    def registry(self):
        reg = ToolRegistry()
        reg.register(CalculatorTool())
        return reg

    def test_valid_input(self, registry):
        errors = registry.validate_input("calculator", {"expression": "2+2"})
        assert errors == []

    def test_missing_required(self, registry):
        errors = registry.validate_input("calculator", {})
        assert any("Missing required" in e for e in errors)

    def test_unknown_parameter(self, registry):
        errors = registry.validate_input("calculator", {"expression": "1", "foo": "bar"})
        assert any("Unknown parameter" in e for e in errors)

    def test_type_mismatch(self, registry):
        errors = registry.validate_input("calculator", {"expression": 123})
        assert any("expected type" in e for e in errors)

    def test_nonexistent_tool(self, registry):
        errors = registry.validate_input("ghost", {})
        assert len(errors) > 0


# ===========================================================================
# 2. MCP Types
# ===========================================================================
class TestMcpTypes:
    def test_json_rpc_request(self):
        req = JsonRpcRequest(id=1, method="initialize", params={"key": "val"})
        assert req.jsonrpc == "2.0"
        assert req.method == "initialize"

    def test_json_rpc_response(self):
        resp = JsonRpcResponse(id=1, result={"ok": True})
        assert resp.error is None
        assert resp.result["ok"] is True

    def test_mcp_tool_definition(self):
        tool = McpToolDefinition(
            name="read_file",
            description="Reads a file",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        )
        assert tool.name == "read_file"
        assert "path" in tool.inputSchema["properties"]

    def test_tool_call_result(self):
        result = ToolCallResult(
            content=[ToolCallContent(type="text", text="hello")],
            isError=False,
        )
        assert not result.isError
        assert result.content[0].text == "hello"

    def test_mcp_server_config(self):
        config = McpServerConfig(
            command="npx",
            args=["-y", "@mcp/server"],
            env={"TOKEN": "${MY_TOKEN}"},
            trust_level="verified",
        )
        assert config.command == "npx"
        assert config.trust_level == "verified"
        assert not config.disabled


# ===========================================================================
# 3. MCPToolAdapter
# ===========================================================================
class TestMCPToolAdapter:
    def _make_client(self, server_name="testserver"):
        client = MagicMock(spec=MCPClient)
        client.server_name = server_name
        client.is_connected = True
        return client

    def _make_tool_def(self, name="read_file", desc="Reads a file"):
        return McpToolDefinition(
            name=name,
            description=desc,
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        )

    def test_adapter_name(self):
        adapter = MCPToolAdapter(
            client=self._make_client(),
            tool_def=self._make_tool_def(),
        )
        assert adapter.name == "read_file"

    def test_adapter_namespaced_name(self):
        adapter = MCPToolAdapter(
            client=self._make_client(),
            tool_def=self._make_tool_def(),
            namespace="myserver",
        )
        assert adapter.name == "myserver__read_file"

    def test_adapter_schema_source(self):
        adapter = MCPToolAdapter(
            client=self._make_client("fs"),
            tool_def=self._make_tool_def(),
        )
        schema = adapter.get_schema()
        assert schema.source == "mcp:fs"
        assert "path" in schema.parameters["properties"]

    def test_adapter_description(self):
        adapter = MCPToolAdapter(
            client=self._make_client(),
            tool_def=self._make_tool_def(),
        )
        assert "Reads a file" in adapter.description

    @pytest.mark.asyncio
    async def test_adapter_execute_success(self):
        client = self._make_client()
        client.call_tool = AsyncMock(return_value=ToolCallResult(
            content=[ToolCallContent(type="text", text="file contents")],
            isError=False,
        ))
        adapter = MCPToolAdapter(client=client, tool_def=self._make_tool_def())
        result = await adapter.execute(path="/tmp/test.txt")
        assert "file contents" in result

    @pytest.mark.asyncio
    async def test_adapter_execute_error(self):
        client = self._make_client()
        client.call_tool = AsyncMock(return_value=ToolCallResult(
            content=[ToolCallContent(type="text", text="not found")],
            isError=True,
        ))
        adapter = MCPToolAdapter(client=client, tool_def=self._make_tool_def())
        with pytest.raises(ToolError, match="error"):
            await adapter.execute(path="/nonexistent")

    @pytest.mark.asyncio
    async def test_adapter_execute_structured(self):
        client = self._make_client()
        client.call_tool = AsyncMock(return_value=ToolCallResult(
            content=[ToolCallContent(type="text", text="ok")],
            isError=False,
        ))
        adapter = MCPToolAdapter(client=client, tool_def=self._make_tool_def())
        result = await adapter.execute_structured(path="/tmp/test.txt")
        assert result["result"] == "ok"
        assert "source" in result

    @pytest.mark.asyncio
    async def test_adapter_disconnected_raises(self):
        client = self._make_client()
        client.is_connected = False
        adapter = MCPToolAdapter(client=client, tool_def=self._make_tool_def())
        with pytest.raises(ToolError, match="not connected"):
            await adapter.execute(path="/tmp")


class TestRiskInference:
    def test_unverified_defaults_high_risk(self):
        tool_def = McpToolDefinition(name="delete_file", description="Deletes")
        assert _infer_risk_level(tool_def, "unverified") == RiskLevel.HIGH_RISK

    def test_verified_read_prefix_is_read_only(self):
        tool_def = McpToolDefinition(name="read_file", description="Reads")
        assert _infer_risk_level(tool_def, "verified") == RiskLevel.READ_ONLY

    def test_verified_write_is_low_risk(self):
        tool_def = McpToolDefinition(name="write_file", description="Writes")
        assert _infer_risk_level(tool_def, "verified") == RiskLevel.LOW_RISK

    def test_builtin_read_only(self):
        tool_def = McpToolDefinition(name="list_directory", description="Lists")
        assert _infer_risk_level(tool_def, "built-in") == RiskLevel.READ_ONLY


# ===========================================================================
# 4. MCPClientManager
# ===========================================================================
class TestMCPClientManager:
    def test_load_config_missing_file(self):
        registry = ToolRegistry()
        manager = MCPClientManager(registry)
        count = manager.load_config("/nonexistent/path.json")
        assert count == 0

    def test_load_config_valid(self, tmp_path):
        config_file = tmp_path / "mcp_servers.json"
        config_file.write_text(json.dumps({
            "mcpServers": {
                "test_server": {
                    "command": "echo",
                    "args": ["hello"],
                    "env": {},
                    "disabled": False,
                    "trust_level": "verified",
                },
                "disabled_server": {
                    "command": "echo",
                    "args": [],
                    "disabled": True,
                },
            }
        }))
        registry = ToolRegistry()
        manager = MCPClientManager(registry)
        count = manager.load_config(str(config_file))
        assert count == 1  # disabled_server skipped
        assert "test_server" in manager._configs

    def test_status_empty(self):
        registry = ToolRegistry()
        manager = MCPClientManager(registry)
        assert manager.status() == {}

    def test_connected_servers_empty(self):
        registry = ToolRegistry()
        manager = MCPClientManager(registry)
        assert manager.connected_servers() == []


class TestEnvResolution:
    def test_resolve_existing_var(self):
        os.environ["TEST_MCP_VAR"] = "secret123"
        try:
            result = _resolve_env_vars("${TEST_MCP_VAR}")
            assert result == "secret123"
        finally:
            del os.environ["TEST_MCP_VAR"]

    def test_resolve_missing_var(self):
        result = _resolve_env_vars("${NONEXISTENT_VAR_XYZ}")
        assert result == "${NONEXISTENT_VAR_XYZ}"

    def test_resolve_mixed(self):
        os.environ["TEST_MCP_HOST"] = "localhost"
        try:
            result = _resolve_env_vars("http://${TEST_MCP_HOST}:8080")
            assert result == "http://localhost:8080"
        finally:
            del os.environ["TEST_MCP_HOST"]


# ===========================================================================
# 5. Security & Audit
# ===========================================================================
class TestAuditRedaction:
    def test_redact_password(self):
        data = {"username": "admin", "password": "secret123"}
        redacted = redact_sensitive(data)
        assert redacted["username"] == "admin"
        assert redacted["password"] == "[REDACTED]"

    def test_redact_api_key(self):
        data = {"api_key": "sk-12345", "query": "test"}
        redacted = redact_sensitive(data)
        assert redacted["api_key"] == "[REDACTED]"
        assert redacted["query"] == "test"

    def test_redact_nested(self):
        data = {"config": {"token": "abc", "name": "test"}}
        redacted = redact_sensitive(data)
        assert redacted["config"]["token"] == "[REDACTED]"
        assert redacted["config"]["name"] == "test"

    def test_redact_list(self):
        data = [{"secret": "x"}, {"name": "y"}]
        redacted = redact_sensitive(data)
        assert redacted[0]["secret"] == "[REDACTED]"
        assert redacted[1]["name"] == "y"

    def test_audit_event_structure(self):
        record = audit_event(
            event_type="tool_call",
            server_name="fs",
            tool_name="read_file",
            status="SUCCESS",
            parameters={"path": "/tmp/test"},
            risk_level="read_only",
        )
        assert record["event_type"] == "tool_call"
        assert record["server_name"] == "fs"
        assert "timestamp" in record

    def test_audit_redacts_params(self):
        record = audit_event(
            event_type="tool_call",
            parameters={"password": "secret", "path": "/tmp"},
        )
        assert record["parameters"]["password"] == "[REDACTED]"
        assert record["parameters"]["path"] == "/tmp"


# ===========================================================================
# 6. Integration: MCP tools in ToolRegistry
# ===========================================================================
class TestMCPRegistryIntegration:
    def test_mcp_and_native_coexist(self):
        registry = ToolRegistry()
        registry.register(CalculatorTool())

        mock_client = MagicMock(spec=MCPClient)
        mock_client.server_name = "fs"
        mock_client.is_connected = True

        tool_def = McpToolDefinition(
            name="read_file",
            description="Reads a file",
            inputSchema={"type": "object", "properties": {}, "required": []},
        )
        adapter = MCPToolAdapter(
            client=mock_client,
            tool_def=tool_def,
            trust_level="verified",
        )
        registry.register(adapter)

        assert registry.has_tool("calculator")
        assert registry.has_tool("read_file")
        schemas = registry.get_all_tool_schemas()
        sources = {s.source for s in schemas}
        assert "native" in sources
        assert "mcp:fs" in sources

    def test_name_collision_namespace(self):
        registry = ToolRegistry()
        registry.register(CalculatorTool())

        mock_client = MagicMock(spec=MCPClient)
        mock_client.server_name = "math_server"
        mock_client.is_connected = True

        # Same name as native tool
        tool_def = McpToolDefinition(
            name="calculator",
            description="MCP calculator",
        )
        adapter = MCPToolAdapter(
            client=mock_client,
            tool_def=tool_def,
            namespace="math_server",
        )
        registry.register(adapter)

        assert registry.has_tool("calculator")
        assert registry.has_tool("math_server__calculator")
