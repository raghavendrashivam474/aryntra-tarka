# Sprint T-MCP-01 — Objectives & Scope

## 1. Primary Objectives

1. **Convert T-MCP-00 Baseline into Approved Engineering Decisions**: Evaluate the 14 discovery reports and 11 discrepancy findings (D-001 through D-011) to establish formal Architecture Decision Records (ADRs).
2. **Execute 7 Architectural Workstreams**:
   - **Workstream A**: Planner Architecture & Reconciliation (`ADR-0001`).
   - **Workstream B**: Capability Registry Unification & JSON Schema Design (`ADR-0002`).
   - **Workstream C**: Runtime, Scheduler, Plugin & MCP Integration (`ADR-0003`, `ADR-0004`, `ADR-0007`, `ADR-0008`).
   - **Workstream D**: Python/Rust Boundary & DevBridge Role (`ADR-0005`).
   - **Workstream E**: Technical Debt, Dead Code & Deprecation Roadmap (`ADR-0006`).
   - **Workstream F**: Security, Permission Gating, Sandboxing & Observability (`ADR-0009`, `ADR-0010`, `ADR-0011`, `ADR-0012`).
   - **Workstream G**: Target MCP Architecture Consolidation & Next-Sprint Hand-off.
3. **Produce Comprehensive ADR Catalog**: Deliver formal ADRs (ADR-0001 through ADR-0012) in standard Nygard format.
4. **Deliver Implementation Blueprints**: Produce Target MCP Architecture, Phased Implementation Sequencing, Technical Debt Remediation Roadmap, and Sprint T-MCP-02 Implementation Brief.

---

## 2. Guardrails & Constraints

- **Guardrail 1**: Do not merge the dormant planner without runtime compatibility verification.
- **Guardrail 2**: Do not build a new MCP execution engine; build upon the existing scheduler and plugin infrastructure.
- **Guardrail 3**: Do not execute uncoordinated code deletions; map debt items into a prioritized P0–P3 roadmap.
- **Zero Runtime Code Modification Policy**: T-MCP-01 is an architecture evaluation sprint; zero production runtime code changes are permitted.