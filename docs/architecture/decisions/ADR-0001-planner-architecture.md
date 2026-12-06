# ADR-0001: Planner Architecture and Incremental Evolution

## Status
Accepted (Recommended by Architecture Lead; Pending Project Owner Sign-Off)

## Date
2026-04-03

## Decision Owners
* Architecture Lead
* Project Owner (Approval Gate Required Before Runtime Migration)

## Context
`T-MCP-00` verified discrepancy `D-010`: Aryntra Tarka maintains two disconnected planning subsystems:

1. A live, synchronous regex planner (`backend/agent/planner/planner.py`) instantiated by `AgentService`.
2. A dormant, asynchronous LLM-backed JSON planner (`backend/planner/intelligent_planner.py`) evaluated only in offline tests.

As Tarka prepares to integrate external capabilities via the Model Context Protocol (MCP), the live regex planner cannot dynamically route to tools discovered at runtime. However, the dormant planner cannot be activated directly because its plan schema, provider expectations, and execution contracts conflict with the live runtime.

### Current Implementation
* `AgentService` instantiates `Planner(plugin_registry=registry)`.
* `AgentRuntime._build_tasks()` calls `self.planner.plan(goal.description)` synchronously and accesses `plan.steps[0].tool_name`.
* `IntelligentPlanner` in `backend/planner/` produces an incompatible `ExecutionPlan` (`plan.plan[0].tool`), expects `self._llm.chat()`, and relies on hardcoded metadata containing phantom tools (`clipboard`, `password_generator`, `system_info`).

### Evidence
* `backend/agent/services/agent.py`: Lines 47–50
* `backend/agent/planner/planner.py`: Lines 22–33
* `backend/agent/runtime/runtime.py`: Lines 160–183 (`_build_tasks`)
* `backend/planner/intelligent_planner.py`: Lines 80–120
* `backend/planner/execution_plan.py`: Lines 22–45, 60–85
* `backend/planner/tool_metadata.py`: Lines 140–225

## Problem Statement
Swapping `IntelligentPlanner` into `AgentRuntime` causes an immediate fatal crash:

```text
AttributeError: 'ExecutionPlan' object has no attribute 'steps'
AttributeError: 'OllamaLLMProvider' object has no attribute 'chat'

```

Conversely, keeping only the regex planner prevents MCP tool execution.

## Constraints

* Must not break existing regression tests (208 passing tests).
* Must preserve sub-millisecond response times for simple arithmetic and datetime queries.
* Must adhere to Constitution Principle 1 (Runtime Stability).
* Must dynamically reflect tools registered via plugins and MCP clients.

## Considered Options

* **Option A:** Preserve current regex planner; delete dormant planner.
* **Option B:** Direct replacement of live planner with dormant LLM planner.
* **Option C:** Incremental planner evolution with a canonical schema, tiered intent routing, and compatibility adapter.

## Evaluation

* **Option A:** Highly stable, sub-millisecond, but incapable of dynamic MCP routing.
* **Option B:** Catastrophic runtime failure and 1–3s latency penalty on every query.
* **Option C:** Zero regressions, sub-millisecond fast path for basic tools, and dynamic LLM planning for multi-step and MCP tools.

## Decision

Adopt **Option C (Incremental Planner Evolution)**:

1. Retain `backend/agent/planner/planner.py` as the active production planner for Sprint `T-MCP-01`.
2. Establish a canonical plan schema in `backend/agent/planner/schema.py` supporting both `steps` and legacy compatibility aliases.
3. Introduce an abstract `BasePlanner` interface defining `async def plan(goal: str, context: Optional[ExecutionContext] = None) -> ExecutionPlan`.
4. Wrap both the deterministic regex engine and the intelligent planner behind a unified `HybridPlanner` facade in Sprint `T-MCP-02`.
5. Derive planner prompt metadata dynamically from the active `ToolRegistry` rather than static dictionary files.

## Rationale

This architecture allows Tarka to execute dynamic MCP capabilities without sacrificing the deterministic speed and reliability of its native tools.

## Architecture Impact

* **Affected:**
* `backend/agent/planner/`
* `backend/agent/runtime/runtime.py` (async task building)
* `backend/planner/tool_metadata.py` (deprecated in favor of live registry)


* **Unaffected:**
* `ExecutionScheduler`
* `PlanExecutor`
* `SharedContext`
* `PluginManager`
* API routes



## Compatibility

* Full backward compatibility with `ExecutionPlanStep` and `ExecutionPlan`.
* Native tools (`calculator`, `datetime`, `filesystem`) continue executing without behavioral changes.

## Migration Strategy

* **T-MCP-01:** Document decision, freeze runtime code, define canonical schema interface.
* **T-MCP-02:** Implement schema compatibility adapter, add `.chat()` method to `BaseLLMProvider`, and connect `PromptBuilder` to live `ToolRegistry`.
* **T-MCP-03:** Enable `HybridPlanner` behind a configuration toggle (`settings.enable_intelligent_planner = False` by default).

## Testing Strategy

* Unit tests validating schema conversion between `PlanStep` and `ExecutionPlanStep`.
* Deterministic fallback test ensuring LLM planner failures gracefully revert to direct LLM response without crashing `AgentRuntime`.
* Latency benchmarks comparing Tier-1 fast path vs. Tier-2 intelligent path.

## Rollback Strategy

Revert the planner factory in `backend/agent/services/agent.py` to instantiate `Planner` directly.

## Dependencies

* `ADR-0002` (Capability Registry and Metadata Ownership)

## References

* `docs/architecture/discovery/02-intelligence-architecture.md`
* `docs/architecture/discovery/10-discrepancy-register.md` (`D-010`)

```