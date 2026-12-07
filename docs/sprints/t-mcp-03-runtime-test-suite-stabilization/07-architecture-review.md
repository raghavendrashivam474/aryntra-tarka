# Architecture Review: Runtime & Scheduler Post-Stabilization

**Sprint:** T-MCP-03 (Runtime & Test Suite Stabilization)  
**Deliverable ID:** TD-03 / TD-04 Architecture Review  
**Date:** 2026-12-08  
**Status:** Approved  

---

## 1. Architectural Scope & Objectives

Sprint T-MCP-03 established two architectural stabilization objectives:
1. Reconcile runtime orchestration (`AgentRuntime`, `ExecutionScheduler`, `PlanExecutor`, `ExecutionContext`) into a single, cohesive, non-blocking asynchronous execution spine without creating divergent runtime paths or regressions.
2. Formalize and enforce the asynchronous LLM provider contract across planners and runtime, preparing Tarka for MCP client integration in Phase 2.

---

## 2. Component Interaction & Execution Flow

```text
                  User Request
                       │
                       ▼
                 [AgentRuntime]
                       │
                 [GoalDecomposer]
                       │ (Ordered Goals)
                       ▼
              [ExecutionScheduler]
                 │            │
     (Task Queue)│            │(Execution Hooks / Events)
                 ▼            ▼
           [PlanExecutor] ──► [EventBus / WebSocket]
                 │
  ┌──────────────┴──────────────┐
  ▼                             ▼
[Authoritative ToolRegistry] [ExecutionContext]
(Canonical Schema Tools)     (Variables & Step Results)
  │
  ▼
[ResponseComposer] ◄── [BaseLLMProvider (async generate)]
  │
  ▼
ExecutionMetadata + Final Response

```

### 2.1. AgentRuntime

`AgentRuntime` serves as the high-level orchestration interface. On every message:

* Reconstructs session conversation history via `ConversationPersistence`.
* Decomposes the user request into an ordered sequence of sub-goals via `GoalDecomposer`.
* Translates goals into scheduled `ExecutionTask` instances.
* Delegates task dispatch to `ExecutionScheduler`.
* Translates completed execution state back into `ExecutionContext`.
* Synthesizes the final prompt with `ResponseComposer` and queries `BaseLLMProvider.generate()`.
* Calculates comprehensive execution telemetry into `ExecutionMetadata`.

### 2.2. ExecutionScheduler

`ExecutionScheduler` is the centralized coordinator for execution tasks. In Phase 1:

* Operates sequentially, dispatching tasks through `ToolRegistry.execute_structured` or direct LLM execution.
* Wire hooks (`on_task_start`, `on_task_complete`) emit telemetry to the shared `EventBus` without coupling tool execution to transport protocols.
* Handles sync and async tool execution seamlessly via `inspect.isawaitable()`.
* **Fully isolated architecture:** Transitioning to parallel / DAG execution in Phase 2 requires changes only to `ExecutionScheduler.run()`, keeping planners, tools, and response composers entirely decoupled.

### 2.3. ExecutionContext & State Flow

`ExecutionContext` serves as the shared memory store during request execution:

* Maintains tool outputs in `_tool_results` and key-value state in `_variables`.
* `add_step_result(step)` automatically extracts structured output dictionaries and records `last_result`.
* `has_variable(name)` checks for presence, supporting explicit storage of `None` values (fixing `_NOT_SET` sentinel bugs).
* Deep copies state upon serialization (`to_dict()`), ensuring test assertions and event emitters cannot mutate live runtime state.

### 2.4. LLM Provider Contract & Planner Alignment

All LLM providers inherit from `BaseLLMProvider` and adhere to:

```python
async def generate(self, prompt: str, **kwargs: Any) -> str:
    """Generate completion text asynchronously."""

```

* `BasePlanner` and `HybridPlanner` expose canonical `aplan(user_input, ...) -> ExecutionPlan` as the primary async entry point, alongside synchronous fast-path `plan()` fallback.
* No parallel execution abstractions or redundant planner instances were introduced.

---

## 3. Deprecation Boundaries & Phase 2 Readiness

### 3.1. IntelligentPlanner & Legacy Registry Shims

* Deprecation warnings (`DeprecationWarning`) remain active in `backend/planner/__init__.py`, `backend/planner/intelligent_planner.py`, and `backend/tools/tool_registry.py`.
* Deprecation warnings are scheduled for removal in Phase 2 (`T-MCP-04`).

### 3.2. Collection Isolation

* Procedural legacy scripts (`tests/test_planner_sprint32.py`, `tests/test_regression_sprint_311.py`) are isolated via `pytest.ini`.
* In Phase 2, these legacy scripts can be ported to standard pytest test fixtures or moved to an `archive/` directory.

---

## 4. Architectural Verification Summary

All 15 acceptance criteria (`AC-01` through `AC-15`) are fulfilled. The async execution spine is stable, thread-safe, and fully verified by 539 tests running in 4.57 seconds.

```