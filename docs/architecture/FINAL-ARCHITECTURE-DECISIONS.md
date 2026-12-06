# Aryntra Tarka: Final Architecture Decisions & Executive Sign-Off (Sprint T-MCP-01)

## 1. Executive Summary & Verification Statement

During Sprint T-MCP-01 (Architecture Evaluation & Decision Records), the Aryntra Tarka engineering team conducted a comprehensive, evidence-based investigation across all seven architectural workstreams. The system's baseline state (commit `ab042b81ed0a184f41472a69079597a26bb16abe`, tag `v-T-MCP-00`) was thoroughly verified, establishing a pre-change test baseline of **208 passing unit tests**.

In strict compliance with the **Three Mandatory Guardrails**:
1. **Guardrail 1 (Planner Compatibility)**: The dormant planner is not being merged directly into production; it has been reconciled into a unified `HybridPlanner` contract that preserves Tier-1 regex performance (<1ms) while enabling Tier-2 LLM planning (ADR-0001).
2. **Guardrail 2 (Preserve Runtime Infrastructure)**: No greenfield execution rewrite was authorized. The existing `AgentRuntime`, `ExecutionScheduler`, `ToolRegistry`, and `PluginManager` serve as the direct foundation for MCP host capabilities (ADR-0003, ADR-0004, ADR-0007).
3. **Guardrail 3 (Evidence-Based Prioritization)**: Technical debt items were mapped into a prioritized risk-benefit roadmap (P0 through P3), establishing a phased two-step deprecation cycle (ADR-0006).

**Zero unapproved runtime code modifications were made during Sprint T-MCP-01.**

---

## 2. Master Decision Matrix & Key Takeaways

```
+----------------------------------------------------------------------------------------------------+
| ARYNTRA TARKA MCP HOST PLATFORM |
+----------------------------------------------------------------------------------------------------+
| Agent Runtime (Sync/Async) | HybridPlanner (Tier-1 Regex <1ms + Tier-2 LLM DAG) |
| ExecutionScheduler (Async) | Unified ToolRegistry (Native Tools + MCPToolAdapters) |
| Permission Gating Engine | MCP Client Subsystem (stdio & SSE JSON-RPC 2.0 Transports) |
| Audit Logger (JSONL Spans) | DevBridge Localhost IPC (Tauri Desktop Shell & Window Management) |
+----------------------------------------------------------------------------------------------------+
```

| Decision ID | Domain | Approved Target Architecture | Target Sprint |
| :--- | :--- | :--- | :--- |
| **ADR-0001** | Planner | `HybridPlanner` with Tier-1 regex fast-path and Tier-2 LLM DAG planning | T-MCP-02 |
| **ADR-0002** | Capability Registry | Authoritative `backend/agent/tools/registry.py` emitting JSON Schema Draft 7 | T-MCP-02 |
| **ADR-0003** | MCP Host Strategy | In-process native `backend/mcp/` client layer with stdio/SSE adapters | T-MCP-04 |
| **ADR-0004** | Plugin Architecture | `PluginManager` as coordinator for native plugins and external MCP servers | T-MCP-04 |
| **ADR-0005** | Python/Rust Boundary| Headless Python agent core; Rust DevBridge as OS accelerator & UI bridge | T-MCP-05 |
| **ADR-0006** | Technical Debt | Two-phase deprecation and aliasing for `backend/tools/` and `backend/planner/` | T-MCP-02/04 |
| **ADR-0007** | Concurrency | Async-first `ExecutionScheduler` with DAG parallel execution | T-MCP-03 |
| **ADR-0008** | Streaming & Control | Cooperative `CancellationToken`, per-step timeouts, and event streaming | T-MCP-03 |
| **ADR-0009** | Security & HITL | Capability-based `RiskLevel` gating with human confirmation for Tier 2 tools | T-MCP-05 |
| **ADR-0010** | Sandboxing | Stdio subprocess supervision via Windows Job Objects / POSIX process groups | T-MCP-05 |
| **ADR-0011** | Observability | Structured JSONL audit logging with automated credential redaction | T-MCP-05 |
| **ADR-0012** | Configuration | Standard `mcp_servers.json` configuration with dynamic `${ENV_VAR}` expansion | T-MCP-04 |

---

## 3. Sprint T-MCP-02 Hand-Off Readiness

All architectural prerequisites for **Sprint T-MCP-02 (Planner & Registry Consolidation)** are complete and frozen:
- Specification: `docs/architecture/T-MCP-02-implementation-brief.md`
- Master Roadmap: `docs/architecture/implementation-sequencing.md`
- Technical Debt Plan: `docs/architecture/remediation-roadmap.md`

Sprint T-MCP-01 is officially concluded and ready for review and merge.