# Aryntra Tarka — Documentation Portal & Historical Knowledge Base

> **System Purpose:** Extensible Desktop AI Operating System & Model Context Protocol (MCP) Host Platform.  
> **Authoritative Baseline Tag:** `v-T-MCP-00` (`ab042b81ed0a184f41472a69079597a26bb16abe`)  
> **Current Architecture Track:** Sprint `T-MCP-01` (`investigation/t-mcp-01-architecture-evaluation`)  

Welcome to the Aryntra Tarka documentation portal. This repository is organized so that any engineer—whether reading today or years in the future—can unambiguously trace the technical history, ground-truth system baseline, approved architecture decisions, and active sprint roadmaps.

---

## 1. Documentation Authority & Source-of-Truth Policy

When engineering artifacts, comments, or historical notes present conflicting statements, the following precedence order strictly defines the authoritative source of truth:

| Information Type | Authoritative Source of Truth | Verification Standard |
| :--- | :--- | :--- |
| **Actual Implemented Behavior** | Current Python / Rust source code and active test suites | `pytest backend/tests/` passing test output |
| **Historical Implementation State** | Specific Git Commit SHA and Release/Baseline Tags | `v-T-MCP-00`, `v1.5.1`, `v1.5.0` tag references |
| **Approved Architectural Direction** | Accepted Architecture Decision Records (ADRs) | [`docs/architecture/decisions/`](architecture/decisions/INDEX.md) (Status: `ACCEPTED`) |
| **Current Verified Architecture Baseline** | Verified Architecture Discovery Reports | [`docs/architecture/discovery/`](architecture/discovery/FINAL-ARCHITECTURE-REPORT.md) |
| **Sprint Execution History & Validation** | Sprint Completion Reports | [`docs/sprints/`](sprints/README.md) (`SPRINT_REPORT.md`, `post_completion_report.md`) |
| **Proposed Future Architecture** | Explicitly marked RFCs, proposals, and roadmap drafts | Documents marked `Status: PROPOSED` or `RECOMMENDATION` |

---

## 2. Engineering Timeline: The Two Development Eras

The documentation and codebase reflect two distinct phases of development. Historical documents from earlier eras are preserved exactly as written to maintain an authentic, unbroken audit trail.

```
+----------------------------------------------------------------------------------------------------+
| ERA 1: PRE-MCP FOUNDATION (Genesis -> v1.7.0 / Sprints 0 -> 3.21) |
| • Focus: Rapid desktop agent prototyping, local regex planning, AST calculator, SQLite memory. |
| • Plugin System: Initial BasePlugin & Open-Meteo weather integration (v1.5.0, v1.5.1). |
| • Documentation: Ad-hoc sprint logs (SPRINT_0..SPRINT_3.12), legacy engineering notes. |
+----------------------------------------------------------------------------------------------------+
│
▼
+----------------------------------------------------------------------------------------------------+
| ERA 2: STRUCTURED MCP PLATFORM ENGINEERING (T-MCP-00 Onwards) |
| • Focus: Evolution into an extensible Model Context Protocol (MCP) Host Platform. |
| • Standards: Strict evidence grading (VERIFIED, DOCUMENTED, INFERRED), formal ADRs (ADR-0001..0012)|
| • Methodology: Two-phase deprecation, non-destructive audits, 11-document sprint packages. |
| • Track: T-MCP-00 (Discovery) -> T-MCP-01 (Evaluation & ADRs) -> T-MCP-02+ (Implementation). |
+----------------------------------------------------------------------------------------------------+
```

### Era 1 — Pre-MCP Foundation (Genesis → v1.7.0 / Sprints 0 → 3.21)
During this era, Aryntra Tarka was constructed as a standalone local AI desktop assistant. Key milestones included the regex planner, built-in tools (echo, calculator, clock), conversation sliding window memory, SQLite persistence, and the initial `BasePlugin` architecture. Sprint records from this period (`SPRINT_0_SUMMARY.md`, `SPRINT_1_PLAN.md`, `SPRINT_2_REPORT.md`, `SPRINT_3.12.md`, `SPRINT_37_REPORT.md`) are preserved in [`docs/sprints/`](sprints/README.md).

### Era 2 — Structured MCP Platform Engineering (T-MCP-00 Onwards)
Beginning with Sprint **T-MCP-00**, the project instituted rigorous architectural governance for its transformation into a production-grade Model Context Protocol (MCP) host. Every sprint in this track follows standardized 11-file sprint packages, formal Architecture Decision Records (ADRs), editable Mermaid diagrams, and strict evidence verification rules.

---

## 3. Recommended Reading Order for New Engineers

For an engineer onboarding to the project, follow this curated sequence:

1. **System Vision & Target Architecture**:
   - [`docs/architecture/TARGET-MCP-ARCHITECTURE.md`](architecture/TARGET-MCP-ARCHITECTURE.md) — The comprehensive blueprint for the MCP host platform.
   - [`docs/architecture/FINAL-ARCHITECTURE-DECISIONS.md`](architecture/FINAL-ARCHITECTURE-DECISIONS.md) — The executive summary of all approved architectural decisions.

2. **Core Decisions & Trade-Offs (ADRs)**:
   - [`docs/architecture/decisions/INDEX.md`](architecture/decisions/INDEX.md) — Master index of ADR-0001 through ADR-0012.
   - Key records: [ADR-0001 (HybridPlanner)](architecture/decisions/ADR-0001-planner-architecture.md), [ADR-0002 (Unified Registry)](architecture/decisions/ADR-0002-capability-registry.md), [ADR-0003 (MCP Host Architecture)](architecture/decisions/ADR-0003-mcp-integration-approach.md), [ADR-0007 (Async Scheduler)](architecture/decisions/ADR-0007-scheduler-concurrency-pipeline.md).

3. **Ground-Truth Discovery Baseline (T-MCP-00)**:
   - [`docs/architecture/discovery/FINAL-ARCHITECTURE-REPORT.md`](architecture/discovery/FINAL-ARCHITECTURE-REPORT.md) — Complete 121-file baseline audit.
   - [`docs/architecture/discovery/10-discrepancy-register.md`](architecture/discovery/10-discrepancy-register.md) — Verified split-brains and technical debt findings (D-001 through D-011).

4. **Visual Architecture Diagrams**:
   - [`docs/architecture/diagrams/README.md`](architecture/diagrams/README.md) — Catalog of all 13 architecture diagrams, split between Baseline Ground-Truth and Target Evolution.

5. **Implementation Roadmaps**:
   - [`docs/architecture/implementation-sequencing.md`](architecture/implementation-sequencing.md) — Phased rollout across Sprints T-MCP-02 through T-MCP-06.
   - [`docs/architecture/T-MCP-02-implementation-brief.md`](architecture/T-MCP-02-implementation-brief.md) — Immediate next-sprint developer specification.

---

## 4. Master Directory Navigation Map

```
docs/
├── README.md # THIS FILE: Master entry point & authority policy
├── ARCHITECTURE.md # Legacy top-level architectural overview (v1.5.0 era)
├── BACKLOG.md # Product backlog & feature ideas
├── CONSTITUTION.md # Engineering principles & core development rules
├── DEPLOYMENT.md # Deployment, packaging & installation guidelines
├── ROADMAP.md # High-level product roadmap
├── RELEASE_v1.5.0.md # Historical v1.5.0 release notes
├── RELEASE_v1.5.1.md # Historical v1.5.1 release notes
│
├── architecture/ # Canonical Architecture Knowledge Base (Era 2)
│ ├── README.md # Architecture index & subsystem guides
│ ├── TARGET-MCP-ARCHITECTURE.md # Master Target MCP Host Specification
│ ├── FINAL-ARCHITECTURE-DECISIONS.md # Executive Decisions Sign-Off
│ ├── remediation-roadmap.md # Prioritized Technical Debt Remediation Roadmap (P0-P3)
│ ├── implementation-sequencing.md # Phased Implementation Roadmap (T-MCP-02 to T-MCP-06)
│ ├── T-MCP-02-implementation-brief.md # Next-Sprint Developer Brief
│ ├── discovery/ # Sprint T-MCP-00: Verified Baseline Discovery Reports (00-14)
│ ├── evaluation/ # Sprint T-MCP-01: Architecture Evaluation Reports (00-10)
│ ├── decisions/ # Formal Architecture Decision Records (ADR-0001 to ADR-0012)
│ └── diagrams/ # Mermaid System Architecture & Data Flow Diagrams (13 diagrams)
│
├── sprints/ # Sprint Execution Packages & Retrospectives
│ ├── README.md # Sprints Index by Engineering Era
│ ├── t-mcp-01-architecture-evaluation/ # Sprint T-MCP-01 Package (Current)
│ ├── t-mcp-00-architecture-discovery/ # Sprint T-MCP-00 Package (Completed)
│ ├── v1.5.1-production-plugin-validation/ # Sprint v1.5.1 Package (Completed)
│ └── SPRINT_*.md # Historical sprint logs (Sprint 0 through Sprint 37)
│
└── engineering/ # Engineering patterns, lessons learned, and standards
├── README.md # Engineering index & guidelines
├── RELEASE_v1.7.0.md # Release notes for v1.7.0
├── lessons/ # Lessons learned across development milestones
├── patterns/ # Design patterns (Plugin, Service Layer, Error Handling)
├── playbooks/ # Operational playbooks
├── reviews/ # Review checklists
├── standards/ # Coding, Git, and Documentation standards
└── templates/ # Reusable engineering templates
```