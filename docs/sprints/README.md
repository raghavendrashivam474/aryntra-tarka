# Aryntra Tarka — Sprints Master Index

This directory contains the planning, implementation, validation, and retrospective records for all engineering sprints in the Aryntra Tarka development lifecycle.

---

## Engineering Era Index

```
+----------------------------------------------------------------------------------------------------+
| ERA 2: STRUCTURED MCP PLATFORM ENGINEERING TRACK (T-MCP-00 Onwards) |
| Standard: 11-file standardized sprint packages, evidence grading, formal ADRs, target validation. |
+----------------------------------------------------------------------------------------------------+
| • T-MCP-01 | Architecture Evaluation & Decision Records | Current (Sprint T-MCP-01 Package) |
| • T-MCP-00 | Architecture Discovery & System Mapping | Completed (121-file Ground Truth) |
+----------------------------------------------------------------------------------------------------+
│
▼
+----------------------------------------------------------------------------------------------------+
| ERA 1: PRE-MCP FOUNDATION ERA (Genesis -> v1.7.0 / Sprints 0 -> 3.21) |
| Standard: Historical development logs, plugin prototyping, release verification packages. |
+----------------------------------------------------------------------------------------------------+
| • v1.5.1 | Production Plugin Validation (Open-Meteo) | Completed Package |
| • v1.5.0 | Plugin System Foundation | docs/RELEASE_v1.5.0.md |
| • Sprint 3.21 | Runtime Stabilization & AST Math | tests/test_sprint321_runtime_*.py |
| • Sprint 3.20 | Runtime Events & EventBus | backend/agent/runtime/event_bus.py |
| • Sprint 3.17 | Goal Decomposition & Multi-Goal Flow | backend/planner/goal_decomposer.py |
| • Sprint 3.16 | Step Execution & Orchestration | backend/agent/runtime/ |
| • Sprint 3.12 | Live Streaming & SSE Execution Events | SPRINT_3.12.md |
| • Sprint 3.9 | SQLite Persistence & Session History | backend/core/database.py |
| • Sprint 3.7 | Execution Context & Multi-Goal Flow | SPRINT_37_REPORT.md |
| • Sprint 3.5 | Conversation Memory Sliding Window | backend/agent/memory/conversation.py |
| • Sprint 2 | Built-in Tools & AST Evaluator | SPRINT_2_REPORT.md |
| • Sprint 1 | Architecture Foundation & Planner | SPRINT_1_PLAN.md |
| • Sprint 0 | Project Genesis & Baseline | SPRINT_0_SUMMARY.md |
+----------------------------------------------------------------------------------------------------+
```

---

## Era 2 — Structured MCP Platform Engineering Sprints

| Sprint Identifier | Focus / Codename | Status | Key Deliverables & Documentation Link |
| :--- | :--- | :--- | :--- |
| **`T-MCP-01`** | Architecture Evaluation & Decision Records | **CURRENT** | [`t-mcp-01-architecture-evaluation/`](t-mcp-01-architecture-evaluation/README.md) — 11 Evaluation Reports, ADR-0001 through ADR-0012, Master Target Architecture, Remediation Roadmap, T-MCP-02 Implementation Brief. |
| **`T-MCP-00`** | Architecture Discovery & System Mapping | **COMPLETED** | [`t-mcp-00-architecture-discovery/`](t-mcp-00-architecture-discovery/README.md) — 15 discovery reports, 7 editable Mermaid diagrams, Discrepancy Register (D-001 to D-011), `v-T-MCP-00` baseline tag. |

---

## Era 1 — Pre-MCP Foundation Sprints

| Sprint / Version | Codename / Focus | Artifact Reference |
| :--- | :--- | :--- |
| **v1.5.1** | Production Plugin Validation | [`v1.5.1-production-plugin-validation/`](v1.5.1-production-plugin-validation/README.md) |
| **v1.5.0** | Plugin System Foundation | [`docs/RELEASE_v1.5.0.md`](../RELEASE_v1.5.0.md) |
| **Sprint 3.12** | Live Streaming & SSE Execution Events | [`SPRINT_3.12.md`](SPRINT_3.12.md) |
| **Sprint 3.7** | Execution Context & Multi-Goal Flow | [`SPRINT_37_REPORT.md`](SPRINT_37_REPORT.md) |
| **Sprint 2** | Built-in Tools & AST Evaluator | [`SPRINT_2_REPORT.md`](SPRINT_2_REPORT.md) |
| **Sprint 1** | Architecture Foundation & Planner | [`SPRINT_1_PLAN.md`](SPRINT_1_PLAN.md) |
| **Sprint 0** | Project Genesis & Baseline | [`SPRINT_0_SUMMARY.md`](SPRINT_0_SUMMARY.md) |