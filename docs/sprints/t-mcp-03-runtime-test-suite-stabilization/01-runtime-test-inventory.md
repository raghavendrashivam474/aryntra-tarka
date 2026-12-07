# T-MCP-03: Stage 0 — Runtime Test Inventory & Reconciliation Plan

**Target Directory**: `backend/agent/runtime/tests/`  
**Total Tests Collected**: 113  
**Passing**: 78  
**Failing**: 35  

---

## 1. Inventory of the 35 Failing Tests

### Group A: ExecutionContext Interface Deficiencies (21 tests in `test_execution_context.py`)
1. `TestSetAndGet::test_overwrite_does_not_duplicate` — missing `ctx.variables` property
2. `TestSetAndGet::test_get_missing_returns_custom_default` — `get_variable(k, default)` takes 2 positional args
3. `TestSetAndGet::test_get_missing_returns_string_default` — `get_variable(k, default)` takes 2 positional args
4. `TestSetVariablesBulk::test_bulk_stores_all_keys` — missing `ctx.set_variables()`
5. `TestSetVariablesBulk::test_bulk_overwrites_existing` — missing `ctx.set_variables()`
6. `TestSetVariablesBulk::test_bulk_empty_dict_is_safe` — missing `ctx.set_variables()`
7. `TestAddStepResult::test_last_result_variable_set` — `LAST_RESULT` not updated in variables
8. `TestAddStepResult::test_structured_stored_in_tool_results` — tool results not populated on `add_step_result`
9. `TestAddStepResult::test_last_result_updated_each_step` — `LAST_RESULT` not updated in variables
10. `TestClear::test_clear_removes_variables` — missing `ctx.variables` property
11. `TestClear::test_clear_removes_metadata` — missing `ctx.set_meta()` and `ctx.metadata` property
12. `TestClear::test_clear_on_empty_context_is_safe` — missing `ctx.variables` property
13. `TestClear::test_clear_does_not_reset_user_message` — `clear()` resets `user_message` when it shouldn't
14. `TestToDict::test_returns_user_message` — missing `ctx.to_dict()`
15. `TestToDict::test_returns_variables_snapshot` — missing `ctx.to_dict()`
16. `TestToDict::test_returns_tool_result_names` — missing `ctx.to_dict()`
17. `TestToDict::test_steps_completed_count` — missing `ctx.to_dict()`
18. `TestToDict::test_steps_failed_count` — missing `ctx.to_dict()`
19. `TestToDict::test_variables_is_a_copy` — missing `ctx.to_dict()`
20. `TestToDict::test_empty_context_to_dict` — missing `ctx.to_dict()`
21. `TestContextIndependence::test_summary_reflects_state` — missing `ctx.summary()`

### Group B: ExecutionContext Deficiencies in Orchestration (8 tests in `test_orchestration.py`)
22. `TestExecutionContext::test_initial_state` — missing `ctx.variables` property
23. `TestExecutionContext::test_get_missing_variable_returns_default` — `get_variable(k, default)`
24. `TestExecutionContext::test_set_variables_bulk` — missing `ctx.set_variables()`
25. `TestExecutionContext::test_add_step_result_success` — `LAST_RESULT` variable update
26. `TestExecutionContext::test_add_step_result_sets_tool_results` — tool results populated in `add_step_result`
27. `TestExecutionContext::test_has_failures` — missing `ctx.has_failures()`
28. `TestExecutionContext::test_last_step` — missing `ctx.last_step()`
29. `TestExecutionContext::test_summary` — missing `ctx.summary()`

### Group C: PlanExecutor & Integration Flow (3 tests in `test_orchestration.py`)
30. `TestPlanExecutor::test_datetime_then_calculator_with_variable_substitution` — missing `ctx.has_failures()`
31. `TestPlanExecutor::test_calculator_error_stops_execution` — `PlanExecutor` continued after `ToolError` instead of stopping (`break`)
32. `TestOrchestrationIntegration::test_scenario_1_time_until_midnight` — missing `ctx.has_failures()`

### Group D: ToolRegistry Async Reconciliations (3 tests in `test_orchestration.py`)
33. `TestToolRegistryStructured::test_datetime_returns_structured_dict` — un-awaited coroutine `execute_structured` in sync test
34. `TestToolRegistryStructured::test_calculator_fallback_wraps_string` — un-awaited coroutine `execute_structured` in sync test
35. `TestToolRegistryStructured::test_execute_structured_missing_tool_raises` — un-awaited coroutine `execute_structured` in sync test

---

## 2. Reconciliation Strategy
- Restore missing methods and properties on `backend/agent/runtime/execution_context.py` to satisfy full API surface.
- Fix `PlanExecutor` loop in `backend/agent/runtime/plan_executor.py` to `break` upon `ToolError` (matching documented stop behavior).
- Update the 3 tests in `TestToolRegistryStructured` to be async `pytest.mark.asyncio` or use `asyncio.run()` since `ToolRegistry` is canonically async.
