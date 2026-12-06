# ADR-0002: Capability Registry and Metadata Ownership

## Status
Accepted (Recommended by Architecture Lead; Pending Project Owner Sign-Off)

## Date
2026-04-03

## Decision Owners
- Architecture Lead
- Project Owner (Approval Gate Required Before Code Cleanup)

## Context
T-MCP-00 identified discrepancy `D-007`: Aryntra Tarka contains two parallel, disconnected tool registries:
1. `backend/agent/tools/registry.py`: Active runtime registry holding executable `BaseTool` instances.
2. `backend/tools/tool_registry.py`: Dormant catalog holding `ToolMetadata` descriptors and generating prompt text for the dormant planner.

The dormant registry registers eight default tools, three of which (`clipboard`, `password_generator`, and `system_info`) are non-existent in the codebase. When external MCP servers connect, Tarka needs a unified mechanism to register executable tools while exposing their JSON schemas to the planning engine.

## Current Implementation
- `AgentRuntime` and `PluginBootstrap` exclusively use `backend/agent/tools/registry.py`.
- `backend/tools/` is orphaned in production execution, used only by `test_planner.py` and evaluation suites.
- `BaseTool` lacks explicit `input_schema` and `output_schema` properties, while `PluginBase` defines them as optional dictionaries.

## Evidence
- `backend/agent/tools/registry.py`: Lines 14–92
- `backend/tools/tool_registry.py`: Lines 10–135
- `backend/planner/tool_metadata.py`: Lines 14–225
- `backend/agent/tools/base.py`: Lines 15–40
- `backend/runtime/plugins/base.py`: Lines 18–26

## Problem Statement
The existence of two parallel tool registries creates cognitive debt and risks runtime failures. If external MCP tools are registered in the live registry, the dormant prompt builder cannot see them. If tools are registered in the dormant registry, they cannot be executed.

## Constraints
1. Must not break existing native tools (`calculator`, `datetime`, `filesystem`) or `WeatherPlugin`.
2. Must support standard JSON Schema objects compliant with the Model Context Protocol (`inputSchema`).
3. Must guarantee deterministic tool lookup and execution without name collisions.

## Considered Options
- **Option A:** Monolithic `BaseTool` class containing execution, validation, UI rendering, and prompt metadata.
- **Option B:** Maintain two registries and build a synchronization bus between them.
- **Option C:** Authoritative `ToolRegistry` with standard JSON Schema descriptors on `BaseTool` (Unified Capability Model).

## Decision
Adopt **Option C (Authoritative Unified Capability Registry)**:
1. Designate `backend/agent/tools/registry.py` as the **sole authoritative registry** for all tools in Aryntra Tarka.
2. Extend `BaseTool` in `backend/agent/tools/base.py` to include:
   - `input_schema: dict[str, Any]` (JSON Schema for arguments)
   - `output_schema: dict[str, Any]` (JSON Schema for return values)
   - `routing_hints: Optional[dict[str, Any]]` (Use when / do not use when hints for LLM planning)
3. Implement `to_prompt()` and `get_schemas()` directly on `backend/agent/tools/registry.py` so prompt builders generate dynamic capability prompts from live registered tools.
4. Enforce strict namespacing for external MCP tools: `mcp__<server_name>__<tool_name>`.
5. Deprecate and schedule removal of `backend/tools/tool_registry.py` and `backend/tools/tool_metadata.py`.

## Rationale
Eliminating the secondary registry ensures that whenever a plugin or MCP server is attached, its tools, documentation, and parameter schemas are immediately visible to both the planner and the execution engine without intermediate synchronization layers.

## Architecture Impact
- **Affected:** `backend/agent/tools/base.py`, `backend/agent/tools/registry.py`, `backend/agent/tools/plugin_adapter.py`, `backend/planner/prompt_builder.py`.
- **Deprecated / Retired:** `backend/tools/tool_registry.py`, `backend/tools/tool_metadata.py`, `backend/planner/tool_metadata.py`.
- **Unaffected:** `ExecutionScheduler`, `SharedContext`, `PluginManager`.

## Compatibility
- Existing `execute()` and `execute_structured()` contracts remain identical.
- Backward-compatible default schemas (`{}`) provided on `BaseTool` base class.

## Migration Strategy
1. **T-MCP-01:** Record ADR-0002; preserve current code.
2. **T-MCP-02:** Add `input_schema` to `BaseTool`, update native built-in tools (`calculator`, `datetime`, `filesystem`), and add `get_tool_schemas()` to `ToolRegistry`.
3. **T-MCP-03:** Redirect `PromptBuilder` to live `ToolRegistry` and remove `backend/tools/`.

## Testing Strategy
- Unit test ensuring `ToolRegistry.register()` rejects invalid schemas.
- Integration test ensuring MCP-adapted tools appear in `ToolRegistry.list_tools()` and render valid JSON schemas in planning prompts.
- Collision tests verifying that identically named tools across different MCP servers resolve to unique namespaced keys.

## Rollback Strategy
Revert imports in `PromptBuilder` to `backend/planner/tool_metadata.py`.

## Dependencies
- `ADR-0001` (Planner Architecture and Incremental Evolution)
- `ADR-0003` (Plugin and MCP Integration Boundary)

## References
- `docs/architecture/discovery/04-capability-ecosystem.md`
- `docs/architecture/discovery/10-discrepancy-register.md` (`D-007`)
