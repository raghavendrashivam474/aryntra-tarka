# Sprint T-MCP-02 — Objectives & Requirements
> **Project:** Aryntra Tarka  
> **Sprint:** T-MCP-02 (Planner & Registry Consolidation)  
> **Target Baseline:** Elimination of TD-01, TD-02, and TD-06  

---

## 1. Primary Objectives

| Objective ID | Description | Target Deliverable | Status |
| :--- | :--- | :--- | :--- |
| **OBJ-01** | **BaseTool Schema Extension** | Extend `backend/agent/tools/base.py` with Draft 7 JSON Schema generation (`get_schema()`), `ToolDescriptor`, and `RiskLevel` Enum. Migrate all built-in tools. | ✅ Complete |
| **OBJ-02** | **Tool Registry Hardening** | Hardened `backend/agent/tools/registry.py` with schema retrieval methods (`get_tool_schema`, `get_all_tool_schemas`, `get_tool_schemas`, `get_schemas_by_names`). Strict duplicate & missing checks. | ✅ Complete |
| **OBJ-03** | **Unified ExecutionPlan Contract** | Create canonical `ExecutionPlan` and `ExecutionPlanStep` in `backend/agent/planner/schemas.py` and `schema.py` alias with complete backward-compatibility properties. | ✅ Complete |
| **OBJ-04** | **Hybrid Planner Implementation** | Implement `HybridPlanner` (`backend/agent/planner/hybrid_planner.py`) combining Tier-1 regex fast-path (<1ms) and Tier-2 LLM fallback. | ✅ Complete |
| **OBJ-05** | **Phase 1 Legacy Deprecation** | Implement runtime deprecation shims emitting `DeprecationWarning` for `backend/tools/` and `backend/planner/intelligent_planner.py` without deleting directories (ADR-0006). | ✅ Complete |
| **OBJ-06** | **Zero Regression Assurance** | Maintain 100% pass rate on the 208 existing tests while adding comprehensive tests for all new schemas, registries, planner, and shims. | ✅ Complete |

---

## 2. Technical Debt Remediation Mapping

| Tech Debt ID | Description | Remediation in T-MCP-02 |
| :--- | :--- | :--- |
| **TD-01** | Dual Tool Registry Split (`backend/tools/` vs `backend/agent/tools/`) | Consolidated onto `backend/agent/tools/registry.py`. Legacy registry converted to deprecation shim. |
| **TD-02** | Dual Planner Split (`backend/planner/` vs `backend/agent/planner/`) | Unified under `HybridPlanner` (`backend/agent/planner/hybrid_planner.py`). Legacy planner aliased with deprecation warning. |
| **TD-06** | Dual Execution Plan Schema Split | Consolidated onto `backend/agent/planner/schemas.py` with bidirectional legacy aliases (`tool`, `id`, `plan`, `step_at`, `to_dict`, `from_dict`). |

---

## 3. Explicit Constraints & Guardrails

1. **Preserve Execution Spine**: Do not construct a second runtime or execution engine. The execution spine remains `AgentRuntime` -> `ExecutionScheduler` -> `ToolRegistry` -> `PluginManager`.
2. **Headless Python Independence (ADR-0005)**: No mandatory Rust dependencies or compilation steps.
3. **Sub-Millisecond Fast-Path**: Deterministic regex evaluations must complete in `< 1.0ms` with zero LLM API invocations.
4. **Two-Phase Deprecation (ADR-0006)**: Phase 1 only creates re-export shims and emits warnings; zero files in legacy directories deleted during this sprint.
5. **No Blind Activation**: `IntelligentPlanner` is aliased and deprecated, not blindly dropped into the runtime.
