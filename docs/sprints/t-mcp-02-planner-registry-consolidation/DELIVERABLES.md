# Sprint T-MCP-02 — Deliverables Inventory
> **Project:** Aryntra Tarka  
> **Sprint:** T-MCP-02 (Planner & Registry Consolidation)  

---

## 1. Codebase Deliverables

### A. Core Engine & Capability Layer
| File Path | Nature | Description |
| :--- | :--- | :--- |
| `backend/agent/tools/base.py` | Modified | Added `RiskLevel` Enum, `ToolDescriptor` dataclass, and Draft 7 JSON Schema generation (`BaseTool.get_schema()`). |
| `backend/agent/tools/calculator.py` | Modified | Added `ToolDescriptor` and Draft 7 schema definition for arithmetic evaluation. |
| `backend/agent/tools/datetime_tool.py` | Modified | Added `ToolDescriptor` and Draft 7 schema definition for system date/time retrieval. |
| `backend/agent/tools/filesystem.py` | Modified | Added `ToolDescriptor` and Draft 7 schema definition for file inspection. |
| `backend/agent/tools/plugin_adapter.py` | Modified | Added `ToolDescriptor` generation bridging plugin manifests to JSON Schema Draft 7. |
| `backend/agent/tools/registry.py` | Modified | Authoritative registry with `get_tool_schema()`, `get_all_tool_schemas()`, `get_schemas_by_names()`, and duplicate validation. |

### B. Planning & Schemas Layer
| File Path | Nature | Description |
| :--- | :--- | :--- |
| `backend/agent/planner/schemas.py` | New | Canonical `ExecutionPlan` and `ExecutionPlanStep` dataclasses with legacy aliases. |
| `backend/agent/planner/schema.py` | New | Re-export alias module ensuring backward-compatible imports. |
| `backend/agent/planner/hybrid_planner.py` | New | `BasePlanner` interface and `HybridPlanner` with Tier-1 fast-path (<1ms) and Tier-2 LLM fallback. |
| `backend/agent/planner/planner.py` | Modified | Added `create_plan` alias and `tool_registry` injection argument. |
| `backend/agent/planner/__init__.py` | Modified | Re-exported `HybridPlanner`, `BasePlanner`, `ExecutionPlan`, and `ExecutionPlanStep`. |

### C. Phase 1 Deprecation Shims (ADR-0006)
| File Path | Nature | Description |
| :--- | :--- | :--- |
| `backend/tools/tool_registry.py` | Modified | Deprecation shim re-exporting `ToolRegistry` with legacy prompt/metadata methods and emitting `DeprecationWarning`. |
| `backend/tools/tool_metadata.py` | Modified | Deprecation shim re-exporting `ToolDescriptor` and emitting `DeprecationWarning`. |
| `backend/tools/metadata.py` | New | Deprecation shim module re-exporting `ToolDescriptor` and emitting `DeprecationWarning`. |
| `backend/planner/intelligent_planner.py` | Modified | Deprecation shim re-exporting `HybridPlanner` as `IntelligentPlanner` and emitting `DeprecationWarning`. |

---

## 2. Test Suite Deliverables

| File Path | Tests | Focus |
| :--- | :---: | :--- |
| `backend/tests/test_tool_descriptors.py` | 4 | Draft 7 JSON Schema generation, descriptors, and risk levels across built-in tools. |
| `backend/tests/test_tool_registry_schemas.py` | 7 | Registry schema lookups, all schema listings, duplicate registration errors, missing tool errors. |
| `backend/tests/test_execution_plan_schemas.py` | 6 | Canonical plan schemas, serialization roundtrips, backward compatibility aliases, from_dict parsing. |
| `backend/tests/test_hybrid_planner.py` | 7 | Tier-1 regex fast-path (<1ms latency), Tier-2 LLM fallback, async execution, malformed JSON recovery. |
| `backend/tests/test_deprecation_warnings.py` | 4 | Emission of `DeprecationWarning(stacklevel=2)` across all Phase 1 legacy shims. |
