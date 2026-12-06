# Phase 5A: Integration Framework Architecture Discovery

## 1. Executive Summary & Evidence Classification
Aryntra Tarka features a dedicated integration framework (`backend/runtime/integrations/`) designed to isolate external third-party communication from application and agent business logic. It provides connection reuse, unified exception hierarchies, deterministic exponential backoff retries, and structured response wrapping.

Evidence Status:
- `ExternalProvider`: VERIFIED (`backend/runtime/integrations/provider.py`)
- `IntegrationClient`: VERIFIED (`backend/runtime/integrations/client.py`)
- Retry & Timeout Engines: VERIFIED (`backend/runtime/integrations/retry.py`, `timeout.py`)
- Exception Taxonomy: VERIFIED (`backend/runtime/integrations/exceptions.py`)
- Response Envelope Models: VERIFIED (`backend/runtime/integrations/responses.py`)
- Structured Integration Logging: VERIFIED (`backend/runtime/integrations/logging.py`)

---

## 2. Integration Client Architecture (`backend/runtime/integrations/client.py`)

### 2.1 Connection Multiplexing & Delegated Pooling
- `IntegrationClient` serves as an asynchronous HTTP facade.
- Rather than constructing individual HTTP client instances, it routes calls through the singleton `RuntimeHttpClient.get_client()`.
- Features inherited from runtime pooling:
  - Global pool ceiling: 100 maximum connections, 20 keep-alive connections.
  - HTTP/2 multiplexing across outbound calls.
  - Context manager semantics (`async with IntegrationClient() as client:`) preserved without per-request teardown overhead.

### 2.2 Error Translation Pipeline

```text
`IntegrationClient._request()` intercepts raw transport exceptions and translates them into domain exceptions:
httpx.TimeoutException ---> IntegrationTimeoutError (records timeout_seconds)
httpx.NetworkError ---> NetworkError (DNS failure, connection refused)
httpx.HTTPError ---> NetworkError (generic transport error)
response.is_error ---> ProviderUnavailable (captures HTTP status_code)
JSONDecodeError ---> InvalidResponse (malformed response body)
```

---

## 3. Reliability & Policy Enforcement

### 3.1 Retry Policy Engine (`backend/runtime/integrations/retry.py`)
- **Model**: `RetryPolicy` (immutable frozen dataclass).
  - `max_attempts`: default `3` (attempt 1 + 2 retries).
  - `base_delay_seconds`: default `1.0s`.
  - `max_delay_seconds`: default `30.0s`.
  - `retryable_status_codes`: `frozenset({429, 500, 502, 503, 504})`.
- **Backoff Algorithm**:
  $$\text{delay} = \min\left(\text{base\_delay} \times 2^{\text{attempt} - 1},\, \text{max\_delay}\right)$$
- **Execution**: `execute_with_retry(operation, policy, provider, operation_name)`.
  - Transport errors (`NetworkError`, `IntegrationTimeoutError`) always trigger retry.
  - If attempts are exhausted without success, raises `RetryExhausted` wrapping the underlying failure.

### 3.2 Timeout Policy Engine (`backend/runtime/integrations/timeout.py`)
- **Model**: `TimeoutPolicy` (immutable frozen dataclass).
  - `connect_seconds`: default `5.0s`.
  - `read_seconds`: default `10.0s`.
  - `total_seconds`: default `15.0s`.
- Presets:
  - `default_timeout()`: 5s connect / 10s read / 15s total.
  - `relaxed_timeout()`: 10s connect / 30s read / 40s total (large datasets, mapping).
  - `strict_timeout()`: 2s connect / 4s read / 6s total (low-latency APIs).

---

## 4. Standard Response Envelope (`backend/runtime/integrations/responses.py`)

All integration calls standardize outputs into typed models:
1. **`ProviderMetadata`**:
   - `provider`: Provider identifier (e.g., `open-meteo`).
   - `endpoint`: Target endpoint URL.
   - `duration_ms`: Wall-clock round-trip latency.
   - `attempts`: Total attempts required.
   - `retrieved_at`: UTC ISO-8601 timestamp.
2. **`SuccessResponse[T]`**:
   - `ok`: `True`
   - `data`: Typed domain payload.
   - `metadata`: `ProviderMetadata`.
3. **`ErrorResponse`**:
   - `ok`: `False`
   - `error_code`: Machine-readable code (`network_error`, `timeout`, `provider_unavailable`, `invalid_response`, `retry_exhausted`).
   - `error_message`: Human-readable diagnostics.
   - `metadata`: `ProviderMetadata`.
   - `recoverable`: Boolean hint indicating if client-side retries are viable.
