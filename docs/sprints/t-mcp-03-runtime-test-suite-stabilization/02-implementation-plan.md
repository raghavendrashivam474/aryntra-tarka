# T-MCP-03: Stage 0 — Implementation Plan

## Phase 1: TD-03 — Runtime & Scheduler Stabilization
1. **ExecutionContext Stabilization**:
   - Update `backend/agent/runtime/execution_context.py` with:
     - `@property def variables(self) -> Dict[str, Any]` (returns copy of `self._variables`)
     - `@property def metadata(self) -> Dict[str, Any]` (returns copy of `self._metadata`)
     - `def set_meta(self, key: str, value: Any) -> None`
     - `def set_variables(self, variables: Dict[str, Any]) -> None`
     - `def get_variable(self, key: str, default: Optional[Any] = None) -> Optional[Any]`
     - `def has_failures(self) -> bool`
     - `def last_step(self) -> Optional[StepResult]`
     - `def summary(self) -> Dict[str, Any]`
     - `def to_dict(self) -> Dict[str, Any]`
     - Update `add_step_result()` to populate `self.tool_results[result.tool_name] = result.structured` and update `self._variables["LAST_RESULT"] = result.raw_output`.
     - Update `clear()` so it clears variables, step results, tool results, metadata, results, but preserves `user_message`.
2. **PlanExecutor Error Stopping Correction**:
   - In `backend/agent/runtime/plan_executor.py`, on `ToolError`, replace `continue` with `break` so fatal tool errors halt subsequent plan steps as designed.
3. **Async Test Reconciliation**:
   - Reconcile `TestToolRegistryStructured` in `backend/agent/runtime/tests/test_orchestration.py` to properly await async `execute_structured` calls.
4. **ExecutionScheduler Async Alignment Verification**:
   - Ensure `ExecutionScheduler` handles coroutines cleanly, propagates errors, and aligns with the async-first execution spine.

## Phase 2: TD-04 — LLM Interface Contract Alignment
1. Standardize provider invocation contract in `BaseLLMProvider`.
2. Ensure `HybridPlanner` and `AgentRuntime` invoke `generate()` cleanly without event-loop conflicts.
3. Add contract regression tests for LLM provider invocation.

## Phase 3: TD-05 — Repository-Level Pytest Collection Isolation
1. Create `pytest.ini` at repository root with `ignore = tests/test_planner_sprint32.py`.
2. Verify `pytest --collect-only` completes with 0 errors across the entire repo.
3. Verify `tests/test_planner_sprint32.py` is still runnable standalone via `python -m tests.test_planner_sprint32`.

## Phase 4: Integration & Full Suite Regression
1. Run scoped baseline (236 tests).
2. Run runtime tests (`backend/agent/runtime/tests/`).
3. Run planner tests (`backend/agent/planner/`).
4. Run full repository pytest execution.
