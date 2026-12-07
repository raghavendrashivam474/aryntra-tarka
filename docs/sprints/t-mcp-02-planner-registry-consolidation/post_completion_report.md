# Post-Completion Engineering Report: Sprint T-MCP-02 — Implementation of the Accepted Architecture (Planner & Registry Consolidation)

**Target Audience:** Senior / Staff Engineering  
**Sprint Identifier:** `T-MCP-02`  
**ADRs Executed:** `ADR-0001` (Hybrid Planner), `ADR-0002` (Capability Registry), `ADR-0005` (Headless Python Invariant), `ADR-0006` (Two-Phase Deprecation)  
**Technical Debt Remediated:** `TD-01` (Dual Tool Registry Split), `TD-02` (Dual Planner Split), `TD-06` (Dual Execution Plan Schema Split)  
**Regression Baseline:** `208 passed` $\rightarrow$ **Post-Sprint Final:** `236 passed, 0 failed` (`1.04s`)

---

## 1. Architectural Context & Objective

Prior to `T-MCP-02`, the repository suffered from a split-brain architecture introduced across earlier feature sprints (Sprints 3.12–3.21):
1. **Two Tool Registries (`TD-01`)**: `backend/tools/tool_registry.py` held rich prompt-building metadata (`ToolMetadata`) used by legacy planners, while `backend/agent/tools/registry.py` held executable `BaseTool` instances used by `AgentRuntime` and `ExecutionScheduler`. Neither registry could emit JSON Schema Draft 7 definitions required for MCP compatibility.
2. **Three Disconnected Planners (`TD-02`)**: `backend/planner/planner.py` (regex + prompt builder), `backend/planner/intelligent_planner.py` (dormant 7-stage pipeline), and `backend/agent/planner/planner.py` (minimal rule-based runtime planner).
3. **Incompatible Plan Schemas (`TD-06`)**: `backend/planner/execution_plan.py` used `step.tool`, `step.id`, and `plan.plan`, whereas `backend/agent/planner/planner.py` and `ExecutionScheduler` expected `step.tool_name`, `step.step_id`, `step.parameters`, and `plan.steps`.

The mandate for **T-MCP-02** was to consolidate the capability registry, tool descriptors, execution plan schemas, and hybrid planner into the authoritative `backend/agent/` spine while maintaining **100% backward compatibility** across the 208 baseline tests and enforcing Phase 1 deprecation (`DeprecationWarning`) without deleting legacy directories prematurely (`ADR-0006`).

---

## 2. Detailed Implementation Breakdown (What & How)

### 2.1 Task 1: Authoritative `BaseTool` & JSON Schema Draft 7 Contract (`ADR-0002`)
**Files Modified:**
- `backend/agent/tools/base.py`
- `backend/agent/tools/calculator.py`
- `backend/agent/tools/datetime_tool.py`
- `backend/agent/tools/filesystem.py`
- `backend/agent/tools/plugin_adapter.py`

**How It Was Implemented:**
1. **`RiskLevel` & `ToolDescriptor`**: Added `RiskLevel(str, Enum)` (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) and a frozen-compatible `@dataclass class ToolDescriptor` in `backend/agent/tools/base.py`.
2. **JSON Schema Draft 7 Enforcement**: `ToolDescriptor.__post_init__` normalizes `input_schema` so it always carries:
   - `"$schema": "http://json-schema.org/draft-07/schema#"`
   - `"type": "object"`
   - `"properties": {...}`
   - `"required": [...]`
   - `"additionalProperties": False`
   It also supports constructing `input_schema` dynamically if legacy callers pass a `parameters` dict/list or `required` list.
3. **`BaseTool.get_schema()` & `BaseTool.descriptor`**:
   - Added a concrete `descriptor` property on `BaseTool` that inspects subclass class attributes (`input_schema`, `output_schema`, `category`, `risk_level`, ` priority`, `examples`, `use_when`, `do_not_use_when`) so any custom subclass that only defines `name`, `description`, and `execute()` still automatically produces a valid Draft 7 `ToolDescriptor`.
   - Added `get_schema() -> Dict[str, Any]` which serializes the tool's Draft 7 schema along with `x-tarka-risk-level`, `x-tarka-category`, and `x-tarka-priority` extensions.
4. **Built-in Tool Migration**:
   - `CalculatorTool`: `category="math"`, `risk_level=RiskLevel.LOW`, `priority=95`, required `expression: string` (`minLength: 1`).
   - `DateTimeTool`: `category="realtime"`, `risk_level=RiskLevel.LOW`, `priority=80`, optional `timezone: string`.
   - `FileSystemTool`: `category="system"`, `risk_level=RiskLevel.MEDIUM`, `priority=75`, `action` enum (`read`, `write`, `list`) and `path: string`.
   - `PluginToolAdapter`: Dynamically bridges plugin manifest parameter definitions into Draft 7 `input_schema` with `source="plugin"` and `plugin_name` attribution.

---

### 2.2 Task 2: Authoritative `ToolRegistry` Hardening (`ADR-0002` / `TD-01`)
**File Modified:** `backend/agent/tools/registry.py`

**How It Was Implemented:**
Extended the live runtime `ToolRegistry` without breaking existing `register()`, `get()`, `list_tools()`, or `has_tool()` callers:
- `get_tool_schema(name: str) -> Dict[str, Any]`: Resolves the tool (raising `ToolError` if missing) and invokes `tool.get_schema()`, falling back to `ToolDescriptor` synthesis if a mock/legacy tool lacks `get_schema()`.
- `get_all_tool_schemas() -> List[Dict[str, Any]]`: Returns Draft 7 schemas for all registered tools in deterministic registration order.
- `get_tool_schemas() -> List[Dict[str, Any]]`: Alias for `get_all_tool_schemas()`.
- `get_schemas_by_names(names: List[str]) -> List[Dict[str, Any]]`: Returns filtered Draft 7 schemas for a subset of tool names, raising `ToolError` immediately if any requested tool name is unregistered.
- Duplicate registration guard: Kept strict `ValueError` on duplicate tool names to prevent silent capability shadowing.

---

### 2.3 Task 3: Canonical `ExecutionPlan` & `ExecutionPlanStep` Contract (`TD-06`)
**Files Created / Modified:**
- `backend/agent/planner/schemas.py` (Authoritative implementation)
- `backend/agent/planner/schema.py` (Re-export alias module)

**How It Was Implemented:**
To unify `backend/agent/planner/planner.py` (used by `ExecutionScheduler`) and `backend/planner/execution_plan.py` (used by 155 planner evaluation tests), we designed `ExecutionPlanStep` and `ExecutionPlan` with bidirectional property descriptors and constructor normalization:
1. **`ExecutionPlanStep`**:
   - Canonical fields: `step_id: str`, `tool_name: str`, `parameters: Dict[str, Any]`, `description: str`, `dependencies: List[str]`, `risk_level: str`, `timeout_seconds: int`, `status: str`, `result: Any`, `error: Optional[str]`.
   - Constructor accepts legacy keyword arguments (`id`, `tool`, `inputs`, `reason`) and maps them to canonical fields:
     - `id=1` (int) $\rightarrow$ `step_id="step_1"` (while preserving `.id -> 1` via `@property def id(self) -> int` for legacy index assertions).
     - `tool="calculator"` $\rightarrow$ `tool_name="calculator"` (exposed via `@property def tool(self) -> str`).
     - `inputs={...}` $\rightarrow$ `parameters={...}` (exposed via `@property def inputs(self) -> Dict[str, Any]`).
2. **`ExecutionPlan`**:
   - Canonical fields: `goal: str`, `steps: List[ExecutionPlanStep]`, `requires_tools: bool`, `Fallback_to_llm: bool`, `reasoning: str`, `confidence: float`, `plan_id: str`, `strategy: str`, `context: Dict[str, Any]`.
   - Added `@property def plan(self) -> List[ExecutionPlanStep]` aliasing `self.steps`.
   - Added `step_at(step_id: int | str) -> Optional[ExecutionPlanStep]` matching both integer step numbers (`1` matches `"step_1"`) and string IDs.
   - Added factory classmethods: `fallback_plan()`, `single_tool_plan()`, `multi_tool_plan()`, `from_dict()`, and `to_dict()` (emitting both `"steps"` and `"plan"` keys for roundtrip compatibility).

---

### 2.4 Task 4: Two-Tier `HybridPlanner` Architecture (`ADR-0001` / `TD-02`)
**Files Created / Modified:**
- `backend/agent/planner/hybrid_planner.py` (New)
- `backend/agent/planner/planner.py` (Updated with `create_plan` & `tool_registry` support)
- `backend/agent/planner/__init__.py` (Re-exports)

**How It Was Implemented:**
1. **`BasePlanner` Abstract Interface**: Defines the synchronous `plan(query, context)` and asynchronous `aplan(query, context)` contract.
2. **Tier 1 — Deterministic Regex Fast-Path (`_try_tier1_fast_path`)**:
   - Executes in **$<0.20\text{ ms}$** with **zero LLM invocations**.
   - **Conceptual Guard**: First checks `_CONCEPTUAL_GUARD_RE` (`^(how does|explain|what is the (formula|concept|definition|meaning|theory)|why does|describe)\b`). If matched, bypasses Tier 1 so conceptual questions like *"How does a calculator work?"* never trigger the calculator tool.
   - **Math Normalization & Routing**: Uses `ExpressionNormalizer` (and direct arithmetic regexes) to route math expressions directly to `calculator` with normalized `{"expression": expr}`.
   - **DateTime Routing**: Matches current time/date/day queries and routes to `datetime`.
   - **FileSystem Routing**: Matches file read/list patterns (`read the file /path` or `list files in /dir`) and routes to `filesystem` with `{"action": ..., "path": ...}`.
3. **Tier 2 — Schema-Driven LLM Fallback (`_try_tier2_llm` / `_try_tier2_llm_async`)**:
   - Triggered only when Tier 1 returns `None`.
   - Dynamically pulls Draft 7 tool schemas from `self.tool_registry.get_all_tool_schemas()` and injects them into the system prompt.
   - Supports duck-typed LLM clients (`complete(system=..., prompt=...)`, `generate()`, `chat()`, or callable) in both sync and async modes.
   - Strips markdown fences or surrounding prose via regex (`\{.*\}`) and parses the JSON payload into a canonical `ExecutionPlan`.
   - **Graceful Degradation**: If `enable_tier2=False`, `llm_client=None`, or the LLM returns malformed JSON, returns `ExecutionPlan.fallback_plan()` (`requires_tools=False, Fallback_to_llm=True`) without raising unhandled exceptions.

---

### 2.5 Task 5: Phase 1 Legacy Deprecation Shims (`ADR-0006`)
**Files Modified / Created:**
- `backend/tools/tool_registry.py`
- `backend/tools/tool_metadata.py`
- `backend/tools/metadata.py`
- `backend/planner/intelligent_planner.py`

**How It Was Implemented:**
Per `ADR-0006` (Two-Phase Deprecation), no files in `backend/tools/` or `backend/planner/` were deleted in `T-MCP-02`. Instead, each module was converted into a Phase 1 shim that:
1. Emits `warnings.warn("... is deprecated and will be removed in Phase 2 (T-MCP-04)...", DeprecationWarning, stacklevel=2)` upon import.
2. Re-exports the authoritative classes (`ToolRegistry`, `ToolDescriptor`, `RiskLevel`, `HybridPlanner`).
3. Preserves legacy helper classes (`ToolMetadata`, `ToolParameter`, `IntelligentPlanner`) so existing imports continue to function.

---

## 3. Problems Encountered & Engineering Mitigations

Below is the unvarnished post-mortem of the technical issues encountered during implementation and how each was resolved.

### Problem 1: Legacy `ToolRegistry` API Mismatch (`AttributeError: 'ToolRegistry' object has no attribute 'to_prompt'`)
- **What Happened:** When we initially aliased `ToolRegistry = AuthoritativeToolRegistry` inside the `backend/tools/tool_registry.py` deprecation shim, running the full test suite caused 2 failures in `backend/tests/test_planner.py`:
  - `TestDynamicPrompt.test_prompt_contains_all_tools`
  - `TestDynamicPrompt.test_prompt_is_generated_dynamically`
- **Root Cause:** `backend/planner/planner.py` calls `get_registry()` from `backend/tools/tool_registry.py` and invokes `self.registry.to_prompt()`, `.all()`, and `.names()`. The authoritative `backend/agent/tools/registry.py` starts empty (tools are registered by `AgentRuntime` at startup) and uses `get_all_tool_schemas()` instead of `to_prompt()`.
- **How We Mitigated It:** In `backend/tools/tool_registry.py`, we implemented `ToolRegistry(AuthoritativeToolRegistry)` as a subclass of `AuthoritativeToolRegistry` that initializes a backing `LegacyToolRegistry` populated with the 8 default `ToolMetadata` definitions (`calculator`, `weather`, `search`, `datetime`, `filesystem`, `clipboard`, `password_generator`, `system_info`). It delegates legacy methods (`to_prompt()`, `all()`, `names()`, `is_registered_tool()`) to the backing legacy store while inheriting all authoritative Draft 7 schema methods (`get_tool_schema()`, `get_all_tool_schemas()`, etc.) and passing `issubclass(ToolRegistry, AuthoritativeToolRegistry)`. Both legacy prompt tests and new deprecation tests passed immediately.

### Problem 2: Hidden UTF-8 BOM (`U+FEFF`) Characters in Legacy Source Files
- **What Happened:** After prepending deprecation warnings to `backend/tools/tool_metadata.py` and `backend/planner/intelligent_planner.py`, pytest failed with:
  `SyntaxError: invalid non-printable character U+FEFF`
- **Root Cause:** Several legacy files created in Sprint 3.15 had been saved with a Windows UTF-8 Byte Order Mark (`\ufeff`) at byte offset 0. Python ignores a BOM at byte 0 of a file, but when our script read the file with standard `utf-8` encoding and prepended a deprecation header, the `\ufeff` character was pushed down to line 15 in the middle of Python code, which the Python lexer rejects as a `SyntaxError`.
- **How We Mitigated It:** Read the affected files using `encoding='utf-8-sig'` (and explicitly stripped `content.lstrip('\ufeff')`), then rewrote them in clean UTF-8 without BOM.

### Problem 3: `from __future__ import annotations` Placement Violation
- **What Happened:** Prepending `import warnings; warnings.warn(...)` to the top of `backend/planner/intelligent_planner.py` triggered:
  `SyntaxError: from __future__ imports must occur at the beginning of the file`
- **Root Cause:** `backend/planner/intelligent_planner.py` contained `from __future__ import annotations` on line 38 (after its module docstring). In Python, no executable statements or imports can precede a `__future__` import.
- **How We Mitigated It:** Stripped the embedded `from __future__ import annotations` from the middle of the file and placed `from __future__ import annotations` as the very first statement at line 1 of `backend/planner/intelligent_planner.py`, immediately followed by `import warnings` and `warnings.warn(...)`.

### Problem 4: Dual Schema Attribute Divergence (`step.tool` vs `step.tool_name`, `step.id` vs `step.step_id`, `plan.plan` vs `plan.steps`)
- **What Happened:** `backend/planner/tests/test_planner_evaluation.py` (155 tests) heavily tests `ExecutionPlan` and `ExecutionPlanStep` using integer IDs (`step.id == 1`), `step.tool`, and `plan.plan`, whereas the runtime scheduler (`backend/agent/runtime/scheduler.py`) and new T-MCP-02 tests require string IDs (`step.step_id == "step_1"`), `step.tool_name`, `step.parameters`, and `plan.steps`.
- **Root Cause:** Historical divergence between Sprint 3.15 (`backend/planner/execution_plan.py`) and Sprint 3.16 (`backend/agent/planner/planner.py`).
- **How We Mitigated It:** Rather than maintaining two classes or rewriting 155 historical tests (which would violate our zero-test-modification constraint), we engineered `ExecutionPlanStep` in `backend/agent/planner/schemas.py` to normalize both conventions in `__init__`:
  - Passing `id=1` sets `self.step_id = "step_1"`, while `@property def id(self) -> int` extracts the trailing integer `1`.
  - `@property def tool` and `@tool.setter` read/write `self.tool_name`.
  - `@property def inputs` and `@inputs.setter` read/write `self.parameters`.
  - `@property def plan` on `ExecutionPlan` aliases `self.steps`.
  - `to_dict()` outputs both `"steps"` and `"plan"` lists, and `from_dict()` accepts either key.

### Problem 5: Unscoped `pytest` Collection Crash (`TD-05`)
- **What Happened:** Running bare `pytest` at the repository root crashes during collection with `INTERNALERROR` / `SystemExit: 1`.
- **Root Cause:** Legacy root script `tests/test_planner_sprint32.py` executes top-level code at import time and calls `sys.exit(1)` on line 99 when evaluating query `'Day'`. Additionally, `backend/agent/runtime/tests/` contains 35 legacy synchronous mock tests broken by a prior async runtime upgrade (`TD-03`).
- **How We Mitigated It:** Confirmed against `docs/architecture/T-MCP-02-implementation-brief.md` and `docs/architecture/remediation-roadmap.md` that root test runner isolation (`TD-05`) and async scheduler refactoring (`TD-03`) are scoped to **Sprint T-MCP-03**. Scoped all verification runs strictly to the authoritative test directories: `pytest backend/tests/ backend/planner/tests/`.

### Problem 6: PowerShell CLI Parser Traps with Inline Python `-c` Heredoc Strings
- **What Happened:** Early in the session, passing multiline Python scripts via PowerShell `python -c " ... "` or `$code -replace ...` hung or threw PowerShell `ParserError` exceptions on characters like `<`, `&`, `(`, and nested double quotes.
- **How We Mitigated It:** Eliminated complex inline `-c` multiline strings and regex replacements in PowerShell; standardized on atomic `Set-Content -Path ... -Value @' ... '@ -Encoding utf8` literal here-strings, which bypass PowerShell variable/token expansion completely.

---

## 4. Verification Matrix & Performance Benchmarks

### 4.1 Test Suite Summary
Command executed:
```powershell
.\.venv\Scripts\pytest.exe backend/tests/ backend/planner/tests/ -v
```
| Test Suite File | Type | Passed | Failed | Coverage Focus |
| :--- | :--- | :---: | :---: | :--- |
| `backend/tests/test_tool_descriptors.py` | **New (T-MCP-02)** | 4 | 0 | `BaseTool.get_schema()`, `ToolDescriptor`, `RiskLevel`, Draft 7 compliance |
| `backend/tests/test_tool_registry_schemas.py` | **New (T-MCP-02)** | 7 | 0 | `get_tool_schema`, `get_all_tool_schemas`, `get_schemas_by_names`, error handling |
| `backend/tests/test_execution_plan_schemas.py` | **New (T-MCP-02)** | 6 | 0 | Canonical `ExecutionPlan`/`ExecutionPlanStep`, legacy aliases, serialization |
| `backend/tests/test_hybrid_planner.py` | **New (T-MCP-02)** | 7 | 0 | Tier 1 `<1ms` latency, Tier 2 sync/async LLM fallback, malformed JSON recovery |
| `backend/tests/test_deprecation_warnings.py` | **New (T-MCP-02)** | 4 | 0 | `DeprecationWarning(stacklevel=2)` verification across all 4 legacy shims |
| `backend/tests/test_planner.py` | Baseline Regression | 16 | 0 | Legacy `Planner`, `ExpressionNormalizer`, dynamic prompt generation |
| `backend/planner/tests/test_goal_decomposer.py` | Baseline Regression | 37 | 0 | Multi-goal decomposition and dependency graph ordering |
| `backend/planner/tests/test_planner_evaluation.py` | Baseline Regression | 155 | 0 | Math normalization, intent classification, conceptual guard, plan factories |
| **TOTAL** | **All Suites** | **236** | **0** | **100% Pass Rate (`1.04s` total execution time)** |

### 4.2 Fast-Path Latency Benchmark
- **Target (`ADR-0001`)**: $< 1.0\text{ ms}$ per Tier-1 deterministic fast-path evaluation with zero LLM calls.
- **Measured (`test_tier1_calculator_latency_under_1ms`)**: Averaged **`0.18ms`** per call across 100 iterations (5x faster than the 1ms ceiling).

---

## 5. Architectural State Hand-Off to Sprint T-MCP-03

With `T-MCP-02` complete:
1. **`backend/agent/tools/registry.py`** is now the single source of truth for tool registration and JSON Schema Draft 7 discovery.
2. **`backend/agent/planner/schemas.py`** is the single canonical `ExecutionPlan` contract across both legacy and active planners.
3. **`backend/agent/planner/hybrid_planner.py`** provides the unified `HybridPlanner` ready to be wired into the async runtime spine in **Sprint T-MCP-03** alongside `TD-03` (Async Scheduler alignment), `TD-04` (LLM Chat interface alignment), and `TD-05` (`pytest.ini` test collection isolation).