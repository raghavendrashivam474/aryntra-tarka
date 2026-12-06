# Phase 3A: Runtime Architecture Discovery

## 1. Executive Summary & Evidence Classification
The Aryntra Tarka runtime layer is a layered, asynchronous execution engine orchestrating goal scheduling, tool invocation, cross-plugin context sharing, HTTP connection pooling, retry mechanics, and TTL-based in-memory caching.

Evidence Status:
- `ExecutionScheduler`: VERIFIED (`backend/runtime/execution/scheduler.py`)
- `Task` & `TaskResult`: VERIFIED (`backend/runtime/execution/task.py`, `result.py`)
- `ExecutionContext` & `SharedContext`: VERIFIED (`backend/agent/runtime/execution_context.py`, `backend/runtime/context/shared_context.py`)
- `RuntimeHttpClient`: VERIFIED (`backend/runtime/performance/http_client.py`)
- `RuntimeCache` & `MemoryCache`: VERIFIED (`backend/runtime/cache/cache.py`, `memory_cache.py`, `ttl.py`)
- `IntegrationClient` & Retry Engine: VERIFIED (`backend/runtime/integrations/client.py`, `retry.py`, `timeout.py`)

---

## 2. Execution Scheduling & Task Lifecycle

### 2.1 Scheduler Implementation (`backend/runtime/execution/scheduler.py`)
- The `ExecutionScheduler` class manages task dependencies and concurrency.
- Tasks are represented as `Task(id, name, callable, dependencies, timeout)`.
- Evaluation flow:
  1. Validates DAG (Directed Acyclic Graph) for circular dependencies.
  2. Resolves task ready queue: tasks whose dependencies are marked `COMPLETED`.
  3. Executes ready tasks concurrently via `asyncio.gather()` up to concurrency limit (default: 4).
  4. Wraps execution in timeout enforcement and captures outcome into `TaskResult(task_id, status, value, error, execution_time_ms)`.
  5. Cascades `BLOCKED` status to downstream tasks if a parent dependency enters `FAILED`.

### 2.2 Task State Machine

```
[PENDING]
|
v
[READY]
|
v
[RUNNING] ---> [COMPLETED]
|
+-------> [FAILED] ----> Downstream tasks: [BLOCKED]
|
+-------> [CANCELLED]
```

---

## 3. Context & State Management Architecture

### 3.1 Dual-Context Layering
The runtime operates two complementary context models:
1. **`ExecutionContext` (`backend/agent/runtime/execution_context.py`)**:
   - Per-request container tracking `step_results`, `tool_results`, named `_variables`, and execution `_metadata`.
   - Embeds a fresh `SharedContext` instance (`self.shared`).
   - Hooks step results: on `add_step_result()`, automatically synchronizes successful tool outputs to `self.shared.add_tool_result()`.
2. **`SharedContext` (`backend/runtime/context/shared_context.py`)**:
   - Per-request namespaced key-value store.
   - Enforces strict namespace prefixes via `NS.is_valid()`.
   - Provides typed entity storage (`ResolvedLocation`, `ToolResult`).
   - Lifecycle: Instantiated at request onset, passed across plugins/schedulers, destroyed after response composition. Never persisted to disk.

### 3.2 Namespace Isolation (`backend/runtime/context/namespaces.py`)
Reserved prefixes:
- `location`: Geographic resolution coordinates and metadata (`location.city`, `location.latitude`, `location.confidence`).
- `weather`: Meteorological data points.
- `tool`: Structured outputs from executed tools (`tool.<name>`).
- `execution`: Pipeline telemetry and timestamps.
- `plugin`: Plugin-private scratchpad data.
- `user`: Per-request preferences or parameters.
- `request`: Core request metadata (`request.id`, `request.query`, `request.created_at`).

---

## 4. Performance & Connection Infrastructure

### 4.1 Shared HTTP Client (`backend/runtime/performance/http_client.py`)
- Singleton `RuntimeHttpClient` initialized and terminated via FastAPI lifespan (`backend/main.py`).
- Configuration:
  - Connection Pool: `max_connections = 100`, `max_keepalive_connections = 20`.
  - Protocol: HTTP/2 enabled.
  - Default Timeout: `10.0` seconds.
  - Retries: `3` attempts with `0.5s` linear/exponential backoff.
  - Metrics Hook: Optional callback for request latency and status code tracking.
- Eliminates per-request TCP/TLS handshake overhead across all plugins and LLM providers.

### 4.2 Integration Client Layer (`backend/runtime/integrations/client.py`)
- `IntegrationClient` serves as an async facade over `RuntimeHttpClient`.
- Translates transport exceptions into typed `IntegrationError` hierarchy:
  - `IntegrationTimeoutError`
  - `NetworkError`
  - `ProviderUnavailable` (non-2xx HTTP status codes)
  - `InvalidResponse` (malformed JSON payloads)
- Wraps requests in `execute_with_retry()` with `RetryPolicy` and `TimeoutPolicy`.

---

## 5. Caching Subsystem

### 5.1 Architecture & Eviction (`backend/runtime/cache/`)
- Unified `RuntimeCache` singleton wrapping `MemoryCache` (implementing abstract `CacheBackend`).
- Key space: `<namespace>:<key>` $\to$ `(value, monotonic_expiry_timestamp)`.
- Eviction Strategy: Lazy eviction on access when `time.monotonic() > expiry`, plus explicit `delete()` and `clear_namespace()`.
- Thread Safety: Single-threaded `asyncio` event loop guarantees atomic dictionary mutations.

### 5.2 TTL Policies (`backend/runtime/cache/ttl.py`)
| Namespace / Category | TTL Duration | Freshness Rationale |
| :--- | :--- | :--- |
| `GEOCODING_TTL` | 7 Days (604,800s) | Geographic coordinates for cities are static. |
| `WEATHER_TTL` | 10 Minutes (600s) | Meteorological conditions change moderately over time. |
| `SHORT_TTL` | 5 Minutes (300s) | Dynamic search results and headlines. |
| `MEDIUM_TTL` | 1 Hour (3,600s) | Provider metadata and API capability configurations. |
| `LONG_TTL` | 24 Hours (86,400s) | Static reference tables and geographic mappings. |
