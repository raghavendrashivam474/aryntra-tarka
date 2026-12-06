# ADR-0011: Structured Audit Logging & Execution Observability

## Status
ACCEPTED

## Date
2025-02-15

## Context
To ensure transparency, debugging capability, and compliance in desktop AI operations, every action taken by the planner, runtime, scheduler, and tools must be auditable.

## Considered Options

### Option A: Standard Unstructured `print()` / Plaintext Logfiles
* Write unstructured string logs to `agent.log`.
* **Drawbacks:** Difficult to parse programmatically; missing correlation IDs; impossible to build reliable UI timelines or security audits.

### Option B: Structured JSONL Audit Logging with OpenTelemetry-Compatible Spans (Accepted)
* Emit structured JSON lines (JSONL) records for every agent transaction.
* Standardized fields: `trace_id`, `request_id`, `step_id`, `event_type`, `tool_name`, `parameters_sanitized`, `status`, `duration_ms`, `error_message`, `timestamp`.
* Automatically mask sensitive patterns (tokens, passwords, API keys) in logged parameters.

## Decision
We adopt **Option B: Structured JSONL Audit Logging with OpenTelemetry-Compatible Spans**.

### Record Schema
```json
{
  "timestamp": "2025-02-15T12:00:00.123Z",
  "trace_id": "trc_9a8b7c6d",
  "step_id": "step_1",
  "tool_name": "filesystem.read_file",
  "risk_level": "read_only",
  "parameters": {"path": "C:\\Users\\ragha\\Documents\\project\\README.md"},
  "status": "SUCCESS",
  "execution_time_ms": 14.2,
  "result_summary": "1042 bytes read"
}

```

## Consequences

### Positive

* **Forensic Traceability:** Complete forensic trace of all LLM and MCP tool executions.
* **UI & Tooling Integration:** Direct ingestion into UI session histories and debugging tools.

### Negative

* Minimal disk I/O overhead (mitigated by asynchronous log writing).

## Compliance & Verification

* Unit test suite must verify that sensitive keys (e.g., `password`, `api_key`, `secret`) are replaced with `[REDACTED]` in audit logs.

```