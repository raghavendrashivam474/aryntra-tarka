# Sprint T-MCP-04: Implementation Plan

## Phase Sequence

| Phase | Workstream | Key Deliverables | Exit Gate |
|-------|-----------|-----------------|-----------|
| 1 | WS-02: Tool Subsystem | `ToolRegistry.unregister()`, `ToolDescriptor.source` field, input validation hook | Registry tests pass with new methods |
| 2 | WS-03: MCP Client | `types.py`, `BaseTransport`, `StdioTransport`, `SSETransport`, `MCPClient` | Client connects to mock server, discovers tools |
| 3 | WS-02: MCP Adapter | `MCPToolAdapter(BaseTool)`, schema mapping, result normalization | MCP tools register & execute through ToolRegistry |
| 4 | WS-04: Lifecycle | `MCPClientManager`, PluginManager integration | Server connect/disconnect/reconnect lifecycle works |
| 5 | WS-05: Security | Config parser, `${ENV_VAR}`, trust tiers, audit logger, subprocess sandbox | Security tests pass |
| 6 | WS-06: Legacy | Migrate `backend/planner/planner.py` import, delete `backend/tools/` | 539+ tests pass, no deprecation warnings from production code |
| 7 | WS-07: Integration | Full regression, docs, closeout | All AC-01 through AC-20 verified |

## Key Architectural Decisions

1. **Naming collision policy:** MCP tools registered as `{server_name}__{tool_name}` when collision detected; un-prefixed when unique.
2. **ToolDescriptor.source:** New optional field (`"native"` | `"mcp:{server_name}"`) for provenance tracking.
3. **No jsonschema dependency:** Validation uses pydantic (already installed) + stdlib.
4. **Transport:** `StdioTransport` uses `asyncio.create_subprocess_exec(shell=False)` per ADR-0010. `SSETransport` uses `httpx` (already installed).
5. **Config location:** `config/mcp_servers.json` per ADR-0012.
