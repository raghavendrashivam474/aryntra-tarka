# Sprint T-MCP-01 — Deliverables Inventory

## 1. Architecture Evaluation Reports (`docs/architecture/evaluation/`)
1. `00-evaluation-scope.md`: Scope, methodology & evidence classification.
2. `01-planner-evaluation.md`: Planner split-brain & reconciliation analysis.
3. `02-registry-evaluation.md`: Registry split-brain & JSON Schema design.
4. `03-runtime-plugin-evaluation.md`: Runtime, scheduler & plugin evaluation.
5. `04-python-rust-boundary-evaluation.md`: Python/Rust boundary & DevBridge role.
6. `05-technical-debt-evaluation.md`: Technical debt inventory & risk matrix.
7. `06-security-trust-evaluation.md`: Security, permission gating & isolation.
8. `07-testing-strategy-evaluation.md`: Testing strategy, isolation & mocks.
9. `08-desktop-integration-evaluation.md`: Desktop integration & Tauri event bridge.
10. `09-mcp-ecosystem-compatibility.md`: MCP ecosystem & server compatibility.
11. `10-observability-metrics-evaluation.md`: Observability, OpenTelemetry & telemetry.

## 2. Architecture Decision Records (`docs/architecture/decisions/`)
- `INDEX.md`: Master ADR decision matrix.
- `ADR-0001`: Planner Architecture & Reconciliation Strategy.
- `ADR-0002`: Capability Registry Unification & Schema Design.
- `ADR-0003`: Model Context Protocol (MCP) Host Integration.
- `ADR-0004`: Plugin System Alignment with MCP Standards.
- `ADR-0005`: Python/Rust Boundary & DevBridge Role.
- `ADR-0006`: Legacy & Duplicate Code Deprecation Strategy.
- `ADR-0007`: ExecutionScheduler Concurrency & Async Pipeline.
- `ADR-0008`: Pipeline Cancellation, Timeout & Streaming.
- `ADR-0009`: Capability-Based Tool Permission System & HITL.
- `ADR-0010`: MCP Subprocess Transport Sandboxing & Isolation.
- `ADR-0011`: Structured Audit Logging & Observability.
- `ADR-0012`: Configuration, Environment & Secret Management.

## 3. Architecture Diagrams (`docs/architecture/diagrams/`)
- `README.md`: Diagram catalog and status classification.
- `planner-evolution.md`: HybridPlanner Tier-1 vs Tier-2 sequence.
- `capability-registry.md`: Unified ToolRegistry & ToolDescriptor schema.
- `mcp-runtime-pipeline.md`: MCP execution pipeline & scheduler DAG.
- `python-rust-boundary.md`: DevBridge IPC & Python runtime boundary.
- `security-trust-boundaries.md`: Permission gating & subprocess sandboxing.

## 4. Master Specifications & Blueprints (`docs/architecture/`)
- `TARGET-MCP-ARCHITECTURE.md`: Master Target MCP Host Specification.
- `FINAL-ARCHITECTURE-DECISIONS.md`: Executive Decisions Sign-Off.
- `remediation-roadmap.md`: Prioritized Technical Debt Roadmap (P0–P3).
- `implementation-sequencing.md`: Phased Implementation Plan (T-MCP-02 to T-MCP-06).
- `T-MCP-02-implementation-brief.md`: Sprint T-MCP-02 Implementation Brief.
- `README.md`: Architecture Knowledge Base Index.

## 5. Master Portal & Sprint Documentation
- `docs/README.md`: Master Documentation Portal & Authority Policy.
- `docs/sprints/README.md`: Sprints Master Index by Era.
- `docs/sprints/t-mcp-01-architecture-evaluation/`: Complete 11-file sprint package.