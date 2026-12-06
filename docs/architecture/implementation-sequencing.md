# Aryntra Tarka: MCP Host Phased Implementation Sequencing

This document defines the strict sequential progression for implementing the target MCP host architecture across Sprints `T-MCP-02` through `T-MCP-06`.

---

## Phased Sprint Progression

```mermaid
gantt
    title MCP Host Implementation Sequencing
    dateFormat  YYYY-MM-DD
    section Phase 1: Foundation
    T-MCP-02 Planner & Registry Consolidation       :active, 2025-02-17, 7d
    section Phase 2: Core Execution
    T-MCP-03 Async Scheduler & LLM Chat Interface   :2025-02-24, 7d
    section Phase 3: Protocol Subsystem
    T-MCP-04 MCP Client & Transport Implementation :2025-03-03, 7d
    section Phase 4: Security & Ecosystem
    T-MCP-05 Permissions, Sandboxing & Observability:2025-03-10, 7d
    section Phase 5: Hardening & Desktop
    T-MCP-06 Desktop UI Bridge & E2E Validation    :2025-03-17, 7d

```

---

## Detailed Sprint Scopes

### Sprint `T-MCP-02`: Planner & Registry Consolidation (Foundation)

* **Primary Goals:**
* Consolidate registry into `backend/agent/tools/registry.py` with `ToolDescriptor` (JSON Schema Draft 7).
* Implement `HybridPlanner` (`backend/agent/planner/hybrid_planner.py`) reconciling schema differences (`step_id`, `tool_name`, `parameters`, `dependencies`).
* Wire legacy aliases and emit `DeprecationWarning` for `backend/tools/` and `backend/planner/`.
* Ensure 100% of existing 208 unit tests pass without regressions.


* **Dependencies:** `T-MCP-01` Architecture Evaluation (Complete).
* **Exit Gate:** Unified registry powers both fast-path regex and mock LLM plans; zero test regressions.

---

### Sprint `T-MCP-03`: Asynchronous Scheduler & LLM Chat Provider

* **Primary Goals:**
* Refactor `ExecutionScheduler` to native async (`async def execute_plan`) with `asyncio.to_thread` for sync tools.
* Implement DAG dependency resolution for parallel step execution.
* Introduce `CancellationToken` and timeout enforcement.
* Extend `BaseLLMProvider` with `chat(messages, tools)` and update `OllamaLLMProvider`.
* Isolate `tests/test_planner_sprint32.py` into standard pytest test suite.


* **Dependencies:** `T-MCP-02`.
* **Exit Gate:** Asynchronous multi-step tool execution running concurrently without event loop errors.

---

### Sprint `T-MCP-04`: MCP Protocol Client Subsystem (`backend/mcp/`)

* **Primary Goals:**
* Build `MCPClient` implementing JSON-RPC 2.0 (`initialize`, `tools/list`, `tools/call`, `ping`).
* Implement `StdioTransport` (async subprocess management) and `SSETransport`.
* Create `MCPToolAdapter` converting MCP tools into `BaseTool` instances.
* Build `MCPClientManager` supporting `mcp_servers.json` configuration loading with `${ENV_VAR}` expansion.
* Delete deprecated directories (`backend/tools/`, `backend/planner/`).


* **Dependencies:** `T-MCP-03`.
* **Exit Gate:** Agent successfully discovers and executes tools from standard external MCP servers (e.g., `@modelcontextprotocol/server-filesystem`).

---

### Sprint `T-MCP-05`: Security Gating, Subprocess Sandboxing & Observability

* **Primary Goals:**
* Implement `RiskLevel` gating and human-in-the-loop confirmation hooks.
* Add OS Job Object process group sandboxing and environment sanitization to `StdioTransport`.
* Implement JSONL structured audit logger with sensitive credential redactor.


* **Dependencies:** `T-MCP-04`.
* **Exit Gate:** High-risk tool calls pause for approval; processes terminate cleanly; audit log captures redacted trace.

---

### Sprint `T-MCP-06`: DevBridge Desktop Integration & End-to-End Hardening

* **Primary Goals:**
* Connect Python MCP host event streams to Tauri/DevBridge desktop UI via IPC.
* Implement UI confirmation dialogs for permission gates.
* Comprehensive stress testing with 50+ concurrent MCP sessions and fault-injection tests.
* Freeze `v1.0` MCP Host Architecture release.


* **Dependencies:** `T-MCP-05`.
* **Exit Gate:** Production-ready desktop AI operating system host with full MCP ecosystem interoperability.

```