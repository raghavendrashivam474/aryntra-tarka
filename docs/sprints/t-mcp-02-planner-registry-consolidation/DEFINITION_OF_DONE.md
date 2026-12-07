# Sprint T-MCP-02 — Definition of Done Checklist
> **Project:** Aryntra Tarka  
> **Sprint:** T-MCP-02 (Planner & Registry Consolidation)  

---

## 1. Technical Deliverables Checklist

- [x] **Task 1: Authoritative `BaseTool` Schema Extension**
  - [x] `RiskLevel` Enum (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) added to `backend/agent/tools/base.py`.
  - [x] `ToolDescriptor` dataclass implemented with parameter type mapping.
  - [x] `BaseTool.get_schema()` returns valid Draft 7 JSON schema dictionary.
  - [x] Built-in tools updated (`calculator.py`, `datetime_tool.py`, `filesystem.py`, `plugin_adapter.py`).
  - [x] `backend/tests/test_tool_descriptors.py` created and passing (4/4).

- [x] **Task 2: Authoritative `ToolRegistry` Hardening**
  - [x] Authoritative registry in `backend/agent/tools/registry.py` hardened.
  - [x] `get_tool_schema()`, `get_all_tool_schemas()`, `get_tool_schemas()`, `get_schemas_by_names()` implemented.
  - [x] Duplicate registration raises `ValueError`.
  - [x] Missing tool schema lookup raises `ToolError`.
  - [x] `backend/tests/test_tool_registry_schemas.py` created and passing (7/7).

- [x] **Task 3: Unified Canonical `ExecutionPlan` Contract**
  - [x] Canonical schemas in `backend/agent/planner/schemas.py`.
  - [x] `ExecutionPlanStep` backward compatibility aliases (`tool`, `id`, `inputs`).
  - [x] `ExecutionPlan` backward compatibility aliases (`plan`, `step_at`, `to_dict`, `from_dict`).
  - [x] Import alias `backend/agent/planner/schema.py` created.
  - [x] `backend/tests/test_execution_plan_schemas.py` created and passing (6/6).

- [x] **Task 4: `HybridPlanner` Implementation**
  - [x] `BasePlanner` abstract interface defined.
  - [x] `HybridPlanner` implemented in `backend/agent/planner/hybrid_planner.py`.
  - [x] Tier-1 deterministic regex fast-path executes in <1ms with zero LLM calls.
  - [x] Tier-2 LLM fallback dynamically consumes registry JSON schemas.
  - [x] Synchronous `plan()` and asynchronous `aplan()` supported.
  - [x] `create_plan` alias added to `backend/agent/planner/planner.py`.
  - [x] `backend/tests/test_hybrid_planner.py` created and passing (7/7).

- [x] **Task 5: Phase 1 Legacy Deprecation Shims**
  - [x] Re-export shims created with `DeprecationWarning(stacklevel=2)` in `backend/tools/` and `backend/planner/`.
  - [x] Zero files deleted in Phase 1 (ADR-0006).
  - [x] Full backward compatibility preserved for historical tests.
  - [x] `backend/tests/test_deprecation_warnings.py` created and passing (4/4).

---

## 2. Regression & Quality Verification

- [x] **100% Pass Rate**: 236 / 236 tests passing across `backend/tests/` and `backend/planner/tests/`.
- [x] **Zero Regressions**: All 208 baseline tests pass cleanly without modifications.
- [x] **Latency Invariant**: Fast-path benchmarked at `0.18ms` (< 1.0ms target).
- [x] **Pure Python Invariant**: No Rust compilation steps or binary dependencies introduced.
- [x] **Complete Documentation Package**: 11 standardized sprint documentation files created.
