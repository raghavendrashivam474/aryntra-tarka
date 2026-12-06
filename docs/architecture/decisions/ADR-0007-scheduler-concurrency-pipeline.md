# ADR-0007: ExecutionScheduler Concurrency & Asynchronous Pipeline Architecture

## Status
ACCEPTED

## Date
2025-02-15

## Context
Investigation finding `D-008` verified that `ExecutionScheduler` (`backend/agent/scheduler.py`) has critical concurrency defects:
1. `max_concurrent_tasks` defaults to `1` and has no effect on step execution.
2. The scheduler executes asynchronous tools via `asyncio.run(tool.execute(**step.parameters))` within a synchronous loop. When invoked inside an existing running event loop (e.g., FastAPI, Quart, or asyncio runner), this throws `RuntimeError: This event loop is already running`.
3. Plan execution is purely sequential with single-step `$PREVIOUS_OUTPUT` substitution, precluding parallel branch execution for independent subtasks (e.g., parallel retrieval from multiple MCP servers).

## Considered Options

### Option A: Retain Synchronous Scheduler with `nest_asyncio` Patch
* Apply `nest_asyncio.apply()` to monkey-patch asyncio event loops and keep calling `asyncio.run()` per step.
* **Drawbacks:** Fragile hack prone to memory leaks, race conditions, and event loop corruption; does not solve parallel execution.

### Option B: ThreadPoolExecutor Wrapper
* Run every tool step in a worker thread via `concurrent.futures.ThreadPoolExecutor`.
* **Drawbacks:** Inefficient for I/O-bound MCP JSON-RPC socket/stdio operations; complicates thread synchronization and cancellation.

### Option C: Fully Asynchronous Execution Pipeline with Directed Acyclic Graph (DAG) Execution (Accepted)
* Refactor `ExecutionScheduler` to be natively asynchronous (`async def execute_plan(...)`).
* Maintain backward-compatible synchronous facade `execute_plan_sync()` for synchronous callers by invoking `asyncio.run()` once at the outermost entry point if no loop is active.
* Introduce dependency tracking on `ExecutionPlanStep` (`step_id`, `dependencies: list[str]`).
* Execute independent steps concurrently via `asyncio.gather()` or `asyncio.TaskGroup` while respecting dependency data flows.

## Decision
We adopt **Option C: Fully Asynchronous Execution Pipeline with DAG Execution**.

### Implementation Specification

1. **Asynchronous Scheduler Contract:**
   ```python
   class ExecutionScheduler:
       def __init__(self, tool_registry: ToolRegistry, max_concurrent_tasks: int = 5):
           self.tool_registry = tool_registry
           self.max_concurrent_tasks = max_concurrent_tasks
           self._semaphore = asyncio.Semaphore(max_concurrent_tasks)

       async def execute_plan(
           self,
           plan: ExecutionPlan,
           context: Optional[ExecutionContext] = None,
           cancellation_token: Optional[CancellationToken] = None,
       ) -> Any:
           # DAG topological sort and execution
           ...

```

2. **Tool Execution Resolution:**
* For `async def execute(...)` tools: `await tool.execute(**resolved_params)`
* For `sync def execute(...)` tools: `await asyncio.to_thread(tool.execute, **resolved_params)`
* This eliminates `asyncio.run()` inside step loops and guarantees non-blocking execution for both sync and async tools.


3. **Parameter Dependency Resolution:**
* Support explicit step reference syntax: `$STEP_1_OUTPUT`, `$STEP[tool_name].result`, in addition to legacy `$PREVIOUS_OUTPUT`.



## Consequences

### Positive

* Fully non-blocking I/O across all MCP server subprocesses and network connections.
* Native concurrency support: Multiple independent MCP tools execute simultaneously up to `max_concurrent_tasks`.
* Eliminates `RuntimeError: This event loop is already running`.

### Negative

* Callers in `AgentRuntime` must support `async def execute()` as the primary execution path.

## Compliance & Verification

* Unit test suite must test concurrent multi-tool plans, verifying parallel timing (e.g., 2 x 100ms async steps complete in ~100ms total, not 200ms).
* Existing test suite (208 tests) must pass with zero regressions.

```