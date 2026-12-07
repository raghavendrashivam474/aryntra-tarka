# Architecture Review Report

**Sprint**: T-MCP-04: Tool Subsystem Unification & MCP Client Implementation  
**Status**: Completed  
**Author**: Aryntra Tarka Development Team  
**Date**: December 2026  
**Reference ADRs**: ADR-0006, ADR-0007, ADR-0008, ADR-0009, ADR-0010, ADR-0011, ADR-0012  

---

## 1. Architecture Review & Assessment

Sprint T-MCP-04 underwent continuous architectural review to ensure strict compliance with Tarka's foundational system design principles:
1. **Single Execution Spine**: Execution flow is strictly centralized.
2. **Contract Purity**: Zero parallel tool bases or alternative registries.
3. **Async Integrity**: Pure async-await concurrency with zero `asyncio.run()` event loop nesting.
4. **Security by Design**: Defense-in-depth through least privilege, explicit HITL gating, subprocess isolation, and audit redaction.

---

## 2. Compliance with Architecture Decision Records (ADRs)

| ADR | Title | Compliance Assessment | Status |
| :--- | :--- | :--- | :--- |
| **ADR-0006** | Two-Phase Deprecation Strategy | Phase 2 executed: legacy `backend/tools/` and `intelligent_planner.py` retired after 0 active dependencies verified. | **COMPLIANT** |
| **ADR-0007** | Authoritative Tool Registry & Single Execution Spine | All MCP tools adapt to `BaseTool` and register in `backend/agent/tools/registry.py`. Single scheduler retained. | **COMPLIANT** |
| **ADR-0008** | In-Process Python MCP Client Architecture | Standard in-process client implemented under `backend/mcp/` supporting `stdio` and `sse`. | **COMPLIANT** |
| **ADR-0009** | Capability Risk Tiering & HITL Gating | Risk tiering enforced in `ToolRegistry`; untrusted servers default to `HIGH_RISK`; approval callbacks block unauthorized calls. | **COMPLIANT** |
| **ADR-0010** | Subprocess Isolation & Security Hardening | `StdioTransport` enforces `shell=False`, environment allowlists, and process group termination. | **COMPLIANT** |
| **ADR-0011** | Structured Audit Logging & Secret Redaction | JSONL audit logger redacts sensitive credentials via recursive regex scanning. | **COMPLIANT** |
| **ADR-0012** | MCP Server Configuration Schema | `config/mcp_servers.json` schema validated with `${ENV_VAR}` expansion. | **COMPLIANT** |

---

## 3. Architecture Non-Duplication Evidence

1. **Registry Verification**:
   * `backend/agent/tools/registry.py` is the **only** tool registry in the codebase.
   * `backend/tools/` was permanently deleted and verified via automated tests.
2. **Scheduler Verification**:
   * `backend/runtime/execution/scheduler.py` is the **only** execution scheduler.
   * `backend/mcp/` contains protocol clients and transports only; zero scheduler classes exist in `backend/mcp/`.
3. **Runtime Coordination**:
   * `AgentRuntime` interacts with `ToolRegistry` through `ExecutionScheduler` identically for native tools, plugin tools, and MCP tools.

---

## 4. End-to-End Execution Sequence Diagram

```text
User / Planner       AgentRuntime       ExecutionScheduler       ToolRegistry       MCPToolAdapter       StdioTransport       MCP Server Process
      │                   │                     │                     │                   │                   │                     │
      │──execute_step────>│                     │                     │                   │                   │                     │
      │                   │──schedule_action──>│                     │                   │                   │                     │
      │                   │                     │──execute_action────>│                   │                   │                     │
      │                   │                     │                     │──check_perm()────>│                   │                     │
      │                   │                     │                     │<──approved────────│                   │                     │
      │                   │                     │                     │──validate_input()─│                   │                     │
      │                   │                     │                     │──execute()───────>│                   │                     │
      │                   │                     │                     │                   │──call_tool()─────>│                     │
      │                   │                     │                     │                   │                   │──JSON-RPC Request──>│
      │                   │                     │                     │                   │                   │<─JSON-RPC Response──│
      │                   │                     │                     │                   │<──CallResult──────│                     │
      │                   │                     │                     │<──ActionResult────│                   │                     │
      │                   │                     │<──StepResult────────│                   │                   │                     │
      │                   │<──ExecutionResult───│                     │                   │                   │                     │
      │<──StepFinished────│                     │                     │                   │                   │                     │

```

---

## 5. Acceptance Criteria Verification

| ID | Criterion | Verification Evidence | Status |
| --- | --- | --- | --- |
| **AC-20** | Architecture changes documented with evidence | Full architectural sequence, ADR compliance matrix, and verification proof provided | **PASSED** |

```