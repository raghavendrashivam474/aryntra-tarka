# Target Model Context Protocol (MCP) Host Architecture Specification

## 1. System Vision & Architecture Principles

Aryntra Tarka is an extensible AI desktop operating system host designed to orchestrate local workflows, native tools, and Model Context Protocol (MCP) servers. The target architecture unifies synchronous fast-path execution with intelligent multi-step LLM tool orchestration, maintaining high performance, strict process sandboxing, and complete audibility.

### Core Architectural Principles
1. **Unified Tool Contract:** Every tool—whether an in-process Python utility, a legacy plugin, or an external MCP server running over `stdio` or `SSE`—implements the unified `BaseTool` specification with standard JSON Schema descriptors.
2. **Deterministic Fast Path (<1ms) with LLM Fallback:** Simple, frequent queries resolve deterministically via regex (`<1ms`) without LLM latency; complex multi-tool workflows leverage Tier-2 LLM planning.
3. **Async-First DAG Execution:** The execution scheduler is natively asynchronous, supporting parallel branch execution up to configurable concurrency limits while preventing event loop deadlocks.
4. **Zero-Trust Tool Isolation:** Subprocess transports are isolated via OS process groups/Job Objects; destructive operations require Human-in-the-Loop (HITL) approval.
5. **Decoupled Boundary:** The Python backend operates autonomously in headless environments, with DevBridge (Rust) providing native desktop integration and window lifecycle management over localhost IPC.

---

## 2. Target Component Hierarchy & Module Layout

```text
aryntra-tarka/
├── backend/
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── runtime.py             # AgentRuntime: Main orchestrator (sync & async facades)
│   │   ├── scheduler.py           # ExecutionScheduler: DAG runner, concurrency, cancellation
│   │   ├── cancellation.py        # CancellationToken & execution tokens
│   │   ├── events.py              # ExecutionEvent streaming envelopes
│   │   ├── audit.py               # JSONL structured audit logger with secret masking
│   │   ├── planner/
│   │   │   ├── __init__.py
│   │   │   ├── base.py            # BasePlanner abstract contract
│   │   │   ├── hybrid_planner.py  # HybridPlanner: Tier-1 Regex + Tier-2 LLM Planner
│   │   │   ├── regex_planner.py   # Deterministic Regex fast path (<1ms)
│   │   │   ├── llm_planner.py     # Asynchronous LLM planner with JSON Schema tool calling
│   │   │   ├── schemas.py         # Unified ExecutionPlan, ExecutionPlanStep, ExecutionContext
│   │   │   └── exceptions.py      # PlannerException hierarchy
│   │   ├── tools/
│   │   │   ├── __init__.py
│   │   │   ├── base.py            # BaseTool contract & ToolDescriptor (JSON Schema Draft 7)
│   │   │   ├── registry.py        # Authoritative Unified ToolRegistry
│   │   │   ├── permissions.py     # RiskLevel enum, PermissionGate, HITL confirmation
│   │   │   └── builtins/          # Core native tools (echo, calculator, clock, system_info)
│   │   └── llm/
│   │       ├── __init__.py
│   │       ├── base.py            # BaseLLMProvider: generate() and chat(messages, tools)
│   │       ├── ollama.py          # OllamaLLMProvider (local Ollama REST client)
│   │       └── mock.py            # MockLLMProvider for isolated testing
│   ├── mcp/                       # NEW: Model Context Protocol Subsystem
│   │   ├── __init__.py
│   │   ├── client.py              # MCPClient: JSON-RPC 2.0 handshake & method routing
│   │   ├── manager.py             # MCPClientManager: config parsing, server lifecycle, health
│   │   ├── config.py              # Configuration parser with ${ENV_VAR} expansion
│   │   ├── transport/
│   │   │   ├── __init__.py
│   │   │   ├── base.py            # BaseTransport abstract interface
│   │   │   ├── stdio.py           # StdioTransport: Subprocess supervisor & Job Object isolation
│   │   │   └── sse.py             # SSETransport: HTTP client for remote MCP endpoints
│   │   ├── adapters/
│   │   │   ├── __init__.py
│   │   │   ├── tool.py            # MCPToolAdapter: Wraps MCP tools into BaseTool
│   │   │   └── resource.py        # MCPResourceAdapter: Resource discovery and context reading
│   │   └── types.py               # Protocol dataclasses & JSON-RPC envelopes
│   ├── plugins/
│   │   ├── base.py                # BasePlugin: In-process extension interface
│   │   ├── manager.py             # PluginManager: Coordinates native plugins + MCP servers
│   │   └── adapter.py             # Legacy plugin adapter
│   ├── planner/                   # DEPRECATED: Phase 1 alias redirects -> Deleted in T-MCP-04
│   └── tools/                     # DEPRECATED: Phase 1 alias redirects -> Deleted in T-MCP-04
├── devbridge/                     # Native Rust OS engine & Tauri integration
│   ├── Cargo.toml
│   └── src/
└── tests/
    └── backend/                   # Consolidated test suites

```

---

## 3. Comprehensive End-to-End Execution Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Client as Desktop UI / CLI
    participant Runtime as AgentRuntime
    participant Planner as HybridPlanner
    participant Registry as ToolRegistry
    participant Scheduler as ExecutionScheduler
    participant Gate as PermissionGate
    participant Tool as MCPToolAdapter / BaseTool
    participant Audit as AuditLogger

    Client->>Runtime: execute(request: ExecutionRequest)
    Runtime->>Audit: log(EVENT_REQUEST_RECEIVED)
    Runtime->>Planner: create_plan(request.query, context)

    rect rgb(240, 248, 255)
    Note over Planner: Tier-1 Evaluation
    Planner->>Planner: Match query against regex patterns
    alt Deterministic Match Found
        Planner-->>Runtime: ExecutionPlan(fast_path=True, steps=[step])
    else No Deterministic Match (Tier-2 Fallback)
        Planner->>Registry: get_all_tool_schemas()
        Registry-->>Planner: list[ToolDescriptor]
        Planner->>Planner: Call LLM chat(messages, tools)
        Planner->>Planner: Parse JSON response into DAG steps
        Planner-->>Runtime: ExecutionPlan(fast_path=False, steps=[...])
    end
    end

    Runtime->>Scheduler: execute_plan(plan, context, cancellation_token)

    loop For each step in Plan DAG
        Scheduler->>Scheduler: Check cancellation_token
        Scheduler->>Gate: check_permission(step, tool, context)
        alt Step is Destructive (Tier 2 Risk)
            Gate->>Client: Request User Confirmation
            Client-->>Gate: User Grants Approval
        end
        Gate-->>Scheduler: Permission Granted

        Scheduler->>Audit: log(STEP_STARTED, tool_name, params)
        Scheduler->>Tool: execute(**params)
        Tool-->>Scheduler: ToolResult(data=...)
        Scheduler->>Audit: log(STEP_COMPLETED, duration_ms)
        Scheduler->>Client: Stream ExecutionEvent(STEP_COMPLETED)
    end

    Scheduler-->>Runtime: ExecutionSummary(results)
    Runtime->>Audit: log(EVENT_REQUEST_COMPLETED)
    Runtime-->>Client: ExecutionResponse(status=SUCCESS, result=...)

```

---

## 4. Architectural Decision Compliance Matrix

| ADR ID | Decision Title | Target Architecture Realization |
| --- | --- | --- |
| **`ADR-0001`** | Planner Architecture | `HybridPlanner` with Tier-1 fast path (`<1ms`) and Tier-2 LLM fallback. |
| **`ADR-0002`** | Capability Registry Unification | `backend/agent/tools/registry.py` is sole registry; `BaseTool.get_schema()` emits JSON Schema Draft 7. |
| **`ADR-0003`** | MCP Host Integration Approach | Native in-process `backend/mcp/` subsystem with `stdio` and `SSE` transports. |
| **`ADR-0004`** | Plugin System MCP Alignment | `PluginManager` unifies native in-process plugins and external MCP servers. |
| **`ADR-0005`** | Python/Rust Boundary | Python backend is 100% headless capable; Rust DevBridge communicates via IPC. |
| **`ADR-0006`** | Legacy Code Deprecation | Two-phase deprecation of `backend/tools/` and `backend/planner/` with alias shims. |
| **`ADR-0007`** | Scheduler Concurrency & DAG | Async-first scheduler with `asyncio.to_thread` and DAG parallel execution. |
| **`ADR-0008`** | Cancellation, Timeout & Streaming | Cooperative `CancellationToken`, per-step timeouts, and async event generator. |
| **`ADR-0009`** | Tool Permission System & HITL | `RiskLevel` classification with Human-in-the-Loop modal gating for high-risk tools. |
| **`ADR-0010`** | Transport Process Isolation | `StdioTransport` with `shell=False`, sanitized `ENV`, and OS Job Object tree cleanup. |
| **`ADR-0011`** | Audit Logging & Observability | Structured JSONL audit log stream with automated secret masking. |
| **`ADR-0012`** | Configuration & Secret Management | Standard `mcp_servers.json` with dynamic `${ENV_VAR}` expansion and OS keychain hooks. |

```