# Sprint T-MCP-01 — Pre-Sprint State & Baseline Verification

## 1. Baseline Verification

- **Git Commit Baseline**: `ab042b81ed0a184f41472a69079597a26bb16abe`
- **Git Tag**: `v-T-MCP-00`
- **Branch Created**: `investigation/t-mcp-01-architecture-evaluation`
- **Pre-Sprint Test Suite Results**:
  - `backend/tests/`: 134 passed in 1.15s
  - `backend/planner/tests/`: 74 passed in 0.30s
  - **Total Passing Tests**: 208 / 208 (100% pass rate)

---

## 2. Key Baseline Discrepancies Inherited from T-MCP-00

1. **D-010 (Planner Split-Brain)**: Live `Planner` (`backend/agent/planner/planner.py`) uses regexes and returns `steps: list[ExecutionPlanStep]` (`step.tool_name`); dormant `IntelligentPlanner` (`backend/planner/intelligent_planner.py`) uses LLM, expects `llm.chat()` (unimplemented), and returns `plan: list[PlanStep]` (`step.tool`).
2. **D-007 (Registry Split-Brain)**: Live `ToolRegistry` (`backend/agent/tools/registry.py`) holds executable `BaseTool` instances; dormant `ToolRegistry` (`backend/tools/tool_registry.py`) holds prompt metadata and references 3 unimplemented tools (`clipboard`, `password_generator`, `system_info`).
3. **D-008 (Scheduler Concurrency Defect)**: `ExecutionScheduler` invokes `asyncio.run()` per-step inside a sync loop, causing `RuntimeError` if invoked within an active event loop.
4. **D-009 (LLM Interface Gap)**: `BaseLLMProvider` lacks `chat(messages, tools)` method required for structured JSON Schema tool-calling.
5. **D-011 (Test Runner Pollution)**: `tests/test_planner_sprint32.py` triggers `SystemExit: 1` during root test collection.