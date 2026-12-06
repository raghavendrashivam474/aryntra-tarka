# Engineering Post-Mortem & Sprint Completion Report
## Sprint `T-MCP-00` — Tarka Architecture Discovery & System Mapping

* **To:** Senior Engineering / Architecture Lead
* **Branch:** `investigation/t-mcp-00-architecture-discovery` (branched off `v1.7.0` / `f332f16`)
* **Sprint Type:** Forensic Architecture Discovery, Codebase Verification & MCP Readiness Assessment
* **Codebase Mutation Policy:** Strictly Read-Only (Zero functional changes to `backend/` or `frontend/`)
* **Final Status:** Complete (28 Architectural & Governance Artifacts Delivered)

---

## 1. Executive Context: Why We Ran `T-MCP-00`

Before introducing the **Model Context Protocol (MCP)** into Aryntra Tarka, we needed a zero-trust, line-by-line ground truth of how the system actually operates today versus how existing documentation claims it operates. 

If we had attempted to build MCP client/server capabilities based on `README.md` or `docs/ARCHITECTURE.md`, the implementation would have failed immediately. Existing documentation described a unified intelligent planner, a clean directory structure, and a stateless API—none of which matched the live execution path in `backend/`. 

Sprint `T-MCP-00` was executed to strip away assumptions, trace every runtime call from the React UI down to SQLite and external HTTP sockets, catalog every split-brain module and technical debt item, and design a zero-regression integration seam for MCP.

---

## 2. What We Implemented (Deliverables Inventory)

We produced **35 structured markdown deliverables** across three directories, backed by an atomic commit history:

### A. Forensic Discovery Suite (`docs/architecture/discovery/`)
1. **`00-repository-baseline.md`**: Git baseline (`v1.7.0`), directory topology, dependency lock analysis, and untracked environment audit.
2. **`01-application-architecture.md`**: FastAPI lifecycle, middleware stack, REST/SSE/WebSocket routes, and initialization order.
3. **`02-intelligence-architecture.md`**: End-to-end trace of `AgentService`, `Planner`, `AgentRuntime`, `PlanExecutor`, `ResponseComposer`, and the dormant `backend/planner/` suite.
4. **`03-runtime-architecture.md`**: `ExecutionScheduler` (DAG waves via `asyncio.gather`), `SharedContext` (copy-on-branch namespaces), `RuntimeCache` (in-memory TTL), and `RuntimeHttpClient` (`httpx` connection pooling).
5. **`04-capability-ecosystem.md`**: Built-in `BaseTool` implementations, `PluginManager` lifecycle (`UNLOADED` $\rightarrow$ `ACTIVE`), `PluginAdapter` bridging, and the Open-Meteo Weather plugin deep-dive.
6. **`05-data-state-memory.md`**: SQLite (`tarka.db`) schema, `ConversationPersistence` raw `sqlite3` patterns, `ConversationMemory` sliding window, and `EventBus` state retention.
7. **`06-integration-architecture.md`**: `IntegrationClient`, `IntegrationProvider`, `RetryPolicy` (exponential backoff), and `TimeoutPolicy` (`asyncio.wait_for`).
8. **`07-provider-contracts.md`**: `BaseLLMProvider` & `OllamaLLMProvider` (`/api/chat` NDJSON streaming), `OllamaEmbeddingProvider` (`/api/embeddings`), and external network topology.
9. **`08-frontend-architecture.md`**: React 19 / Vite 7 SPA state model, state-driven view routing, and dual SSE + WebSocket telemetry consumption.
10. **`09-observability-operations.md`**: Logger hierarchy, 16 `ExecutionEventType` schemas, test suite fragmentation, and Render/Vercel deployment topology.
11. **`10-discrepancy-register.md`**: Master ledger of **20 verified architectural discrepancies (`D-001` to `D-020`)** between docs, configs, and live code.
12. **`11-security-analysis.md`**: Auth boundaries, CORS posture, `FilesystemTool` sandbox bypass analysis, and dynamic plugin loading risks.
13. **`12-performance-analysis.md`**: Latency profile across DAG waves, SQLite I/O bottlenecks, connection pooling math, and memory growth vectors.
14. **`13-technical-debt.md`**: Prioritized remediation roadmap (`TD-01` to `TD-12`) categorized from `P0` to `P3`.
15. **`14-mcp-readiness-assessment.md`**: Architectural blueprint mapping MCP Tools, Resources, and Transports (`stdio`/`SSE`) into Tarka’s Layer 6 Plugin SDK.
16. **`FINAL-ARCHITECTURE-REPORT.md`**: Master synthesis document uniting all 15 investigations.

### B. Editable Architecture Diagrams (`docs/architecture/diagrams/`)
* `application-flow.md` (Request lifecycle & entrypoints)
* `intelligence-pipeline.md` (Active regex path vs. dormant LLM planner path)
* `runtime-execution.md` (DAG scheduler waves, `SharedContext` cloning, plugin bridge)
* `data-memory-flow.md` (SQLite persistence, sliding window, context namespaces)
* `provider-networking.md` (`IntegrationClient` retry/timeout pipeline & `httpx` pool)
* `frontend-observability.md` (React hooks, SSE `__EXECUTION_EVENT__` multiplexing, WS bus)
* `system-overview.md` (Full-stack 6-layer architecture map)
* `mcp-integration-target.md` (Target state for `MCPClientPlugin` and `MCPToolAdapter`)

### C. Sprint Governance Archive (`docs/sprints/t-mcp-00-architecture-discovery/`)
* Updated `docs/sprints/README.md` index and created the 10-document governance suite (`README.md`, `EXECUTIVE_SUMMARY.md`, `OBJECTIVES.md`, `PRE_SPRINT_STATE.md`, `IMPLEMENTATION.md`, `ARCHITECTURE_VALIDATION.md`, `DEFINITION_OF_DONE.md`, `DELIVERABLES.md`, `ENGINEERING_SIGNIFICANCE.md`, `SPRINT_REPORT.md`).

---

## 3. How We Executed It (Methodology & Forensic Rigor)

1. **Strict Epistemic Tagging**: Every claim across all 35 documents was tagged with explicit verification markers:
   * `VERIFIED`: Confirmed directly by reading source code and cross-checking imports/call sites.
   * `DOCUMENTED`: Stated in existing `.md` files or comments.
   * `INFERRED`: Logically deduced from runtime behavior or config structure.
   * `UNKNOWN`: Unverifiable from static repository inspection (e.g., external production secrets).
2. **Import-Graph Call Tracing**: We did not assume a file was active just because it existed in `backend/`. We traced execution starting strictly from `backend/main.py` $\rightarrow$ `api/routes/chat.py` $\rightarrow$ `AgentService` and `frontend/src/main.tsx` $\rightarrow$ `App.tsx`. Any module not reachable from `main.py` was flagged as dormant.
3. **Atomic Git Discipline**: Every discovery document and diagram was staged explicitly by file path and committed individually (`2bd9beb` through `404af57`) so the git log serves as an auditable trail of discovery.

---

## 4. What We Uncovered: Raw Codebase Problems & Split-Brain Architecture

Our inspection exposed **20 verified discrepancies (`D-001` through `D-020`)** and several critical architectural split-brains that were hidden beneath the surface of the codebase.

### Problem A: The Intelligence Split-Brain (Two Disconnected Planners — `D-010`)
* **What We Found**: The repository contains two completely separate planning subsystems:
  1. `backend/agent/planner/planner.py` (`Planner`): A synchronous, hardcoded **regex/keyword matching engine** (`_needs_weather`, `_needs_calculation`, `_needs_datetime`, `_needs_filesystem`).
  2. `backend/planner/intelligent_planner.py` (`IntelligentPlanner`), `goal_decomposer.py`, and `intent_classifier.py`: An asynchronous **LLM-backed JSON DAG planner** with fallback heuristics and unit tests (`backend/planner/tests/`).
* **The Reality**: `AgentService` (`backend/agent/services/agent.py`) exclusively imports and instantiates the regex `Planner`. `IntelligentPlanner` is **100% dead code** in production.
* **Why This Matters for MCP**: If we attach an MCP server exposing 20 dynamic tools tomorrow, the live regex `Planner` will never invoke a single one of them because it only checks hardcoded regex patterns for the 4 built-in capabilities.

### Problem B: The Capability Split-Brain (Two Disconnected Tool Registries — `D-007`)
* **What We Found**:
  1. `backend/agent/tools/registry.py`: The live `ToolRegistry` singleton used by `AgentRuntime` and `PluginBootstrap`, storing executable `BaseTool` instances.
  2. `backend/tools/tool_registry.py`: A dormant `ToolRegistry` class storing `ToolMetadata` objects, which is imported only by the dormant `IntelligentPlanner`. Worse, its ` register_default_tools()` method registers three tools—**`clipboard`**, **`password_generator`**, and **`system_info`**—that **do not exist anywhere in the codebase**.
* **Why This Matters**: Any developer wiring the LLM planner into the runtime without reconciling these two registries will trigger immediate runtime `KeyError` / tool-not-found failures.

### Problem C: Dual Telemetry Transports & In-Band SSE Smuggling (`D-003`)
* **What We Found**: When `POST /api/chat/stream` executes, `AgentService.stream_chat()` multiplexes execution telemetry inside the text stream by yielding strings prefixed with `__EXECUTION_EVENT__{json}\n` alongside raw LLM tokens. Simultaneously, `EventBus.publish()` broadcasts the exact same `ExecutionEvent` objects over the `/api/ws/runtime` WebSocket (`runtime_ws.py`).
* **The Reality**: The frontend (`api.ts` and `useRuntimeEvents.ts`) maintains parsers for both channels simultaneously. While functional, smuggling JSON control frames inside a raw text stream via magic string prefixes (`__EXECUTION_EVENT__`) is brittle if an LLM ever outputs that token sequence or if chunks split across network MTU boundaries.

### Problem D: SQLite Persistence Bottlenecks & Data Loss Risks (`D-011`, `D-012`, `D-013`, `D-018`)
* **What We Found**:
  1. **Full-Table Scans on Every Turn (`D-011`)**: `ConversationPersistence.load_history()` runs `SELECT role, content, timestamp FROM messages WHERE conversation_id = ? ORDER BY id ASC` **without a `LIMIT` clause**. It pulls the entire conversation history into Python memory, only for `ConversationMemory.add_message()` to slice it down to `max_messages = 20`.
  2. **Redundant DDL Execution (`D-013`)**: `ConversationPersistence` calls `init_db()` (which opens a separate connection and runs `CREATE TABLE IF NOT EXISTS` twice) at the start of `create_conversation()`, `save_message()`, `load_history()`, `get_conversations()`, and `delete_conversation()`. Every chat turn triggers multiple unnecessary DDL transactions.
  3. **No WAL Mode or Busy Timeout (`D-012`)**: `backend/core/database.py` opens raw `sqlite3.connect()` connections in default rollback journal mode without `PRAGMA journal_mode=WAL;` or `PRAGMA busy_timeout`. Concurrent DAG waves or simultaneous requests risk `sqlite3.OperationalError: database is locked`.
  4. **Ephemeral Cloud Disk (`D-018`)**: `render.yaml` deploys the backend on Render's `free` plan without a persistent disk mount. Every container spin-down wipes `tarka.db`.

### Problem E: Unbounded In-Memory State & Security Gaps (`D-004`, `D-014`)
* **Unbounded Event History (`D-014`)**: `EventBus._history` (`backend/agent/runtime/event_bus.py`) appends every `ExecutionEvent` emitted since process boot into a standard Python `list` with no eviction or cap—a guaranteed memory leak in long-running instances.
* **Weak Path Traversal Guard (`11-security-analysis.md`)**: `FilesystemTool` (`backend/agent/tools/filesystem.py`) checks `if ".." in path:` on the raw string before joining it to `./sandbox`. It does not use `Path.resolve().is_relative_to(sandbox_root)`, leaving symlink and OS-specific path normalization edge cases open.
* **Zero Auth & Open CORS**: All REST/WebSocket routes are unauthenticated, and `CORSMiddleware` is configured with `allow_origins=["*"]` alongside `allow_credentials=True`.

---

## 5. Operational Problems Faced During Execution & How We Mitigated Them

Beyond what we found in the code, we hit three operational obstacles during the execution of the sprint itself:

### 1. Dirty Working Tree & Root Virtual Environment Pollution
* **The Problem**: At Phase 0 baseline inspection, the working tree was not clean. `README.md` had an uncommitted modification by the repo owner (`https://raghav.live`), and the root directory contained a full, untracked Windows Python virtual environment (`Include/`, `Lib/`, `Scripts/`, `pyvenv.cfg`) alongside `.venv/` that was not covered by `.gitignore`.
* **How We Mitigated It**:
  * We immediately created the dedicated branch `investigation/t-mcp-00-architecture-discovery` without touching `main`.
  * We isolated and committed the owner's `README.md` change first (`8f1fccd`) so it was permanently preserved.
  * We banned broad staging commands (`git add .` / `git add -A`) for the entirety of the sprint, staging every single file explicitly by path (`git add docs/architecture/...`) so zero virtual environment binaries leaked into git history.

### 2. PowerShell Parser Hangs & Terminal Escape Corruptions
* **The Problem**: Because all file inspection and markdown generation had to run through Windows PowerShell blocks:
  * Early scripts that included `Read-Host` caused multi-line terminal pastes to swallow subsequent commands into stdin.
  * Markdown files containing code blocks (triple backticks ```` ``` ````) and `$variable` syntax inside double-quoted PowerShell strings triggered string interpolation and unclosed quote continuation prompts (`>>`).
  * At one point during Phase 7 (`Block 47`), a terminal cursor escape sequence (`[C`) pasted onto the start of a command line, throwing a PowerShell `ParserError` (`Missing ] at end of attribute or type literal`).
* **How We Mitigated It**:
  * Eliminated all interactive prompts (`Read-Host`) from every command block.
  * Standardized all markdown generation on **single-quoted literal PowerShell here-strings (`@' ... '@`)** piped to `Set-Content -Encoding UTF8`. Inside `@' ... '@`, PowerShell performs zero variable expansion or backtick escaping, allowing complex Mermaid diagrams and code blocks to be written cleanly in a single pass.

### 3. Terminal Buffer Truncation on Large Python Modules
* **The Problem**: When inspecting multi-hundred-line files (`backend/agent/runtime/runtime.py`, `backend/runtime/execution/scheduler.py`, `backend/plugins/weather/service.py`) in combined console dumps, the terminal buffer truncated the bottom of the output.
* **How We Mitigated It**: Rather than guessing or inferring the truncated lines (which would violate our `VERIFIED` evidence standard), we immediately paused and issued targeted follow-up inspection blocks (`Blocks 14b, 17, 30`) to read the exact remaining lines before authoring the corresponding architecture documents.

---

## 6. How Our Mitigations Set Up the MCP Implementation (`T-MCP-01+`)

Instead of bolting MCP directly onto `AgentService` or modifying the DAG scheduler, our discovery in `14-mcp-readiness-assessment.md` established a clean, non-invasive integration architecture:

1. **Bridge MCP via Layer 6 (`PluginManager` & `PluginAdapter`)**:
   * Tarka already has an asynchronous plugin lifecycle (`initialize` $\rightarrow$ `start` $\rightarrow$ `stop` $\rightarrow$ `health_check`) and a `PluginAdapter(BaseTool)` that bridges async plugins into the synchronous `ToolRegistry` and `ExecutionScheduler`.
   * By implementing `MCPClientPlugin(BasePlugin)` to manage the MCP session (`stdio` or `SSE`) and wrapping each discovered MCP tool via `MCPToolAdapter(BaseTool)`, **zero lines of code need to change in `ExecutionScheduler` or `PlanExecutor`**.
2. **Preserve DAG Isolation via `SharedContext`**:
   * `ExecutionScheduler._execute_wave()` already clones `SharedContext` per parallel branch and merges results deterministically. We only need to add `Namespace.MCP = "mcp"` to `backend/runtime/context/namespaces.py` to store MCP resource URIs and session metadata safely across parallel tool calls.
3. **Execute the Pre-MCP Remediation Sequence First**:
   * Before writing MCP transport code, we have a clear, surgical checklist (`13-technical-debt.md`):
     1. Reconcile `IntelligentPlanner` (`backend/planner/`) with the live `backend/agent/tools/registry.py` so the LLM can dynamically select MCP tools by schema.
     2. Enable SQLite WAL mode (`PRAGMA journal_mode=WAL`), remove per-query `init_db()` calls, and add `LIMIT 20` to `ConversationPersistence.load_history()`.
     3. Replace `EventBus._history: List[ExecutionEvent]` with `collections.deque(maxlen=1000)`.
     4. Harden `FilesystemTool` path validation with `Path.resolve().is_relative_to()`.

---