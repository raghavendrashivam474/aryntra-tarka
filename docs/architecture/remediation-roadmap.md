# Aryntra Tarka: Prioritized Technical Debt Remediation Roadmap

This roadmap establishes the phased remediation plan for all verified technical debt items across Sprints `T-MCP-02` through `T-MCP-06`.

---

## Priority Tier Summary

```mermaid
gantt
    title Technical Debt Remediation Roadmap
    dateFormat  YYYY-MM-DD
    section P0 - Critical
    TD-01 Planner Split-Brain Consolidation   :active, 2025-02-17, 7d
    TD-02 Tool Registry Unification            :active, 2025-02-17, 7d
    section P1 - High
    TD-03 Async ExecutionScheduler Refactor    :2025-02-24, 7d
    TD-04 LLM Provider Chat Interface         :2025-02-24, 7d
    TD-05 Test Runner Isolation               :2025-02-24, 4d
    section P2 - Medium
    TD-06 Tool JSON Schema Validation         :2025-03-03, 7d
    TD-07 Cancellation & Timeout Tokens        :2025-03-03, 7d
    TD-08 Phantom Tool Retirement              :2025-03-03, 5d
    section P3 - Low
    TD-09 Dynamic Regex Optimization          :2025-03-10, 7d
    TD-10 Async Test Suite Expansion          :2025-03-10, 7d

```

---

## Detailed Item Remediation Breakdown

### P0 — Critical (Must complete in Sprint `T-MCP-02`)

#### 1. `TD-01`: Planner Split-Brain Consolidation (`D-010`)

* **Target Sprint:** `T-MCP-02`
* **Owner:** Backend Core Team
* **Action Plan:**
* Implement `HybridPlanner` in `backend/agent/planner/hybrid_planner.py` combining Tier-1 regex fast path (<1ms) and Tier-2 LLM planning.
* Standardize `ExecutionPlan` contract with fields: `step_id`, `tool_name`, `parameters`, `dependencies`.
* Deprecate `backend/planner/intelligent_planner.py`.


* **Success Criteria:** All 208 existing tests pass; planner successfully handles both regex and LLM-generated plans using uniform `ExecutionPlanStep` attributes.

#### 2. `TD-02`: Tool Registry Unification (`D-007`)

* **Target Sprint:** `T-MCP-02`
* **Owner:** Backend Core Team
* **Action Plan:**
* Extend `BaseTool` in `backend/agent/tools/base.py` with `get_schema() -> ToolDescriptor` emitting JSON Schema Draft 7.
* Designate `backend/agent/tools/registry.py` as the sole authoritative registry.
* Re-export and deprecate `backend/tools/tool_registry.py`.


* **Success Criteria:** Single registry instance powers runtime, planner schema generation, and MCP tool registration.

---

### P1 — High (Target Sprint: `T-MCP-03`)

#### 3. `TD-03`: Asynchronous Scheduler Refactor (`D-008`)

* **Target Sprint:** `T-MCP-03`
* **Action Plan:**
* Refactor `ExecutionScheduler.execute_plan()` to be natively asynchronous (`async def`).
* Replace `asyncio.run()` with `await tool.execute()` or `await asyncio.to_thread(tool.execute)`.
* Add DAG topological sorting for parallel step execution up to `max_concurrent_tasks`.


* **Success Criteria:** No `RuntimeError: This event loop is already running`; concurrent execution verified via async tests.

#### 4. `TD-04`: LLM Provider Chat Interface (`D-009`)

* **Target Sprint:** `T-MCP-03`
* **Action Plan:**
* Add `async def chat(messages: list[ChatMessage], tools: Optional[list[ToolDescriptor]]) -> ChatResponse` to `BaseLLMProvider`.
* Implement `chat()` in `OllamaLLMProvider` and `MockLLMProvider`.


* **Success Criteria:** Planner can invoke `llm.chat()` with structured messages and tool definitions.

#### 5. `TD-05`: Test Runner Isolation (`D-011`)

* **Target Sprint:** `T-MCP-03`
* **Action Plan:**
* Refactor `tests/test_planner_sprint32.py` into a standard pytest function in `backend/tests/test_planner_legacy.py`.
* Configure `pytest.ini` with `testpaths = backend/tests backend/planner/tests`.


* **Success Criteria:** `python -m pytest` executes without collection errors across the entire repository.

---

### P2 — Medium (Target Sprint: `T-MCP-04`)

#### 6. `TD-06`: Strict JSON Schema Parameter Validation

* **Target Sprint:** `T-MCP-04`
* **Action Plan:** Validate tool invocation arguments against `tool.get_schema().parameters` using `jsonschema.validate()` prior to execution.

#### 7. `TD-07`: Cancellation and Timeout Tokens (`ADR-0008`)

* **Target Sprint:** `T-MCP-04`
* **Action Plan:** Introduce `CancellationToken` and wrap tool steps in `asyncio.wait_for(..., timeout=step.timeout)`.

#### 8. `TD-08`: Complete Removal of Deprecated Legacy Directories

* **Target Sprint:** `T-MCP-04`
* **Action Plan:** Delete `backend/tools/` and `backend/planner/` after confirming zero remaining imports.

---

### P3 — Low (Target Sprints: `T-MCP-05` & `T-MCP-06`)

#### 9. `TD-09`: Dynamic Prompt Template Optimization

* Externalize regex and prompt templates to configuration files for easier localization.

#### 10. `TD-10`: Extended Stress and Concurrency Test Suite

* Add load testing with 50+ simulated concurrent MCP tool executions over `stdio` and `SSE` transports.

```