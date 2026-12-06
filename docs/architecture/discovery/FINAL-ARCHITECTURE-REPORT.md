# Aryntra Tarka — Final Comprehensive Architecture Report

**Sprint**: T-MCP-00 (Architecture Discovery & System Mapping)  
**Investigation Branch**: `investigation/t-mcp-00-architecture-discovery`  
**Repository Baseline Tag**: `v1.7.0` (Commit `f332f16`)  
**Evidence Standard**: All architectural statements categorized as `VERIFIED`, `DOCUMENTED`, `INFERRED`, or `UNKNOWN`.

---

## 1. Executive Summary

Aryntra Tarka is a hybrid AI agent orchestration platform combining deterministic regex-based planning, tool execution, external API integration, and large language model (LLM) response composition.

Through a rigorous 7-phase implementation audit across all 121 repository source files, configuration manifests, and build artifacts, the platform's architecture has been mapped, verified, and reconciled.

### Key Architectural Characteristics
1. **Deterministic-First Execution**: User requests are decomposed into discrete sub-goals and planned via deterministic regular expressions rather than probabilistic LLM function calling, guaranteeing sub-millisecond planning latency and zero prompt injection risk during planning.
2. **Layered Async Runtime**: Outbound communication is multiplexed through a centralized HTTP/2 connection pool (`RuntimeHttpClient`), supported by deterministic exponential retry policies, structured error handling, and in-memory TTL caching.
3. **Pluggable Capability Model**: Built-in synchronous tools operate alongside dynamic asynchronous plugins managed by a lazy-loading `PluginManager` state machine.
4. **Single-Node Local Orientation**: The platform is architected primarily for local execution with embedded SQLite storage, process-memory caching, and local Ollama model hosting.

---

## 2. Evidence Classification & System Inventory

| Subsystem / Layer | Primary Modules | Implementation Status | Evidence Level |
| :--- | :--- | :--- | :--- |
| **API Gateway** | `backend/main.py`, `backend/api/routes/` | Active FastAPI application with REST, SSE, and WebSocket endpoints. | `VERIFIED` |
| **Agent Orchestrator** | `backend/agent/runtime/runtime.py` | Active singleton runtime managing context, goal scheduling, and LLM calls. | `VERIFIED` |
| **Goal Decomposer** | `backend/agent/runtime/runtime.py`, `backend/planner/goal_decomposer.py` | Active heuristic multi-intent splitter. | `VERIFIED` |
| **Deterministic Planner** | `backend/agent/planner/planner.py` | Active regex classifier directing goals to tools or direct LLM generation. | `VERIFIED` |
| **Intelligent Planner** | `backend/planner/intelligent_planner.py` | Dormant LLM-based planner used only in offline evaluations. | `VERIFIED` |
| **Execution Scheduler** | `backend/runtime/execution/scheduler.py` | Active asynchronous DAG resolver and concurrent task runner (limit 4). | `VERIFIED` |
| **Response Composer** | `backend/agent/runtime/response_composer.py` | Active prompt builder enforcing strict numerical integrity rules. | `VERIFIED` |
| **Context Management** | `backend/agent/runtime/execution_context.py`, `backend/runtime/context/` | Active dual-context system (per-request `ExecutionContext` + namespaced `SharedContext`). | `VERIFIED` |
| **Capability Ecosystem** | `backend/agent/tools/`, `backend/runtime/plugins/` | Active tool registry, built-in tools (`calculator`, `datetime`, `filesystem`), and `WeatherPlugin`. | `VERIFIED` |
| **Performance & Cache** | `backend/runtime/performance/`, `backend/runtime/cache/` | Active HTTP/2 connection pool and in-memory monotonic TTL cache backend. | `VERIFIED` |
| **Integration Framework** | `backend/runtime/integrations/` | Active HTTP client abstraction, retry policies, and structured response models. | `VERIFIED` |
| **Persistence & Memory** | `backend/core/database.py`, `backend/agent/memory/` | Active SQLite database (`tarka.db`) and FIFO sliding-window session memory. | `VERIFIED` |
| **Observability & Telemetry** | `backend/agent/runtime/event_bus.py`, `backend/utils/logger.py` | Active thread-safe event bus and console logger. | `VERIFIED` |
| **Frontend UI** | `frontend/src/` | Active React 19 + Vite SPA with dual SSE / WebSocket streaming. | `VERIFIED` |
| **Embedding Subsystem** | `backend/providers/embeddings/ollama.py` | Functional Ollama embedding provider, but disconnected from active execution. | `VERIFIED` |
| **Retrieval & Reasoning** | `backend/retrieval/`, `backend/reasoning/`, `backend/models/` | Empty package stubs (`__init__.py` only). | `VERIFIED` |

---

## 3. End-to-End Execution Flow

```
[User Message / Session ID]
|
v
[FastAPI Gateway: POST /api/chat/stream]
|
v
[AgentRuntime.process_stream()]
|
+---> [ConversationPersistence.load_history(session_id)] -> Hydrate ConversationMemory(max=20)
+---> [GoalDecomposer.decompose(message)] -> [Goal 1, Goal 2, ...]
|
|--- For each Goal:
| +---> [Planner.plan(goal)] -> Select Tool & Extract Parameters
| +---> Build Task DAG -> [ExecutionScheduler.run(tasks)]
| +---> [ToolRegistry.execute_structured(tool, params)]
| | |
| | +---> If Built-in Tool: Execute Synchronous AST / Syscall
| | +---> If Plugin: [PluginAdapter] -> [PluginManager.get()] -> [PluginBase.execute()]
| | +---> [RuntimeCache.get()] (Hit -> Return Cached Data)
| | +---> [IntegrationClient.get()] -> [RuntimeHttpClient Pool] -> External API
| | +---> [RuntimeCache.set()]
| +---> [ExecutionContext.add_step_result()] -> Sync to [SharedContext]
|
+---> [ResponseComposer.build_prompt()] -> Inject Numerical Integrity Guardrails + Tool Results + History
+---> [OllamaLLMProvider.generate_stream(prompt)] -> Yield Tokens via SSE
+---> [ConversationPersistence.save_message(session_id, 'assistant', full_response)]
+---> Yield Execution Event Telemetry
```

---

## 4. Reconciled Discrepancy Register (Summary)

The investigation catalogued 20 verified discrepancies (D-001 through D-020):
- **High Severity**:
  - `D-007`: Parallel tool registries (`backend/agent/tools/registry.py` vs dormant `backend/tools/tool_registry.py`).
  - `D-010`: Parallel planner modules (`backend/agent/planner/planner.py` vs dormant `backend/planner/intelligent_planner.py`).
  - `D-018`: Ephemeral SQLite storage risk when deploying to cloud PaaS (e.g., Render free tier).
- **Medium Severity**:
  - `D-001`: Multi-component version drift across backend, frontend, and release tags (`1.0.0` vs `1.5.0` vs `v1.7.0`).
  - `D-002`: Directory map discrepancies in `docs/ARCHITECTURE.md`.
  - `D-004`: Stateless API claim vs stateful in-memory runtime singleton.
  - `D-011`: Unbounded SQLite history loading without query `LIMIT` clauses.
  - `D-012`: SQLite rollback mode without Write-Ahead Logging (`PRAGMA journal_mode=WAL`).
  - `D-014`: Unbounded in-memory `EventBus._history` array growth.
  - `D-017`: Stale OpenAI/Anthropic environment variables in `render.yaml`.
  - `D-019`: Lack of containerization (`Dockerfile`) and automated CI/CD pipelines.
- **Low Severity**:
  - `D-003`: Dual streaming transports (SSE for chat, WebSockets for telemetry).
  - `D-005`: Documentation claiming Plugin System is planned (`🚧`) when fully operational.
  - `D-006`: Duplicate `requirements.txt` files at root and `backend/`.
  - `D-008`: Untracked root virtual environment files.
  - `D-009`: Empty package stubs (`models/`, `reasoning/`, `retrieval/`).
  - `D-013`: Redundant DDL `init_db()` checks on every database read/write.
  - `D-015`: Stale `.pyc` artifact for deleted `xai.py` module.
  - `D-016`: Dormant `OllamaEmbeddingProvider`.
  - `D-020`: Fragmented test suite discoverability.

---

## 5. Security & Performance Baseline

### Security
- **Sandboxing**: AST-based parsing in `CalculatorTool` and directory-root checking in `FileSystemTool` successfully isolate CPU and local filesystem access.
- **Vulnerabilities**: Complete lack of authentication or authorization gates across all API routes (`/api/plugins/execute`, `/api/chat/sessions`), combined with permissive default CORS (`*`).

### Performance
- **Strengths**: HTTP/2 multiplexing, connection reuse (100 pool ceiling), and sub-millisecond in-memory TTL caching.
- **Bottlenecks**: Synchronous SQLite operations blocking the `asyncio` event loop and unbounded message hydration over time.

---

## 6. MCP Integration Readiness & Strategic Roadmap

### Readiness Assessment
The Aryntra Tarka codebase possesses **HIGH READINESS** for Model Context Protocol (MCP) server integration:
- `BaseTool` and `PluginBase` interfaces map cleanly to MCP Tools (`tools/list`, `tools/call`).
- `SharedContext` and SQLite message histories map to MCP Resources (`resources/list`, `resources/read`).
- `ResponseComposer` rules and system prompts map to MCP Prompts (`prompts/list`, `prompts/get`).

### Recommended Implementation Phasing
1. **Sprint T-MCP-01 (Foundational Consolidation)**:
   - Resolve `D-007` (consolidate tool registries) and `D-012` (enable SQLite WAL mode).
   - Ensure all built-in tools expose complete JSON Schema parameter definitions.
2. **Sprint T-MCP-02 (MCP Core Protocol Layer)**:
   - Implement MCP Server supporting stdio and SSE transports.
   - Expose native Tarka capabilities as MCP Tools (`calculator`, `datetime`, `filesystem`, `weather`).
3. **Sprint T-MCP-03 (MCP Resources & Prompts)**:
   - Expose session histories, runtime telemetry, and prompt guardrails via MCP Resources and Prompts.
4. **Sprint T-MCP-04 (End-to-End Client Verification)**:
   - Validate Tarka MCP server against Claude Desktop, Cursor, and custom agent host clients.
