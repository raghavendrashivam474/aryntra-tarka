# Sprint T-MCP-02 — Pre-Sprint Baseline State
> **Project:** Aryntra Tarka  
> **Sprint:** T-MCP-02 (Planner & Registry Consolidation)  
> **Pre-Sprint Git Baseline:** `9c5bc8d` (Conclusion of Sprint T-MCP-01)  
> **Pre-Sprint Test Baseline:** 208 Passed across `backend/tests/` and `backend/planner/tests/`  

---

## 1. Pre-Sprint Architecture State & Discrepancies

At the start of Sprint T-MCP-02, the repository exhibited three critical architectural splits cataloged during Sprint T-MCP-00 and evaluated in Sprint T-MCP-01:
PRE-SPRINT SPLIT REPOSITORY TOPOLOGY:

```text
[ Capability Registries ]
├── backend/tools/tool_registry.py (Legacy metadata registry used by backend/planner)
└── backend/agent/tools/registry.py (Authoritative runtime registry used by AgentRuntime)
└── ISSUE: Incompatible schemas, split registrations, missing Draft 7 JSON schemas.

[ Planning Engines ]
├── backend/planner/planner.py (Legacy regex heuristic planner)
├── backend/planner/intelligent_planner.py (Dormant LLM planner prototype)
└── backend/agent/planner/planner.py (Simplified runtime planner)
└── ISSUE: Inconsistent plan step data structures, split prompt builders.

[ Plan Schema Definitions ]
├── backend/planner/planner.py (Plan/PlanStep)
├── backend/planner/execution_plan.py (ExecutionPlan/ExecutionPlanStep)
└── backend/agent/planner/ (No unified schema definition)
└── ISSUE: Missing field parity (tool vs tool_name, id vs step_id).
```

---

## 2. Pre-Sprint Test Suite Baseline

The authoritative regression test suite comprised **208 tests**:
- `backend/tests/test_planner.py`: 18 tests
- `backend/planner/tests/test_goal_decomposer.py`: 35 tests
- `backend/planner/tests/test_planner_evaluation.py`: 155 tests
- **Total Passing Baseline**: 208 tests (100% passing)

*Note on Historical Debt*: Direct full repository pytest (`pytest -q`) encountered `INTERNALERROR` / `SystemExit: 1` caused by `tests/test_planner_sprint32.py` (scheduled for isolation in T-MCP-03 as TD-05). `backend/agent/runtime/tests/` contained 35 legacy sync assertion failures due to a historical Layer 3 async upgrade (scheduled for remediation in T-MCP-03 as TD-03). The authoritative approved baseline was strictly `backend/tests/` + `backend/planner/tests/`.

---

## 3. Pre-Sprint Technical Debt Inventory

| Item | Area | Root Cause & Impact |
| :--- | :--- | :--- |
| **TD-01** | Tool Registries | Two competing registries prevented unified capability discovery and blocked MCP tool integration. |
| **TD-02** | Planners | Dormant `IntelligentPlanner` had broken imports and was never integrated into the live agent runtime. |
| **TD-06** | Execution Plan Schemas | Multiple incompatible `Plan` and `ExecutionPlan` dataclasses prevented interchangeable planner backends. |
