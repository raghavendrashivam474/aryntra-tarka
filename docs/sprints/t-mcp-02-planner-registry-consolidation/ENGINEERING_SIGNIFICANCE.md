# Sprint T-MCP-02 — Engineering Significance
> **Project:** Aryntra Tarka  
> **Sprint:** T-MCP-02 (Planner & Registry Consolidation)  

---

## 1. Architectural Significance

Sprint T-MCP-02 transforms Aryntra Tarka from an ad-hoc, split codebase into a structured capability-centric architecture ready for Model Context Protocol (MCP) tool integration.

### A. Resolution of the Capability Registry Split (TD-01)
Prior to this sprint, tools were registered in two disparate formats:
1. An informal prompt-generation dictionary in `backend/tools/` lacking structured parameters or types.
2. A runtime registry in `backend/agent/tools/` executing tools without standardized schema reflection.

By implementing Draft 7 JSON Schemas directly on `BaseTool` and hardening `backend/agent/tools/registry.py`, Tarka now possesses a single authoritative capability registry. Any tool—whether built-in, loaded via local plugin, or connected as an external MCP server in future sprints—exposes an identical, machine-readable JSON Schema contract.

### B. Two-Tier Hybrid Planning (TD-02)
Rather than forcing a binary choice between slow LLM calls for trivial requests or brittle hardcoded heuristics that cannot scale, `HybridPlanner` establishes a clean two-tier architecture:
- **Tier 1 (Deterministic Fast-Path)**: Evaluates common arithmetic, time, and file queries in `< 0.20ms` with zero LLM API cost or network latency.
- **Tier 2 (Dynamic LLM Planning)**: Consumes authoritative JSON Schemas directly from the registry to plan complex multi-step workflows.

### C. Zero-Downtime Two-Phase Deprecation (ADR-0006)
By enforcing Phase 1 re-export shims with `DeprecationWarning`, the platform achieved 100% backward compatibility for existing runtime components and legacy test suites while signaling clear deprecation paths for Phase 2 (T-MCP-04).
