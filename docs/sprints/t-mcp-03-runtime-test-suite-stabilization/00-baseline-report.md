# T-MCP-03: Stage 0 — Repository Verification & Baseline Report

**Sprint**: T-MCP-03 — Runtime & Test Suite Stabilization  
**Predecessor**: T-MCP-02 (Commit: `74464fa`, Tag: `v-T-MCP-02`)  
**Working Branch**: `sprint/t-mcp-03-runtime-stabilization`  
**Date**: December 7, 2026  

---

## 1. Git State Verification
- **Current Branch**: `sprint/t-mcp-03-runtime-stabilization`
- **Baseline Commit**: `74464fa`
- **Tag**: `v-T-MCP-02`
- **Working Tree**: Clean (no uncommitted user changes)
- **Origin**: Up to date with `origin/main`

---

## 2. Test Suite Baselines Captured

### 2.1 Scoped Baseline (`backend/tests/` + `backend/planner/tests/`)
- **Execution Command**: `pytest backend/tests/ backend/planner/tests/ -q`
- **Result**: `236 passed, 4 warnings in 1.12s`
- **Status**: **100% HEALTHY (GREEN)**

### 2.2 Runtime Test Inventory (`backend/agent/runtime/tests/`)
- **Collection Command**: `pytest backend/agent/runtime/tests/ --collect-only -q`
- **Collected Tests**: 113 tests total
- **Execution Command**: `pytest backend/agent/runtime/tests/ -q --tb=short`
- **Result**: `35 failed, 78 passed, 3 warnings in 1.61s`
- **Status**: **35 failures confirmed (matches TD-03 baseline)**

### 2.3 Repository-Level Collection (`pytest --collect-only`)
- **Execution Command**: `pytest --collect-only -q`
- **Result**: Crash with `INTERNALERROR> SystemExit: 1` triggered by `tests/test_planner_sprint32.py` executing `sys.exit(1)` at top level.
- **Status**: **TD-05 issue confirmed exactly as deferred from T-MCP-02**.

---

## 3. Summary of Discovered Technical Debt

| Workstream | Root Cause Identified |
|---|---|
| **TD-03** | 1. `ExecutionContext` API surface drift (missing `variables` property, missing default arg in `get_variable`, missing `metadata`, `set_meta`, `set_variables`, `to_dict`, `summary`, `has_failures`, `last_step`, `LAST_RESULT` publishing, `clear()` resetting user_message).<br>2. `PlanExecutor` `ToolError` handler logged "Stopping" but executed `continue` instead of `break`.<br>3. `test_orchestration.py` `TestToolRegistryStructured` calling async `execute_structured` without `async def` / `await`. |
| **TD-04** | `HybridPlanner` and `AgentRuntime` use different LLM interfaces (`generate` coroutine vs function vs callable). HybridPlanner handles async via threadpool if loop running, while BaseLLMProvider defines `async def generate()`. |
| **TD-05** | `tests/test_planner_sprint32.py` is a script-style test artifact executed during root pytest discovery that calls `sys.exit(1)`. Needs isolation in `pytest.ini`. |

---

## 4. Acceptance Criteria Tracking Matrix

- **AC-01**: Existing scoped test baseline remains healthy (236 passed).
- **AC-02**: All 35 legacy runtime tests accounted for.
- **AC-03**: Runtime test suite passes.
- **AC-04**: Scheduler uses established async execution model.
- **AC-05**: Sync and async tool execution are compatible.
- **AC-06**: Cancellation, timeout, and cleanup behavior are correct.
- **AC-07**: HybridPlanner and AgentRuntime use compatible LLM contracts.
- **AC-08**: Existing provider compatibility is preserved.
- **AC-09**: Root-level pytest collection completes successfully.
- **AC-10**: Historical script-style test is isolated without deletion.
- **AC-11**: No unintended architectural duplication exists.
- **AC-12**: Existing deprecation compatibility remains intact.
- **AC-13**: No unrelated regressions are introduced.
- **AC-14**: Documentation is complete.
- **AC-15**: Git state is clean and release artifacts are committed.
