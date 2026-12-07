# Known Limitations & Deferred Technical Debt

**Sprint:** T-MCP-03 (Runtime & Test Suite Stabilization)  
**Date:** 2026-12-08  
**Status:** Documented  

---

## 1. Overview

Sprint T-MCP-03 successfully stabilized the async runtime execution spine, standardized LLM contracts, and isolated legacy test collection, bringing the repository test suite to 100% green (539/539 tests passing).

This document outlines intentional architectural boundaries, known limitations, and technical debt deferred to Phase 2 (T-MCP-04: Tool Subsystem Unification & MCP Client Implementation) and beyond.

---

## 2. Known Limitations & Technical Boundaries

### 2.1. Sequential Execution in ExecutionScheduler
- **Current Behavior:** `ExecutionScheduler` currently dispatches `ExecutionTask` instances sequentially in order of execution priority.
- **Phase 2 Context:** Parallel DAG execution of non-dependent tasks is architecturally designed into the scheduler interface but deferred to Phase 2. Callers and planners require zero modification when parallel scheduling is enabled.

### 2.2. Isolated Legacy Test Scripts
- **Current Behavior:** Two historical test artifacts (`tests/test_planner_sprint32.py` and `tests/test_regression_sprint_311.py`) are ignored by `pytest.ini`.
- **Reason:** Both scripts execute procedural assertions and top-level `sys.exit(1)` upon evaluation during module import rather than defining standard `test_*` functions.
- **Phase 2 Plan:** Refactor these scripts into proper async pytest test functions or move them into a dedicated `archive/historical_scripts/` directory.

### 2.3. Phase 1 Deprecation Warnings
- **Current Behavior:** The following legacy modules emit `DeprecationWarning` upon import:
  - `backend/planner/intelligent_planner.py` -> use `backend.agent.planner.hybrid_planner.HybridPlanner`
  - `backend/tools/tool_registry.py` -> use `backend.agent.tools.registry.ToolRegistry`
  - `backend/tools/tool_metadata.py` -> use `backend.agent.tools.base.ToolDescriptor`
- **Schedule:** These deprecation shims will be removed in Phase 2 (T-MCP-04) after external plugin imports are migrated.

### 2.4. Python 3.13 Event Loop Deprecation Warning in `test_orchestration.py`
- **Current Behavior:** A single warning (`DeprecationWarning: There is no current event loop`) is emitted by `asyncio.get_event_loop().run_until_complete(...)` in sync helper test cases in `backend/agent/runtime/tests/test_orchestration.py`.
- **Mitigation:** Marked for modernization to `asyncio.run(...)` or async test functions in Phase 2.

### 2.5. Mock Tool Registry Synchronous Execution Shims
- **Current Behavior:** `ExecutionScheduler._execute_task` checks `inspect.isawaitable()` on tool execution returns to accommodate unit test fixtures where `ToolRegistry.execute_structured` is mocked as a synchronous `MagicMock`.
- **Standard:** Authoritative production tools in `ToolRegistry` are asynchronous (`async def execute(...)`).

---

## 3. Impact Assessment for Phase 2 (T-MCP-04)

None of the above limitations impede Phase 2 progression. The async runtime spine is verified, clean, and ready for MCP client integration.
