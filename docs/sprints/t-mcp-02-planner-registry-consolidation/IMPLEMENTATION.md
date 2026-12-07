# Sprint T-MCP-02 — Implementation Details
> **Project:** Aryntra Tarka  
> **Sprint:** T-MCP-02 (Planner & Registry Consolidation)  

---

## 1. Technical Architecture & Component Implementation

### Task 1: Authoritative `BaseTool` JSON Schema Draft 7 Extension
In `backend/agent/tools/base.py`:
- Defined `RiskLevel(Enum)` with values `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.
- Defined `ToolDescriptor` dataclass containing `name`, `description`, `parameters`, `required`, `returns`, `risk_level`, `category`, `examples`, `use_when`, `do_not_use_when`, and `priority`.
- Implemented `BaseTool.get_schema()` which returns a validated JSON Schema Draft 7 dictionary:
  ```python
  {
      "$schema": "[http://json-schema.org/draft-07/schema#](http://json-schema.org/draft-07/schema#)",
      "type": "object",
      "title": self.name,
      "description": self.description,
      "properties": properties,
      "required": required,
      "additionalProperties": False,
      "x-tarka-risk-level": descriptor.risk_level.value,
      "x-tarka-category": descriptor.category,
      "x-tarka-priority": descriptor.priority,
  }

```

* Migrated all built-in tools (`CalculatorTool`, `DateTimeTool`, `FileSystemTool`, and `PluginToolAdapter`) to implement explicit descriptor definitions and dynamic Draft 7 schema generation.

### Task 2: Authoritative `ToolRegistry` Hardening

In `backend/agent/tools/registry.py`:

* Hardened the singleton `ToolRegistry` with authoritative schema lookup methods:
* `get_tool_schema(tool_name: str) -> Dict[str, Any]`
* `get_all_tool_schemas() -> List[Dict[str, Any]]`
* `get_tool_schemas() -> List[Dict[str, Any]]` (alias for backward compatibility)
* `get_schemas_by_names(names: List[str]) -> List[Dict[str, Any]]`


* Added strict safety checks:
* Attempting to register a duplicate tool name raises `ValueError`.
* Attempting to fetch schema for an unregistered tool raises `ToolError`.



### Task 3: Unified Canonical `ExecutionPlan` Contract

In `backend/agent/planner/schemas.py` and `backend/agent/planner/schema.py`:

* Implemented `ExecutionPlanStep` with fields: `step_id`, `tool_name`, `parameters`, `description`, `dependencies`, `risk_level`, `timeout_seconds`, `status`, `result`, `error`.
* **Backward compatibility aliases:** `step.tool <-> step.tool_name`, `step.id <-> step.step_id`, `step.inputs <-> step.parameters`.


* Implemented `ExecutionPlan` with fields: `plan_id`, `goal`, `steps`, `strategy`, `context`, `created_at`, `status`.
* **Backward compatibility aliases:** `plan.plan <-> plan.steps`, `plan.step_at(index)`, `plan.to_dict()`, `ExecutionPlan.from_dict()`.


* Created factory class methods `ExecutionPlan.create_fallback()`, `ExecutionPlan.create_single_tool()`, and `ExecutionPlan.create_multi_tool()`.

### Task 4: `HybridPlanner` (Tier 1 Fast-Path + Tier 2 LLM Fallback)

In `backend/agent/planner/hybrid_planner.py`:

* Implemented `BasePlanner` abstract interface requiring synchronous `plan(query)` and asynchronous `aplan(query)`.
* Implemented `HybridPlanner` with two-tier resolution:
* **Tier 1 (Deterministic Regex Fast-Path):** Evaluates regex patterns for `Calculator`, `DateTime`, and `FileSystem` in `< 0.20ms` with zero LLM invocations.
* **Tier 2 (LLM Fallback):** If fast-path regex does not match, dynamically loads all Draft 7 tool schemas from `ToolRegistry`, constructs structured planning prompts, and parses LLM JSON completions into canonical `ExecutionPlan` instances.


* Added `create_plan` alias to `backend/agent/planner/planner.py` accepting optional `tool_registry`.

### Task 5: Phase 1 Legacy Deprecation Shims (ADR-0006)

* Created backward-compatible re-export shims in:
* `backend/tools/tool_registry.py`
* `backend/tools/tool_metadata.py`
* `backend/tools/metadata.py`
* `backend/planner/intelligent_planner.py`


* Emitted `DeprecationWarning(stacklevel=2)` informing callers of scheduled Phase 2 (`T-MCP-04`) directory removal.
* Maintained legacy metadata methods (`to_prompt()`, `all()`, `_register_defaults()`) on legacy classes ensuring all historical tests pass without modification.

```