# ADR-0008: Pipeline Cancellation, Timeout Enforcement, and Partial Result Streaming

## Status
ACCEPTED

## Date
2025-02-15

## Context
Aryntra Tarka users executing multi-step plans or long-running MCP tools (e.g., heavy filesystem scans, codebase indexing, external API calls) currently have no mechanism to:
1. Abort or cancel an ongoing execution plan midway.
2. Enforce hard execution timeouts per tool step or overall request.
3. Stream intermediate progress, tool execution logs, or token chunks back to the client interface before the full plan finishes.

## Considered Options

### Option A: Unmanaged Execution with External Process Killing
* Rely on killing the entire Python process or closing the socket on timeout.
* **Drawbacks:** Destroys client sessions, corrupts state, and does not provide clean resource cleanup.

### Option B: Cooperative Async Token with Generator Streaming (Accepted)
* Introduce `CancellationToken` checked between step executions and passed down to tools supporting cancellation.
* Enforce per-step and per-plan timeouts using `asyncio.wait_for()`.
* Expose an async generator `execute_plan_stream()` yielding structured `ExecutionEvent` messages (`STEP_STARTED`, `STEP_PROGRESS`, `STEP_COMPLETED`, `STEP_FAILED`, `PLAN_COMPLETED`).

## Decision
We adopt **Option B: Cooperative Async Token with Generator Streaming**.

### Architectural Specification

1. **Cancellation Token Protocol:**
   ```python
   class CancellationToken:
       def __init__(self):
           self._cancelled = asyncio.Event()

       def cancel(self):
           self._cancelled.set()

       @property
       def is_cancelled(self) -> bool:
           return self._cancelled.is_set()

       def check_cancelled(self):
           if self.is_cancelled:
               raise PlanCancelledException("Execution plan was cancelled by user")

```

2. **Event Streaming Envelope:**
```python
@dataclass
class ExecutionEvent:
    event_type: Literal[
        "PLAN_STARTED",
        "STEP_STARTED",
        "STEP_PROGRESS",
        "STEP_COMPLETED",
        "STEP_FAILED",
        "PLAN_COMPLETED",
        "PLAN_CANCELLED",
    ]
    step_id: Optional[str] = None
    tool_name: Optional[str] = None
    data: Any = None
    timestamp: float = field(default_factory=time.time)

```


3. **Timeout Strategy:**
* `default_step_timeout_sec: float = 30.0`
* `default_plan_timeout_sec: float = 180.0`
* Configurable per tool descriptor (`BaseTool.timeout_seconds`) and overrideable in `ExecutionContext`.



## Consequences

### Positive

* **Real-time UI updates:** Desktop client receives step-by-step progress events immediately.
* **Clean resource isolation:** Cancelled or timed-out MCP tool operations send `notifications/cancelled` to the MCP server and clean up subprocess handles.

### Negative

* Requires async generator consumption on client IPC / WebSocket / SSE endpoints.

## Compliance & Verification

* Unit tests must validate cancellation at Step $N$ of an $M$-step plan, confirming that steps $N+1 \dots M$ are skipped and status is `CANCELLED`.
* Unit tests must verify that exceeding `step_timeout_seconds` triggers `TimeoutError` and proper step failure handling without hanging the scheduler.

```