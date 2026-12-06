# Aryntra Tarka — Architecture Diagrams Index

This directory contains the authoritative visual architecture diagrams for Aryntra Tarka.

To ensure historical clarity for any engineer reviewing this repository, diagrams are strictly categorized into two groups:
1. **Category A: Baseline Ground-Truth Discovery Diagrams (`T-MCP-00`)** — Visual representations of the actual codebase as verified in `v-T-MCP-00`.
2. **Category B: Target MCP Evolution Diagrams (`T-MCP-01` onwards)** — Visual designs representing approved future target architecture, each tagged with an explicit governance status.

---

## Diagram Governance Status Glossary

- **`Implemented / Baseline`**: Reflects verified ground truth in the current production codebase.
- **`Accepted / Target`**: Approved architectural target specification formalized in an accepted ADR.
- **`Under Evaluation`**: Working hypothesis under active technical investigation.
- **`Proposed`**: Early architectural proposal pending evaluation.
- **`Superseded`**: Historical proposal replaced by a newer decision.

---

## Category A — Baseline Discovery Diagrams (Sprint T-MCP-00)

| Diagram File | Subsystem / Focus | Status | Linked Discovery Report |
| :--- | :--- | :--- | :--- |
| [`system-overview.md`](./system-overview.md) | High-level system topology & 7 core invariants | `Implemented / Baseline` | [00-repository-baseline.md](../discovery/00-repository-baseline.md) |
| [`application-flow.md`](./application-flow.md) | End-to-end request lifecycle & entry points | `Implemented / Baseline` | [01-application-architecture.md](../discovery/01-application-architecture.md) |
| [`intelligence-pipeline.md`](./intelligence-pipeline.md) | Live vs dormant planner flow | `Implemented / Baseline` | [02-intelligence-architecture.md](../discovery/02-intelligence-architecture.md) |
| [`runtime-execution.md`](./runtime-execution.md) | `AgentRuntime` & `ExecutionScheduler` pipeline | `Implemented / Baseline` | [03-runtime-architecture.md](../discovery/03-runtime-architecture.md) |
| [`data-memory-flow.md`](./data-memory-flow.md) | Conversation memory, cache & SQLite flow | `Implemented / Baseline` | [05-data-state-memory.md](../discovery/05-data-state-memory.md) |
| [`provider-networking.md`](./provider-networking.md) | LLM provider abstraction & retry policies | `Implemented / Baseline` | [07-provider-contracts.md](../discovery/07-provider-contracts.md) |
| [`frontend-observability.md`](./frontend-observability.md) | Tauri IPC bridge & EventBus telemetry | `Implemented / Baseline` | [08-frontend-architecture.md](../discovery/08-frontend-architecture.md) |

---

## Category B — Target MCP Evolution Diagrams (Sprint T-MCP-01 Onwards)

| Diagram File | Subsystem / Focus | Status | Governed By ADR |
| :--- | :--- | :--- | :--- |
| [`mcp-integration-target.md`](./mcp-integration-target.md) | Target MCP host ecosystem topology | `Accepted / Target` | [ADR-0003](../decisions/ADR-0003-mcp-integration-approach.md) |
| [`planner-evolution.md`](./planner-evolution.md) | `HybridPlanner` Tier-1 (<1ms) vs Tier-2 LLM DAG flow | `Accepted / Target` | [ADR-0001](../decisions/ADR-0001-planner-architecture.md) |
| [`capability-registry.md`](./capability-registry.md) | Unified `ToolRegistry` & `ToolDescriptor` schema | `Accepted / Target` | [ADR-0002](../decisions/ADR-0002-capability-registry.md) |
| [`mcp-runtime-pipeline.md`](./mcp-runtime-pipeline.md) | Async DAG scheduler, event streaming & MCP client | `Accepted / Target` | [ADR-0003](../decisions/ADR-0003-mcp-integration-approach.md), [ADR-0007](../decisions/ADR-0007-scheduler-concurrency-pipeline.md), [ADR-0008](../decisions/ADR-0008-cancellation-timeout-streaming.md) |
| [`python-rust-boundary.md`](./python-rust-boundary.md) | Headless Python backend & DevBridge IPC boundary | `Accepted / Target` | [ADR-0005](../decisions/ADR-0005-python-rust-boundary.md) |
| [`security-trust-boundaries.md`](./security-trust-boundaries.md) | `RiskLevel` gating, HITL modal & stdio sandboxing | `Accepted / Target` | [ADR-0009](../decisions/ADR-0009-tool-permission-system.md), [ADR-0010](../decisions/ADR-0010-transport-process-isolation.md), [ADR-0011](../decisions/ADR-0011-audit-logging-observability.md) |

---

## Rendering Instructions
All diagrams use standard [Mermaid.js](https://mermaid.js.org/) syntax and render automatically in GitHub, GitLab, VS Code, and standard Markdown previewers.