# Aryntra Tarka: Architecture Knowledge Base

This directory is the authoritative architecture knowledge base for Aryntra Tarka's evolution from a local desktop agent into an extensible Model Context Protocol (MCP) host platform.

---

## Directory Organization & Layout

```
docs/architecture/
├── discovery/ # Sprint T-MCP-00: Verified Baseline Discovery
│ ├── 00-repository-baseline.md # Repository topography & ground truth
│ ├── ... # Component-by-component discovery reports (01-14)
│ └── FINAL-ARCHITECTURE-REPORT.md # T-MCP-00 Consolidated Baseline Discovery Report
│
├── evaluation/ # Sprint T-MCP-01: Architecture Evaluation Reports
│ ├── 00-evaluation-scope.md # Scope, methodology & evidence grading rules
│ ├── 01-planner-evaluation.md # Dual-planner split-brain evaluation & reconciliation
│ ├── 02-registry-evaluation.md # Registry split-brain evaluation & JSON Schema design
│ ├── 03-runtime-plugin-evaluation.md # Runtime, scheduler & plugin system evaluation
│ ├── 04-python-rust-boundary-evaluation.md # Python/Rust boundary & DevBridge role
│ ├── 05-technical-debt-evaluation.md # Technical debt inventory & risk matrix
│ ├── 06-security-trust-evaluation.md # Security, permission gating & isolation
│ ├── 07-testing-strategy-evaluation.md # Testing infrastructure & isolation
│ ├── 08-desktop-integration-evaluation.md # Desktop integration & Tauri event bridge
│ ├── 09-mcp-ecosystem-compatibility.md # MCP reference server interoperability
│ └── 10-observability-metrics-evaluation.md # Observability, OpenTelemetry & telemetry
│
├── decisions/ # Formal Architecture Decision Records (ADR-0001 to ADR-0012)
│ ├── INDEX.md # Master ADR index & decision matrix
│ ├── ADR-0001-planner-architecture.md
│ ├── ADR-0002-capability-registry.md
│ ├── ADR-0003-mcp-integration-approach.md
│ ├── ADR-0004-plugin-system-mcp-alignment.md
│ ├── ADR-0005-python-rust-boundary.md
│ ├── ADR-0006-legacy-code-deprecation.md
│ ├── ADR-0007-scheduler-concurrency-pipeline.md
│ ├── ADR-0008-cancellation-timeout-streaming.md
│ ├── ADR-0009-tool-permission-system.md
│ ├── ADR-0010-transport-process-isolation.md
│ ├── ADR-0011-audit-logging-observability.md
│ └── ADR-0012-configuration-secret-management.md
│
├── diagrams/ # System Architecture & Flow Diagrams
│ ├── system-overview.md # Top-level system architecture
│ ├── planner-evolution.md # HybridPlanner Tier-1 vs Tier-2 sequence
│ ├── capability-registry.md # Unified ToolRegistry & ToolDescriptor schema
│ ├── mcp-runtime-pipeline.md # MCP execution pipeline & scheduler DAG
│ ├── python-rust-boundary.md # DevBridge IPC & Python runtime boundary
│ └── security-trust-boundaries.md # Permission gating & subprocess sandboxing
│
├── TARGET-MCP-ARCHITECTURE.md # Master Target MCP Host Architecture Specification
├── FINAL-ARCHITECTURE-DECISIONS.md # Executive Decisions Sign-Off (Sprint T-MCP-01)
├── remediation-roadmap.md # Prioritized Technical Debt Remediation Roadmap (P0-P3)
├── implementation-sequencing.md # Phased Sprint Implementation Roadmap (T-MCP-02 to T-MCP-06)
└── T-MCP-02-implementation-brief.md # Next-Sprint Implementation Brief (Planner & Registry)
```

---

## Core System Decisions Summary

| Domain | Key Decision | Document Reference |
| :--- | :--- | :--- |
| **Planner** | `HybridPlanner` with Tier-1 Regex (<1ms fast path) and Tier-2 LLM DAG planning | [ADR-0001](decisions/ADR-0001-planner-architecture.md) |
| **Capability Registry** | Unified `ToolRegistry` with JSON Schema Draft 7 descriptors | [ADR-0002](decisions/ADR-0002-capability-registry.md) |
| **MCP Host Subsystem** | In-process native `backend/mcp/` adapter layer with stdio and SSE | [ADR-0003](decisions/ADR-0003-mcp-integration-approach.md) |
| **Plugin Coordination** | Unified `PluginManager` handling native plugins and MCP servers | [ADR-0004](decisions/ADR-0004-plugin-system-mcp-alignment.md) |
| **Python/Rust Boundary** | Headless Python backend; Rust DevBridge as OS accelerator & UI bridge | [ADR-0005](decisions/ADR-0005-python-rust-boundary.md) |
| **Technical Debt** | Two-phase deprecation and aliasing for `backend/tools/` and `backend/planner/` | [ADR-0006](decisions/ADR-0006-legacy-code-deprecation.md) |
| **Concurrency** | Async-first `ExecutionScheduler` with DAG parallel execution | [ADR-0007](decisions/ADR-0007-scheduler-concurrency-pipeline.md) |
| **Streaming & Control** | Cooperative `CancellationToken`, step timeouts, and async event streaming | [ADR-0008](decisions/ADR-0008-cancellation-timeout-streaming.md) |
| **Security & HITL** | `RiskLevel` permission gating with Human-in-the-Loop confirmation | [ADR-0009](decisions/ADR-0009-tool-permission-system.md) |
| **Sandboxing** | Stdio subprocess supervision via OS Job Objects & environment sanitization | [ADR-0010](decisions/ADR-0010-transport-process-isolation.md) |
| **Observability** | Structured JSONL audit logging with automated credential redaction | [ADR-0011](decisions/ADR-0011-audit-logging-observability.md) |
| **Configuration** | Standard `mcp_servers.json` with dynamic `${ENV_VAR}` expansion | [ADR-0012](decisions/ADR-0012-configuration-secret-management.md) |