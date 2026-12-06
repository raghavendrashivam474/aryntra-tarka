# Architecture Evaluation Report: Technical Debt & Dead Code Inventory (05)

## 1. Executive Summary

- **Scope Evaluated**: Complete codebase technical debt inventory across all layers, verified against discovery findings D-001 through D-011.
- **Evaluation Date**: 2025-02-15
- **Status**: COMPLETE
- **Evidence Base**: [VERIFIED] Source code inspection, pytest test collection behavior, dependency imports.
- **Primary Finding**: Technical debt in Aryntra Tarka is concentrated in dual-path duplications (planner split-brain D-010, registry split-brain D-007), concurrency defects in the scheduler (D-008), mock LLM provider gaps (D-009), and unisolated root test scripts (D-011). Guardrail 3 governs this evaluation: debt items are prioritized based on verified risk and dependencies rather than executing broad uncoordinated deletions.

---

## 2. Comprehensive Technical Debt Matrix

| ID | Component / File | Severity | Finding Description | Evidence Classification | Impact on MCP Evolution |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TD-01** | `backend/planner/` vs `backend/agent/planner/` | **P0 - Critical** | **Planner Split-Brain (D-010)**: Dual incompatible planner implementations. Dormant planner expects unimplemented `llm.chat()` and mismatched schema. | [VERIFIED] | Blocks intelligent multi-step MCP tool planning if activated without compatibility adapter. |
| **TD-02** | `backend/tools/` vs `backend/agent/tools/` | **P0 - Critical** | **Registry Split-Brain (D-007)**: Dual conflicting `ToolRegistry` classes. `backend/tools/` contains static prompt metadata and 3 phantom tools. | [VERIFIED] | Tool discovery fragmentation; MCP tools cannot be registered in two disjoint registries. |
| **TD-03** | `backend/agent/scheduler.py` | **P1 - High** | **Scheduler Concurrency & Event Loop Conflict (D-008)**: `asyncio.run()` called per step inside sync loop. Throws `RuntimeError` if called from async caller. | [VERIFIED] | Blocks asynchronous non-blocking MCP stdio/SSE tool calls; prevents parallel execution. |
| **TD-04** | `backend/agent/llm/ollama.py` & `base.py` | **P1 - High** | **LLM Interface Incompleteness (D-009)**: `BaseLLMProvider` only defines `generate(prompt)`. Dormant planner calls `chat(messages)`. | [VERIFIED] | Structured JSON Schema tool-calling requires chat message format (`role`, `content`, `tool_calls`). |
| **TD-05** | `tests/test_planner_sprint32.py` | **P1 - High** | **Test Runner Pollution (D-011)**: Standalone test script with `sys.exit(1)` breaking `pytest tests/` discovery root. | [VERIFIED] | Breaks global CI test execution if root `tests/` path is targeted without filtering. |
| **TD-06** | `backend/agent/tools/registry.py` | **P2 - Medium** | **Parameter Validation Gap**: Tool execution does not validate arguments against JSON Schema prior to calling tool handlers. | [VERIFIED] | Invalid or hallucinated LLM arguments can cause unhandled Python exceptions during tool execution. |
| **TD-07** | `backend/agent/runtime.py` | **P2 - Medium** | **Missing Cancellation / Timeout Tokens**: No cooperative cancellation token passed into scheduler or tools. | [VERIFIED] | Runaway MCP tools cannot be aborted by the user without terminating the process. |
| **TD-08** | `backend/tools/tool_registry.py` | **P2 - Medium** | **Phantom Tool Definitions**: Tool metadata references `clipboard`, `password_generator`, `system_info` without executable backends. | [VERIFIED] | Causes `ToolNotFound` runtime exceptions if LLM selects metadata tools. |
| **TD-09** | `backend/agent/planner/planner.py` | **P3 - Low** | **Hardcoded Query Regexes**: All plan patterns hardcoded as regex dictionaries in `Planner._init_plan_patterns()`. | [VERIFIED] | Does not scale to dynamic third-party MCP tool ecosystems. |
| **TD-10** | `backend/tests/` | **P3 - Low** | **Missing Async Scheduler Unit Tests**: Existing 208 tests only exercise synchronous sequential flows. | [VERIFIED] | Need async pipeline test suite for DAG and parallel tool execution. |

---

## 3. Remediation Strategy & Guardrails

1. **Safety First**: Deprecation must follow a formal deprecation cycle (Mark Deprecated with logging warning -> Redirect callers to authoritative module -> Remove in subsequent sprint).
2. **Zero Regressions**: All 208 active passing tests must continue to pass at every milestone.
3. **No Phantom Tools**: Every tool presented to the planner must have a registered, executable `BaseTool` implementation.