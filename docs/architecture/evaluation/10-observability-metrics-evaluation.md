# Architecture Evaluation Report: Observability, Metrics & Telemetry (10)

## 1. Executive Summary

* **Component Evaluated:** Observability, performance metrics, OpenTelemetry span alignment, and telemetry architecture across agent runtime and MCP operations.
* **Evaluation Date:** 2025-02-15
* **Status:** COMPLETE
* **Evidence Base:** `[VERIFIED]` OpenTelemetry Semantic Conventions for Generative AI & Tool Calling.
* **Primary Finding:** Observability in Aryntra Tarka must provide real-time latency breakdowns (Tier-1 regex vs. Tier-2 LLM, MCP tool execution duration, IPC transit time) and structured diagnostic traces without introducing external monitoring service dependencies or performance degradation.

---

## 2. Core Telemetry Metrics

| Metric Name | Type | Description | Target SLA |
| :--- | :--- | :--- | :--- |
| **`agent.planner.tier1_duration_ms`** | Histogram | Latency of Tier-1 deterministic regex matching | `< 1.0 ms` |
| **`agent.planner.tier2_duration_ms`** | Histogram | Latency of Tier-2 LLM plan generation | `< 2500 ms` (local Ollama) |
| **`agent.tool.execution_duration_ms`** | Histogram | Latency of tool step execution (Native vs. MCP) | Variable by tool |
| **`agent.mcp.transport_latency_ms`** | Histogram | IPC / JSON-RPC transit overhead over `stdio`/`SSE` | `< 3.0 ms` per call |
| **`agent.plan.total_duration_ms`** | Histogram | End-to-end plan execution latency | Task dependent |
| **`agent.plan.step_count`** | Gauge | Number of steps in generated plan | `1 – 10` steps |
| **`agent.plan.success_rate`** | Counter | Ratio of successfully completed plans vs. failed/cancelled | `> 99.0%` |

---

## 3. OpenTelemetry Trace Correlation

Every `ExecutionRequest` generates a unique `trace_id`. Each step in the `ExecutionPlan` inherits this `trace_id` as a child span (`span_id = step.step_id`), ensuring end-to-end visibility from user query submission to final response delivery.