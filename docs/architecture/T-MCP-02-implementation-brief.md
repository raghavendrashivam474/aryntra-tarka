# Implementation Brief: Sprint `T-MCP-02` (Planner & Registry Consolidation)

## 1. Overview & Objectives
Sprint `T-MCP-02` initiates the active implementation phase of the Aryntra Tarka MCP Host evolution. It directly resolves the two critical P0 technical debt items identified during Sprint `T-MCP-01`:

* **Planner Split-Brain (`TD-01` / `D-010`):** Reconciles the live synchronous regex planner with the dormant LLM planner into a unified `HybridPlanner`.
* **Capability Registry Split-Brain (`TD-02` / `D-007`):** Establishes `backend/agent/tools/registry.py` as the sole authoritative registry, equipped with standard JSON Schema Draft 7 descriptors.

---

## 2. Mandatory Guardrails & Acceptance Criteria

### Strict Guardrails
* **Zero Test Regressions:** All 208 existing tests in `backend/tests/` and `backend/planner/tests/` must pass at every step.
* **Deterministic Fast-Path Preservation:** Regex query planning must remain synchronous/zero-overhead (`<1ms` latency) with zero LLM API calls.
* **Graceful Deprecation:** Legacy paths (`backend/tools/`, `backend/planner/`) must remain importable during Phase 1 via alias wrappers emitting `DeprecationWarning`.

---

## 3. Detailed Work Breakdown & Code Contracts

### Task 1: Authoritative `BaseTool` JSON Schema Extension
* **File:** `backend/agent/tools/base.py`
* **Specification:**
  ```python
  from abc import ABC, abstractmethod
  from dataclasses import dataclass, field
  from enum import Enum
  from typing import Any, Optional

  class RiskLevel(str, Enum):
      READ_ONLY = "read_only"
      LOW_RISK = "low_risk"
      HIGH_RISK = "high_risk"
      CRITICAL = "critical"

  @dataclass
  class ToolDescriptor:
      name: str
      description: str
      parameters: dict[str, Any]  # JSON Schema Draft 7
      risk_level: RiskLevel = RiskLevel.LOW_RISK
      timeout_seconds: float = 30.0

  class BaseTool(ABC):
      name: str
      description: str
      risk_level: RiskLevel = RiskLevel.LOW_RISK
      timeout_seconds: float = 30.0

      @abstractmethod
      def execute(self, **kwargs) -> Any: ...

      def get_schema(self) -> ToolDescriptor:
          """Returns JSON Schema Draft 7 descriptor for LLM tool calling."""
          ...

```

### Task 2: Authoritative Unified `ToolRegistry` Hardening

* **File:** `backend/agent/tools/registry.py`
* **Specification:**
* Add `get_all_tool_schemas() -> list[ToolDescriptor]`.
* Add `get_schemas_by_names(names: list[str]) -> list[ToolDescriptor]`.
* Implement dynamic metadata registration for both native `BaseTool` instances and external tool descriptors.



### Task 3: Unified `ExecutionPlan` & Step Contract

* **File:** `backend/agent/planner/schemas.py`
* **Specification:**
```python
@dataclass
class ExecutionPlanStep:
    step_id: str
    tool_name: str
    parameters: dict[str, Any]
    dependencies: list[str] = field(default_factory=list)
    description: Optional[str] = None

@dataclass
class ExecutionPlan:
    steps: list[ExecutionPlanStep]
    query: str
    fast_path: bool = False
    context: dict[str, Any] = field(default_factory=dict)

    # Backward compatibility aliases for dormant planner tests:
    @property
    def plan(self) -> list[ExecutionPlanStep]:
        return self.steps

```



### Task 4: `HybridPlanner` Implementation

* **File:** `backend/agent/planner/hybrid_planner.py`
* **Specification:**
```python
class HybridPlanner(BasePlanner):
    def __init__(
        self,
        tool_registry: ToolRegistry,
        llm_provider: Optional[BaseLLMProvider] = None,
        enable_tier2_llm: bool = True
    ):
        self.tool_registry = tool_registry
        self.llm_provider = llm_provider
        self.enable_tier2_llm = enable_tier2_llm
        self._regex_planner = Planner(tool_registry=tool_registry)

    def create_plan(self, query: str, context: Optional[ExecutionContext] = None) -> ExecutionPlan:
        # Tier-1: Regex Fast-Path (<1ms)
        fast_plan = self._regex_planner.create_plan(query, context)
        if fast_plan and len(fast_plan.steps) > 0 and fast_plan.steps[0].tool_name != "unknown":
            return fast_plan

        # Tier-2: LLM Multi-Step Plan (if provider available)
        if self.enable_tier2_llm and self.llm_provider:
            return self._create_llm_plan(query, context)

        return fast_plan

```



### Task 5: Legacy Module Deprecation Aliasing

* **Files:**
* `backend/tools/tool_registry.py`: Re-export `backend.agent.tools.registry.ToolRegistry` with `warnings.warn()`.
* `backend/tools/metadata.py`: Re-export `ToolDescriptor` with `warnings.warn()`.
* `backend/planner/intelligent_planner.py`: Re-export `HybridPlanner` with `warnings.warn()`.



---

## 4. Test Suite Requirements for `T-MCP-02`

* `backend/tests/test_tool_descriptors.py`: Verify all builtin tools produce valid JSON Schema Draft 7 specifications.
* `backend/tests/test_hybrid_planner.py`: Verify Tier-1 regex resolution in `<1ms` and Tier-2 LLM fallback with mock provider.
* `backend/tests/test_deprecation_warnings.py`: Verify importing legacy modules triggers `DeprecationWarning` while maintaining API compatibility.
* **Regression Check:** All 208 existing tests must continue passing.

```