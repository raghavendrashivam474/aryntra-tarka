# 00 — Evaluation Scope & Baseline Validation
> **Sprint:** T-MCP-01  
> **Baseline Release:** `v-T-MCP-00` (Commit `ab042b81ed0a184f41472a69079597a26bb16abe`)  
> **Target Branch:** `investigation/t-mcp-01-architecture-evaluation`  
> **Author:** Architecture Lead / Engineering Team  
> **Status:** APPROVED BASELINE

---

## 1. Executive Context & Mission
Sprint T-MCP-00 answered:
*What exists, how does it work, and what problems can we verify?*

Sprint T-MCP-01 answers:
*What should change, what should remain, what should be reused, and what is the safest, zero-regression way forward?*

This evaluation package establishes evidence-backed Architecture Decision Records (ADRs) to govern Tarka's evolution from a local regex-driven agent into a modular Model Context Protocol (MCP) host and capability platform.

---

## 2. Authoritative Baseline Verification
The starting baseline was verified against the repository at `C:\Users\ragha\Documents\Temp_Workspace\aryntra-tarka` prior to authoring any architectural decisions:

| Baseline Criterion | Expected Value | Verified Value | Evidence Level |
| :--- | :--- | :--- | :--- |
| **Branch** | `main` | `main` | `VERIFIED` |
| **HEAD Commit** | `ab042b81ed0a184f41472a69079597a26bb16abe` | `ab042b81ed0a184f41472a69079597a26bb16abe` | `VERIFIED` |
| **Release Tag** | `v-T-MCP-00` | Points to `ab042b81ed...` | `VERIFIED` |
| **Working Tree** | Clean | Clean at sprint onset | `VERIFIED` |
| **Active Test Baseline** | `backend/tests/`, `backend/planner/tests/` | 208 passed in 1.45s | `VERIFIED` |
| **Pre-existing Test Anomaly** | `tests/test_planner_sprint32.py` | Top-level `sys.exit(1)` script | `VERIFIED` |

---

## 3. Non-Negotiable Governance Principles
1. **Runtime Stability (Constitution Principle 1):** The execution runtime (`ExecutionScheduler`, `PlanExecutor`, `AgentRuntime`) is foundational. New capabilities must integrate via plugins and adapters, not by modifying runtime contracts.
2. **Plugins over Modifications (Constitution Principle 2):** MCP host capabilities must integrate as a first-class `BasePlugin` managed by `PluginManager` and adapted to `BaseTool` via `MCPToolAdapter`.
3. **No Unilateral Planner Swaps:** The dormant `IntelligentPlanner` will not replace the live `Planner` until contract mismatches (schema, async signatures, provider `.chat()` interface, and nonexistent tool metadata) are reconciled behind an explicit compatibility adapter.
4. **Evidence-Gated Remediation:** Discrepancies and technical debt (`D-003` through `D-020`) will not be treated as immediate code-change mandates. Each is evaluated for real user impact, blast radius, dependencies, and reversibility.
5. **Read-Only Sprint Boundary:** Zero runtime code modifications are permitted during T-MCP-01 without explicit ADR sign-off and project-owner approval gates.
