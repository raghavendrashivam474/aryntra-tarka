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


# ===========================================================================
# 7. End-to-End MCPClient Protocol, Stdio Subprocess, Scheduler & HITL Tests
# ===========================================================================
from backend.agent.tools.base import PermissionDeniedError
from backend.mcp.transport.base import BaseTransport
from backend.mcp.transport.stdio import StdioTransport, _build_child_env
from backend.runtime.execution.scheduler import ExecutionScheduler
from backend.runtime.execution.task import ExecutionTask
from backend.runtime.plugins.manager import PluginManager
import sys


class MockInMemoryTransport(BaseTransport):
    """In-memory transport simulating a compliant MCP JSON-RPC 2.0 server."""

    def __init__(self) -> None:
        self._connected = False
        self.notifications: list[tuple[str, dict | None]] = []
        self.fail_init = False

    async def start(self) -> None:
        self._connected = True

    async def stop(self) -> None:
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def send_notification(self, method: str, params=None) -> None:
        self.notifications.append((method, params))

    async def send_request(self, request: JsonRpcRequest) -> JsonRpcResponse:
        if request.method == "initialize":
            if self.fail_init:
                return JsonRpcResponse(
                    id=request.id,
                    error={"code": -32600, "message": "Init rejected"},
                )
            return JsonRpcResponse(
                id=request.id,
                result={
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "mock-mcp-server", "version": "1.0.0"},
                },
            )
        if request.method == "ping":
            return JsonRpcResponse(id=request.id, result={})
        if request.method == "tools/list":
            return JsonRpcResponse(
                id=request.id,
                result={
                    "tools": [
                        {
                            "name": "read_note",
                            "description": "Read a note by id",
                            "inputSchema": {
                                "type": "object",
                                "properties": {"note_id": {"type": "string"}},
                                "required": ["note_id"],
                            },
                        },
                        {
                            "name": "delete_note",
                            "description": "Delete a note by id",
                            "inputSchema": {
                                "type": "object",
                                "properties": {"note_id": {"type": "string"}},
                                "required": ["note_id"],
                            },
                        },
                    ]
                },
            )
        if request.method == "tools/call":
            params = request.params or {}
            name = params.get("name")
            args = params.get("arguments", {})
            if name == "read_note":
                return JsonRpcResponse(
                    id=request.id,
                    result={
                        "content": [
                            {"type": "text", "text": f"Note[{args.get('note_id')}]: Hello Tarka"}
                        ],
                        "isError": False,
                    },
                )
            if name == "delete_note":
                return JsonRpcResponse(
                    id=request.id,
                    result={
                        "content": [{"type": "text", "text": "Deleted"}],
                        "isError": False,
                    },
                )
        return JsonRpcResponse(
            id=request.id,
            error={"code": -32601, "message": f"Method not found: {request.method}"},
        )


class TestMCPClientProtocol:
    @pytest.mark.asyncio
    async def test_client_handshake_and_discovery(self):
        transport = MockInMemoryTransport()
        client = MCPClient("notes", transport)
        init_res = await client.connect()
        assert client.is_initialized
        assert client.is_connected
        assert init_res.serverInfo["name"] == "mock-mcp-server"
        assert ("notifications/initialized", None) in transport.notifications

        assert await client.ping() is True
        tools = await client.list_tools()
        assert len(tools) == 2
        assert tools[0].name == "read_note"

        call_res = await client.call_tool("read_note", {"note_id": "42"})
        assert not call_res.isError
        assert "Note[42]: Hello Tarka" in call_res.content[0].text

        await client.disconnect()
        assert not client.is_connected

    @pytest.mark.asyncio
    async def test_client_init_failure_raises(self):
        transport = MockInMemoryTransport()
        transport.fail_init = True
        client = MCPClient("bad", transport)
        with pytest.raises(ConnectionError, match="Init rejected"):
            await client.connect()


class TestHITLPermissionEnforcement:
    @pytest.mark.asyncio
    async def test_high_risk_mcp_tool_blocked_without_approval(self):
        registry = ToolRegistry()
        transport = MockInMemoryTransport()
        client = MCPClient("notes", transport)
        await client.connect()
        tools = await client.list_tools()

        # Register delete_note as unverified -> HIGH_RISK
        delete_adapter = MCPToolAdapter(
            client=client,
            tool_def=tools[1],
            trust_level="unverified",
        )
        registry.register(delete_adapter)

        with pytest.raises(PermissionDeniedError, match="requires explicit human approval"):
            await registry.execute("delete_note", note_id="42")

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_high_risk_mcp_tool_allowed_with_callback_or_whitelist(self):
        registry = ToolRegistry()
        transport = MockInMemoryTransport()
        client = MCPClient("notes", transport)
        await client.connect()
        tools = await client.list_tools()

        delete_adapter = MCPToolAdapter(
            client=client,
            tool_def=tools[1],
            trust_level="unverified",
        )
        registry.register(delete_adapter)

        # 1. Approval callback returns True
        registry.set_approval_callback(lambda name, params, risk: True)
        res = await registry.execute("delete_note", note_id="42")
        assert res == "Deleted"

        # 2. Approval callback returns False -> PermissionDeniedError
        registry.set_approval_callback(lambda name, params, risk: False)
        with pytest.raises(PermissionDeniedError):
            await registry.execute("delete_note", note_id="42")

        # 3. Auto-approved whitelist bypasses callback
        registry.add_auto_approved("delete_note")
        res2 = await registry.execute("delete_note", note_id="42")
        assert res2 == "Deleted"

        await client.disconnect()


class TestSchedulerAndLifecycleIntegration:
    @pytest.mark.asyncio
    async def test_scheduler_executes_mcp_tool_through_registry(self):
        registry = ToolRegistry()
        transport = MockInMemoryTransport()
        client = MCPClient("notes", transport)
        await client.connect()
        tools = await client.list_tools()

        read_adapter = MCPToolAdapter(
            client=client,
            tool_def=tools[0],
            trust_level="verified",  # read_note -> READ_ONLY
        )
        registry.register(read_adapter)

        scheduler = ExecutionScheduler(registry)
        tasks = [
            ExecutionTask(
                task_id=1,
                goal_description="Read note 99",
                tool_name="read_note",
                parameters={"note_id": "99"},
            )
        ]
        results = await scheduler.run(tasks)
        assert len(results) == 1
        assert results[0].success is True
        assert "Note[99]: Hello Tarka" in results[0].raw_output
        assert results[0].structured["source"] == "mcp:notes"

        await client.disconnect()

    @pytest.mark.asyncio
    async def test_plugin_manager_mcp_coordination(self):
        registry = ToolRegistry()
        mcp_mgr = MCPClientManager(registry)
        plugin_mgr = PluginManager(mcp_manager=mcp_mgr)

        assert plugin_mgr.mcp_manager is mcp_mgr
        status = plugin_mgr.unified_status()
        assert "native_plugins" in status
        assert "mcp_servers" in status
        await plugin_mgr.shutdown_all()


class TestStdioSubprocessIsolation:
    def test_child_env_allowlist_strips_secrets(self):
        os.environ["SUPER_SECRET_PARENT_KEY"] = "do_not_leak"
        try:
            env = _build_child_env({"EXPLICIT_VAR": "allowed"})
            assert "SUPER_SECRET_PARENT_KEY" not in env
            assert env["EXPLICIT_VAR"] == "allowed"
        finally:
            del os.environ["SUPER_SECRET_PARENT_KEY"]

    @pytest.mark.asyncio
    async def test_stdio_transport_real_python_subprocess(self, tmp_path):
        # Write a tiny compliant stdio MCP server script
        server_script = tmp_path / "mini_mcp_server.py"
        server_script.write_text(
            "import sys, json\n"
            "while True:\n"
            "    line = sys.stdin.buffer.readline()\n"
            "    if not line:\n"
            "        break\n"
            "    s = line.decode('utf-8').strip()\n"
            "    if s.lower().startswith('content-length:'):\n"
            "        length = int(s.split(':', 1)[1].strip())\n"
            "        sys.stdin.buffer.readline()\n"
            "        body = sys.stdin.buffer.read(length)\n"
            "        msg = json.loads(body.decode('utf-8'))\n"
            "        if 'id' in msg:\n"
            "            resp = {'jsonrpc': '2.0', 'id': msg['id'], 'result': {\n"
            "                'protocolVersion': '2024-11-05',\n"
            "                'capabilities': {'tools': {}},\n"
            "                'serverInfo': {'name': 'stdio-test', 'version': '0.1'}\n"
            "            }}\n"
            "            out = json.dumps(resp).encode('utf-8')\n"
            "            sys.stdout.buffer.write(f'Content-Length: {len(out)}\\r\\n\\r\\n'.encode('ascii') + out)\n"
            "            sys.stdout.buffer.flush()\n",
            encoding="utf-8",
        )

        transport = StdioTransport(
            command=sys.executable,
            args=["-u", str(server_script)],
        )
        client = MCPClient("stdio_srv", transport)
        init_res = await client.connect()
        assert init_res.serverInfo["name"] == "stdio-test"
        assert transport.is_connected
        await client.disconnect()
        assert not transport.is_connected
