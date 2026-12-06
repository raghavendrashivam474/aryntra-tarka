# Architecture Decision Records (ADR) Master Index

This directory contains the formal Architecture Decision Records (ADRs) governing Aryntra Tarka's evolution into a Model Context Protocol (MCP) host platform, approved in Sprint T-MCP-01.

---

## Architecture Decision Records (ADR-0001 through ADR-0012)

| ADR ID | Decision Title | Status | Date | Scope |
| :--- | :--- | :--- | :--- | :--- |
| [ADR-0001](ADR-0001-planner-architecture.md) | Planner Architecture & Reconciliation Strategy | **ACCEPTED** | 2025-02-15 | HybridPlanner with Tier-1 Regex (<1ms) & Tier-2 LLM Fallback |
| [ADR-0002](ADR-0002-capability-registry.md) | Capability Registry Unification & Schema Design | **ACCEPTED** | 2025-02-15 | Unified ToolRegistry with JSON Schema Draft 7 Descriptors |
| [ADR-0003](ADR-0003-mcp-integration-approach.md) | Model Context Protocol (MCP) Host Integration | **ACCEPTED** | 2025-02-15 | In-Process Native Host Adapter Subsystem (`backend/mcp/`) |
| [ADR-0004](ADR-0004-plugin-system-mcp-alignment.md) | Plugin System Alignment with MCP Standards | **ACCEPTED** | 2025-02-15 | Unified Plugin Coordinator with MCP as First-Class Provider |
| [ADR-0005](ADR-0005-python-rust-boundary.md) | Python/Rust Boundary & DevBridge Role | **ACCEPTED** | 2025-02-15 | Headless Python Backend with Asynchronous IPC to DevBridge |
| [ADR-0006](ADR-0006-legacy-code-deprecation.md) | Legacy & Duplicate Code Deprecation Strategy | **ACCEPTED** | 2025-02-15 | Two-Phase Deprecation & Aliasing for `backend/tools/` and `backend/planner/` |
| [ADR-0007](ADR-0007-scheduler-concurrency-pipeline.md) | ExecutionScheduler Concurrency & Async Pipeline | **ACCEPTED** | 2025-02-15 | Async-First DAG Execution with Thread Delegation for Sync Tools |
| [ADR-0008](ADR-0008-cancellation-timeout-streaming.md) | Pipeline Cancellation, Timeout & Streaming | **ACCEPTED** | 2025-02-15 | Cooperative `CancellationToken`, Per-Step Timeouts & Event Streaming |
| [ADR-0009](ADR-0009-tool-permission-system.md) | Capability-Based Tool Permission System & HITL | **ACCEPTED** | 2025-02-15 | RiskLevel Classification with Human-in-the-Loop Confirmation Gating |
| [ADR-0010](ADR-0010-transport-process-isolation.md) | MCP Subprocess Transport Sandboxing & Isolation | **ACCEPTED** | 2025-02-15 | Asyncio Process Supervisor, OS Job Objects & ENV Sanitization |
| [ADR-0011](ADR-0011-audit-logging-observability.md) | Structured Audit Logging & Observability | **ACCEPTED** | 2025-02-15 | JSONL Audit Log Stream with Automated Secret Masking |
| [ADR-0012](ADR-0012-configuration-secret-management.md) | Configuration, Environment & Secret Management | **ACCEPTED** | 2025-02-15 | Standard `mcp_servers.json` with Dynamic `${ENV_VAR}` Expansion |

---

## Evaluation Reports (00 through 10)

1. [00-evaluation-framework.md](../evaluation/00-evaluation-framework.md): T-MCP-01 Architecture Evaluation Framework
2. [01-planner-evaluation.md](../evaluation/01-planner-evaluation.md): Agent Planner Architecture Evaluation
3. [02-registry-evaluation.md](../evaluation/02-registry-evaluation.md): Capability & Tool Registry Evaluation
4. [03-runtime-plugin-evaluation.md](../evaluation/03-runtime-plugin-evaluation.md): Runtime, Scheduler & Plugin Evaluation
5. [04-python-rust-boundary-evaluation.md](../evaluation/04-python-rust-boundary-evaluation.md): Python/Rust Boundary & DevBridge Evaluation
6. [05-technical-debt-evaluation.md](../evaluation/05-technical-debt-evaluation.md): Technical Debt & Dead Code Inventory
7. [06-security-trust-evaluation.md](../evaluation/06-security-trust-evaluation.md): Security, Trust Boundaries & Resource Isolation
8. [07-testing-strategy-evaluation.md](../evaluation/07-testing-strategy-evaluation.md): Testing Strategy, Isolation & Test Infrastructure
9. [08-desktop-integration-evaluation.md](../evaluation/08-desktop-integration-evaluation.md): Desktop Integration & Tauri Event Bridge
10. [09-mcp-ecosystem-compatibility.md](../evaluation/09-mcp-ecosystem-compatibility.md): MCP Ecosystem Interoperability & Server Compliance
11. [10-observability-metrics-evaluation.md](../evaluation/10-observability-metrics-evaluation.md): Observability, Metrics & Telemetry