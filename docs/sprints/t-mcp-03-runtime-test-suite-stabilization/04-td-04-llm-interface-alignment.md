# Technical Debt Document: TD-04 LLM Interface Alignment

**Status:** Resolved  
**Target Sprint:** T-MCP-03  
**Related ADR:** ADR-0004 (Two-Tier Hybrid Planning Engine)  

---

## 1. Context and Objective
In Sprint T-MCP-02, the two-tier `HybridPlanner` was established as the unified planning engine (ADR-0004), delegating deterministic requests to a regex fast-path and non-deterministic or multi-step requests to Tier-2 LLM planning.

The objective of Sprint T-MCP-03 was to establish explicit execution contracts for LLM provider interactions across `BaseLLMProvider` and `HybridPlanner`. This ensures full support for both synchronous and asynchronous execution paths without risking thread starvation or unhandled coroutine exceptions.

---

## 2. Issues & Gaps Addressed
1. **Missing Async Planner Aliases:** `HybridPlanner` implemented `plan(query)` and `create_plan_async(query)`, but omitted the standardized `aplan(query)` interface specified in the `BasePlanner` architecture contract.
2. **Strict Registry Validation in Tier-2 Parsing:** `_parse_llm_response()` validates planned tool names against the active tool registry. Consequently, unit tests and callers providing mock LLM plans must explicitly register or recognize mock tools for them to be emitted in `ExecutionPlan.steps`.
3. **Execution Context Transparency:** `HybridPlanner` required explicit alignment and test coverage across four distinct provider invocation patterns:
   - Conforming async providers (`BaseLLMProvider` implementing async `generate()`, `generate_stream()`, and `ping()`).
   - Legacy sync providers implementing synchronous `generate()`.
   - Raw callable providers (`Callable[[str], str]`).
   - Thread-pool bridging when synchronous `plan()` is invoked from inside an active running event loop.

---

## 3. Surgical Fixes Applied
* **`backend/agent/planner/hybrid_planner.py`**
  * Added abstract `plan()` and `aplan()` methods to the `BasePlanner` base class.
  * Implemented async `aplan(query, context)` on `HybridPlanner` to await `create_plan_async(query, context)`.
  * Preserved backward compatibility for legacy `plan()` and `create_plan()` methods.
* **`backend/tests/test_llm_contract.py`**
  * Authored a contract verification test suite (7 test cases) covering:
    * Enforcement against direct instantiation of abstract `BaseLLMProvider`.
    * Full interface conformance for `BaseLLMProvider` subclasses (unary and streaming).
    * Synchronous `plan()` invoking an asynchronous provider (via event loop/thread bridging).
    * Asynchronous `aplan()` invoking an asynchronous provider within an active running loop.
    * Synchronous `plan()` invoking a synchronous provider.
    * Pure callable `llm_provider` execution support.
    * Graceful fallback to a direct-response plan when encountering malformed LLM JSON responses (preventing unhandled exceptions).

---

## 4. Verification Evidence
Executed the contract test suite via `pytest`:

```text
$ pytest backend/tests/test_llm_contract.py -v
========================= 7 passed, 1 warning in 0.20s =========================

```

All 7 contract verification tests pass cleanly without event loop warnings or coroutine leaks.

```

---