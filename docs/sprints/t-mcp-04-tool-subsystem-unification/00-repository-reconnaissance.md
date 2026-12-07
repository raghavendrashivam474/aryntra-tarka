# Sprint T-MCP-04: Repository Reconnaissance Report (WS-01)

## 1. Executive Summary
- **Sprint Target:** T-MCP-04 — Tool Subsystem Unification & MCP Client Implementation
- **Baseline Git Commit:** `7148ab5` (tagged `v-T-MCP-03`)
- **Initial Test Suite State:** 539/539 tests passing across all test suites
- **Authoritative Tool Registry:** `backend/agent/tools/registry.py` (`ToolRegistry`)
- **Authoritative Tool Base / Descriptor:** `backend/agent/tools/base.py` (`BaseTool`, `ToolDescriptor`, `RiskLevel`)
- **Plugin Lifecycle Authority:** `backend/runtime/plugins/manager.py` (`PluginManager`, `PluginLifecycle`, `PluginState`)
- **Authoritative Execution Spine:** `backend/agent/runtime/runtime.py` -> `backend/agent/runtime/plan_executor.py` -> `backend/agent/tools/registry.py`

---

## 2. Actual Repository Directory Structure & Findings

### 2.1 Authoritative Tool & Capability Subsystem
- `backend/agent/tools/base.py`: Defines `RiskLevel` (READ_ONLY, LOW_RISK, HIGH_RISK, CRITICAL), `ToolDescriptor` (JSON Schema Draft 7 parameters, risk level, timeout), and `BaseTool`.
- `backend/agent/tools/registry.py`: Authoritative `ToolRegistry` with `register(tool)`, `get(name)`, `list_tools()`, `has_tool(name)`, `get_tool_schema(name)`, `get_all_tool_schemas()`, `execute()`, and `execute_structured()`. Both execute methods natively handle async coroutines.
- `backend/agent/tools/plugin_adapter.py`: `PluginAdapter(BaseTool)` bridging runtime `PluginBase` instances to `BaseTool`.
- `backend/agent/tools/plugin_bootstrap.py`: Discovers and registers plugins lazily into `ToolRegistry`.

### 2.2 Legacy Compatibility Shims (Target for WS-06 Phase 2 Deprecation)
- `backend/tools/metadata.py`: Phase 1 shim raising `DeprecationWarning`, aliasing `ToolDescriptor` and `RiskLevel`.
- `backend/tools/tool_metadata.py`: Phase 1 shim raising `DeprecationWarning`, defining legacy `ToolMetadata` and `ToolParameter`.
- `backend/tools/tool_registry.py`: Phase 1 shim raising `DeprecationWarning`, subclassing authoritative `ToolRegistry` and exposing legacy `.to_prompt()`, `.all()`, etc., populated with 8 legacy mock tool descriptors (`calculator`, `weather`, `search`, `datetime`, `filesystem`, `clipboard`, `password_generator`, `system_info`).
- `backend/planner/tool_metadata.py`: Static tool dictionary for prompt building and planner heuristics.

### 2.3 Legacy Import Call Sites Identified
1. `backend/planner/planner.py:15`: `from tools.tool_registry import get_registry`
2. `backend/tests/test_deprecation_warnings.py`: Tests verifying that importing `backend.tools.*` emits `DeprecationWarning`.
3. `backend/planner/intelligent_planner.py` & `backend/planner/prompt_builder.py`: Depend on `backend.planner.tool_metadata`.

### 2.4 MCP Implementation State
- `backend/mcp/`: Does **not** exist yet (greenfield).
- `config/mcp_servers.json` / `mcp_servers.json`: Does **not** exist yet (greenfield).
- Installed packages: Standard Python runtime (`pydantic`, `pytest`, `fastapi`, `httpx`, `aiohttp`, etc.). Standard library `asyncio` is available for `create_subprocess_exec` and HTTP/SSE transports.

---

## 3. Architecture Alignment Matrix

| Architectural Mandate | Relevant ADR | Current Codebase Alignment | Sprint T-MCP-04 Action |
|---|---|---|---|
| Sole Authoritative Registry | ADR-0002 | `backend/agent/tools/registry.py` | Add `unregister(name)` and schema validator hook. All MCP tools register here via `MCPToolAdapter`. |
| In-Process Python MCP Client | ADR-0003, ADR-0005 | Greenfield | Implement `backend/mcp/` (`client.py`, `client_manager.py`, transports `stdio.py`, `sse.py`, adapters `tool_adapter.py`). |
| Unified Plugin/MCP Lifecycle | ADR-0004 | `backend/runtime/plugins/` | Maintain clean separation between external MCP server process/connection lifecycle and MCP tool registration. |
| Two-Phase Deprecation | ADR-0006 | Phase 1 shims in `backend/tools/` emit warnings | Migrate legacy `backend/planner/planner.py` import to canonical registry; retire `backend/tools/` cleanly while keeping backward tests updated. |
| Fully Async Execution | ADR-0007 | `ToolRegistry.execute_structured` is async | Ensure `MCPToolAdapter` is fully async with no `asyncio.run()` blocking loops. |
| Timeouts & Cancellation | ADR-0008 | `BaseTool.timeout_seconds` exists | Enforce timeouts in `MCPClient` and `MCPToolAdapter`. |
| Capability Risk Tiers & HITL | ADR-0009 | `RiskLevel` enum in `base.py` | Assign appropriate risk tiers (Tier 0 READ_ONLY to Tier 3 CRITICAL) to MCP tools with auto-approval/gating support. |
| Subprocess Isolation | ADR-0010 | Not yet implemented for MCP | `StdioTransport` must use `asyncio.create_subprocess_exec` (`shell=False`), explicit argument vectors, and env allow-lists. |
| Structured Audit Logging | ADR-0011 | `backend/utils/logger.py` | Structured event logging for MCP connection, discovery, invocation, and termination with sensitive data redaction. |
| Configuration & Secrets | ADR-0012 | Greenfield `mcp_servers.json` | JSON schema config supporting `${ENV_VAR}` expansion and trust tiers (`built-in`, `verified`, `user-trusted`, `unverified`). |

---

## 4. Key Implementation Risks & Mitigations
1. **Tool Name Collisions:** Multiple MCP servers might expose a tool named `read_file` or collide with native `filesystem`.
   - *Mitigation:* Support deterministic namespacing (`server_name__tool_name` or prefixing option) while preserving un-prefixed names when unique.
2. **Dynamic Server Disconnection:** If an MCP server disconnects or crashes, its registered tools must be unregistered or marked unavailable in `ToolRegistry`.
   - *Mitigation:* Add `unregister(tool_name)` and availability tracking to `ToolRegistry`.
3. **Subprocess Orphan Risk:** Child MCP server processes hanging on shutdown or crash.
   - *Mitigation:* Implement explicit lifecycle teardown with SIGTERM -> timeout -> SIGKILL process cleanup in `StdioTransport` and `MCPClientManager`.
4. **Phantom Legacy Tools:** Legacy shims advertised 8 tools, some without real implementations (`clipboard`, `password_generator`, `system_info`).
   - *Mitigation:* Do not advertise phantom tools as executable capabilities. Maintain clear boundaries.

---

## 5. Exit Gate Approval
Repository state is fully verified. Ready to proceed to **Phase 1 / WS-02 (Unified Tool Subsystem & ToolRegistry Enhancements)**.
