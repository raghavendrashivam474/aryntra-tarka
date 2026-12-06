# Architecture Evaluation Report: Runtime, Scheduler, Plugin & MCP Integration (03)

## 1. Executive Summary

* **Component Evaluated:** `AgentRuntime` (`backend/agent/runtime.py`), `ExecutionScheduler` (`backend/agent/scheduler.py`), Plugin Infrastructure (`backend/plugins/`), and MCP Protocol Integration Strategy.
* **Evaluation Date:** 2025-02-15
* **Status:** COMPLETE
* **Evidence Base:** `[VERIFIED]` Runtime and scheduler code in `backend/agent/`, plugin system in `backend/plugins/`, test suites in `backend/tests/`.
* **Primary Finding:** The existing `AgentRuntime` and `ExecutionScheduler` provide a functional sequential execution pipeline, but possess concurrency bottlenecks (`asyncio.run` per-step blocking), lack standardized cancellation/timeout tokens, and require a protocol adapter bridge to host Model Context Protocol (MCP) clients seamlessly alongside native tools and plugins.

---

## 2. Current Architecture Inspection & Verification

### 2.1 `AgentRuntime` (`backend/agent/runtime.py`)
* **Structure** `[VERIFIED]`:
  ```python
  class AgentRuntime:
      def __init__(self, scheduler: Optional[ExecutionScheduler] = None, planner: Optional[Planner] = None, tool_registry: Optional[ToolRegistry] = None): ...
      def execute(self, request: ExecutionRequest) -> ExecutionResponse: ...

```

* **Lifecycle Flow** `[VERIFIED]`:
1. Validates `request.query`.
2. Invokes `planner.create_plan(query, context)` returning `ExecutionPlan`.
3. Invokes `scheduler.execute_plan(plan, context)`.
4. Returns `ExecutionResponse(status, result, error, execution_time)`.


* **Strengths:** Clean separation of planning from scheduling; deterministic error handling.
* **Weaknesses:** Synchronous wrapper around potentially asynchronous workflows; no request-level timeout or cancellation mechanism.

### 2.2 `ExecutionScheduler` (`backend/agent/scheduler.py`)

* **Structure** `[VERIFIED]`:
```python
class ExecutionScheduler:
    def __init__(self, tool_registry: ToolRegistry, max_concurrent_tasks: int = 1): ...
    def execute_plan(self, plan: ExecutionPlan, context: Optional[ExecutionContext] = None) -> Any: ...

```


* **Concurrency Defect** `[VERIFIED - D-008]`:
* `max_concurrent_tasks` defaults to `1` and is unused in step execution.
* Asynchronous tools are executed using `asyncio.run(tool.execute(**step.parameters))`.
* Invoking `asyncio.run()` per-step inside an active event loop causes runtime failures (`RuntimeError: This event loop is already running`), forcing nested loop hacks or blocking execution.


* **Data Flow & Parameter Resolution** `[VERIFIED]`:
* Parameter replacement replaces `$PREVIOUS_OUTPUT` / `{PREVIOUS_OUTPUT}` with `results[-1]` from prior step.
* Step results are accumulated in a linear list `results: list[Any]`.
* Multi-step DAG dependencies (e.g., step 3 needing output from step 1 while step 2 runs in parallel) cannot be expressed.



### 2.3 Plugin System (`backend/plugins/`)

* **Structure** `[VERIFIED]`:
* **`BasePlugin`** (`backend/plugins/base.py`): Abstract class with `initialize()`, `shutdown()`, `get_tools() -> list[BaseTool]`, `get_status()`.
* **`PluginManager`** (`backend/plugins/manager.py`): Manages plugin lifecycle, discovery, and tool registration into `ToolRegistry`.
* **`PluginAdapter`** (`backend/plugins/adapter.py`): Bridges external or legacy tool formats into `BaseTool`.


* **Alignment with MCP** `[VERIFIED]`:
* `BasePlugin` maps directly to an MCP Server connection lifecycle (`initialize` -> `InitializeRequest`, `shutdown` -> disconnect).
* Plugin tools map directly to MCP Tools (`tools/list`, `tools/call`).



---

## 3. Gap Analysis for MCP Host Evolution

| Capability | Current State | Required MCP Host State | Gap Severity |
| --- | --- | --- | --- |
| **MCP Tool Discovery** | Static `BaseTool` registry | Dynamic `MCPClient` discovery over `stdio` and `SSE` transports | High |
| **MCP Protocol Client** | None | Client implementing JSON-RPC 2.0 (`initialize`, `tools/list`, `tools/call`, `resources/*`, `prompts/*`) | Critical |
| **Transport Layer** | In-process Python calls | Subprocess `stdio` and HTTP/SSE transports with heartbeat and auto-restart | High |
| **Tool Execution Model** | Sync / `asyncio.run` per-step | Native `async def execute_step` with DAG concurrency | High |
| **Cancellation & Timeout** | None (runs until completion) | Cooperative `CancellationToken` + `asyncio.wait_for` timeouts | Medium |
| **Parameter Validation** | Manual / Python kwargs | Strict JSON Schema (Draft 7 / 2020-12) validation | High |
| **Streaming Output** | Blocked until step end | Chunked streaming for long-running MCP tool tasks | Medium |

---

## 4. Architectural Decisions Reference

* **`ADR-0003`:** MCP Integration Approach (In-Process Host Adapter Layer vs. External Proxy vs. Full Rewrite)
* **`ADR-0004`:** Plugin System Alignment with MCP Interface
* **`ADR-0007`:** `ExecutionScheduler` Concurrency & Async Pipeline
* **`ADR-0008`:** Pipeline Cancellation, Timeouts & Partial Result Streaming

```