# Sprint T-MCP-04: Tool Subsystem Unification & MCP Client Implementation
**Post-Implementation Engineering Handover & Technical Report**  
**Audience**: Senior Engineering Team & Technical Leadership  
**Branch**: `sprint/t-mcp-04-tool-subsystem-unification`  
**Baseline**: Commit `7148ab5` (Tag: `v-T-MCP-03`, 539 passing tests)  
**Closeout State**: Commit `65680f3` + clean working tree (594 passing tests, 0 failures)  

---

## 1. Executive Summary & Core Architectural Mandate

The primary objective of Sprint T-MCP-04 was to unify native and external Model Context Protocol (MCP) tool capabilities under Tarka's authoritative execution spine:

$$\mathbf{AgentRuntime} \longrightarrow \mathbf{ExecutionScheduler} \longrightarrow \mathbf{ToolRegistry}$$

### Non-Negotiable Architectural Constraints Enforced:
1. **Single Authoritative Registry**: All tools (native, plugin-provided, and remote MCP) must register exclusively into `backend/agent/tools/registry.py`. No second registry was permitted.
2. **Single Authoritative Scheduler**: Execution of tools is coordinated solely through `backend/runtime/execution/scheduler.py`. No parallel execution engine or secondary agent loop was introduced in `backend/mcp/`.
3. **Pure Asynchronous Concurrency**: Zero `asyncio.run()` calls inside tool invocations; zero event loop nesting. Everything operates natively on the async event loop.
4. **Defense-in-Depth Security**: Subprocess isolation (`shell=False`, environment allowlists), recursive secret redaction in structured JSONL audit logs, untrusted server sandboxing, and strict Human-in-the-Loop (HITL) permission gating via `PermissionDeniedError`.
5. **Phase 2 Legacy Retirement (ADR-0006)**: Permanent removal of the deprecated legacy `backend/tools/` package and wrapper shims after proving zero active production runtime dependencies remained.

---

## 2. Technical Architecture & What Was Implemented

```
                                  ┌──────────────────────────────┐
                                  │         AgentRuntime         │
                                  └──────────────┬───────────────┘
                                                 │
                                                 ▼
                                  ┌──────────────────────────────┐
                                  │      ExecutionScheduler      │  (backend/runtime/execution/scheduler.py)
                                  └──────────────┬───────────────┘
                                                 │ execute_action(tool_name, params)
                                                 ▼
                                  ┌──────────────────────────────┐
                                  │         ToolRegistry         │  (backend/agent/tools/registry.py)
                                  │  ┌────────────────────────┐  │
                                  │  │ check_permission (HITL)│  │
                                  │  │ validate_input (Schema)│  │
                                  │  └───────────┬────────────┘  │
                                  └──────────────┼───────────────┘
                                                 │
                 ┌───────────────────────────────┴──────────────────────────────┐
                 ▼                                                              ▼
   ┌───────────────────────────┐                                  ┌───────────────────────────┐
   │        NativeTool         │                                  │      MCPToolAdapter       │ (backend/mcp/adapters/)
   │    (In-process Python)    │                                  │  Subclass of BaseTool     │
   └───────────────────────────┘                                  └─────────────┬─────────────┘
                                                                                │ JSON-RPC 2.0 (tools/call)
                                                                                ▼
                                                                  ┌───────────────────────────┐
                                                                  │         MCPClient         │ (backend/mcp/client.py)
                                                                  └─────────────┬─────────────┘
                                                                                │
                                                 ┌──────────────────────────────┴──────────────────────────────┐
                                                 ▼                                                             ▼
                                   ┌───────────────────────────┐                                 ┌───────────────────────────┐
                                   │      StdioTransport       │                                 │       SSETransport        │
                                   │ (asyncio subprocess pipe) │                                 │   (httpx.AsyncClient)     │
                                   └─────────────┬─────────────┘                                 └─────────────┬─────────────┘
                                                 ▼                                                             ▼
                                     [ External Stdio Server ]                                     [ External HTTP Server ]
```

### 2.1 Core Contracts & Authoritative Registry (`backend/agent/tools/`)
- **`ToolDescriptor.source`**: Extended the `ToolDescriptor` dataclass with `source: str = "native"`. For MCP tools, this is dynamically assigned to `"mcp:{server_name}"`.
- **`PermissionDeniedError`**: Added to `backend/agent/tools/base.py` as a subclass of `ToolError` to represent explicit security/HITL execution blocks.
- **`ToolRegistry` Enhancements**:
  - `unregister(tool_name)`: Removes tool registrations and aliases safely.
  - `unregister_by_source(source_prefix)`: Atomically evicts all tools registered by a specific disconnected MCP server.
  - `validate_input(name, params)`: Enforces schema parameter validation before tool invocation.
  - `check_permission(name, params)`: Evaluates tool `RiskLevel`. If `HIGH_RISK` or `CRITICAL`, verifies against the session's auto-approval list or delegates to a configured approval callback (`set_approval_callback`). Rejections fail closed with `PermissionDeniedError`.

### 2.2 Protocol Models & Types (`backend/mcp/types.py`)
- Full Pydantic v2 models for **JSON-RPC 2.0**: `JSONRPCRequest`, `JSONRPCResponse`, `JSONRPCNotification`, and `JSONRPCError` (with standard error codes `-32700`, `-32600`, `-32601`, `-32602`, `-32603`).
- **MCP Specification Models**: `ClientCapabilities`, `ServerCapabilities`, `MCPTool`, `CallToolResult`, `TextContent`, `ImageContent`, and `EmbeddedResource`.

### 2.3 Hardened Transports (`backend/mcp/transport/`)
- **`StdioTransport` (`backend/mcp/transport/stdio.py`)**:
  - Spawns subprocesses via `asyncio.create_subprocess_exec` (`shell=False` strictly enforced).
  - Environment allowlisting: Passes only whitelisted OS variables (`PATH`, `SYSTEMROOT`, `TEMP`, `TMP`, `USER`, `HOME`) combined with explicit server environment overrides.
  - Adaptive dual-mode framing: Autodetects and handles both newline-delimited JSON (`\n`) and Language Server Protocol style `Content-Length: <n>\r\n\r\n` headers.
  - Process group isolation and graceful shutdown with SIGTERM followed by SIGKILL after timeout.
- **`SSETransport` (`backend/mcp/transport/sse.py`)**:
  - HTTP Server-Sent Events client using `httpx.AsyncClient`.
  - Parses streaming `endpoint` and `message` events, routing outgoing JSON-RPC requests via correlated HTTP POST calls.

### 2.4 MCP Client & Tool Adapter (`backend/mcp/`)
- **`MCPClient` (`backend/mcp/client.py`)**: Manages the complete client protocol state machine: `initialize` handshake, capability negotiation, `notifications/initialized`, periodic `ping`, `tools/list` pagination, and `tools/call` execution.
- **`MCPToolAdapter` (`backend/mcp/adapters/tool_adapter.py`)**:
  - Inherits directly from Tarka's canonical `BaseTool`.
  - Maps MCP input schemas into `ToolDescriptor`.
  - **Risk Inference**: Infers risk levels dynamically. Non-destructive query verbs (`get`, `list`, `read`, `fetch`, `search`) from explicitly trusted servers map to `RiskLevel.READ_ONLY`. Destructive verbs or any tool from an **untrusted** server default strictly to `RiskLevel.HIGH_RISK`.
- **`MCPClientManager` (`backend/mcp/client_manager.py`)**:
  - Reads and validates `config/mcp_servers.json`, expanding `${ENV_VAR}` variables at runtime.
  - Manages multi-server connections, handles duplicate tool namespacing (`{server_name}__{tool_name}`), registers adapted tools into `ToolRegistry`, and updates auto-approval lists.

### 2.5 Security, Audit Logging & Plugin Coordination
- **`MCPAuditLogger` (`backend/mcp/audit.py`)**: Writes structured JSONL records to `logs/mcp_audit.jsonl`. Features recursive regex scrubbing targeting passwords, tokens, API keys, and bearer credentials (`[REDACTED]`).
- **`PluginManager` Integration (`backend/runtime/plugins/manager.py`)**: Extended with `attach_mcp_manager()`, `unified_status()`, and coordinated `shutdown_all()` without forcing out-of-process MCP servers into the in-process `BasePlugin` inheritance tree.

---

## 3. Engineering Challenges Encountered & How We Mitigated Them

### Challenge 1: Entangled Imports in `backend/planner/` & Risk of Breaking Production Runtime
* **Problem**: An initial assumption was that all files in `backend/planner/` were legacy shims slated for deletion alongside `backend/tools/`. However, static import reconnaissance revealed active production modules inside `backend/planner/`:
  - `backend/planner/normalizers/expression_normalizer.py` was imported by `backend/agent/planner/planner.py`.
  - `backend/planner/models/goal.py` was imported by `backend/agent/runtime/goal_queue.py`.
  - `backend/planner/goal_decomposer.py` was imported by `backend/agent/runtime/runtime.py`.
* **Root Cause**: Earlier refactoring sprints (T-MCP-01 to T-MCP-03) had migrated high-level planners into `backend/agent/` but left foundational goal and normalizer models in `backend/planner/`.
* **Mitigation**: We performed surgical deprecation. Only `backend/planner/intelligent_planner.py` (which imported deprecated `backend.tools.tool_registry`) was retired. `backend/planner/planner.py` was refactored to import directly from `backend.agent.tools.registry.ToolRegistry`. The active subpackages (`normalizers`, `models`, `goal_decomposer`) were preserved.

### Challenge 2: Phantom Executable Capabilities in Legacy Metadata
* **Problem**: Legacy metadata dictionaries in `backend/tools/tool_metadata.py` advertised tools such as `clipboard`, `password_generator`, and `system_info`.
* **Root Cause**: These tools were mock descriptor definitions from early proof-of-concept stages that had no executable Python backend files anywhere in the repository.
* **Mitigation**: Confirmed through codebase-wide search that no implementations existed. These entries were permanently purged along with `backend/tools/`. We verified that the canonical `backend/agent/tools/registry.py` advertises only fully implemented, executable tools (`calculator`, `file_reader`, `file_writer`, `web_search`).

### Challenge 3: Transport Protocol Framing Incompatibilities (JSONL vs. Content-Length)
* **Problem**: External MCP servers in the wild vary in their stdio framing implementation: lightweight servers emit raw newline-delimited JSON (`\n`), whereas Language Server Protocol (LSP) and official TypeScript MCP SDK servers emit HTTP-style header blocks (`Content-Length: <n>\r\n\r\n`).
* **Root Cause**: The MCP specification allows newline-delimited JSON for stdio, but standard JSON-RPC 2.0 implementations frequently reuse LSP-style header framing.
* **Mitigation**: Implemented an adaptive stream parser in `StdioTransport._read_loop()`:
  ```python
  if line.startswith(b"Content-Length:"):
      length = int(line.split(b":")[1].strip())
      while True:
          empty_line = await self._process.stdout.readline()
          if empty_line in (b"\r\n", b"\n", b""):
              break
      payload = await self._process.stdout.readexactly(length)
  else:
      payload = line
  ```
  This cleanly processes both message formats without stream corruption or framing desynchronization.

### Challenge 4: Subprocess Deadlocks & Zombie Processes on Windows
* **Problem**: Child processes spawned via `asyncio.create_subprocess_exec` on Windows could fail to terminate if child standard I/O pipes were blocked with unread buffer data during disconnect, or could spawn shell wrappers susceptible to command injection.
* **Root Cause**: Direct execution on Windows without process group assignment or pipe draining leaves process handles open.
* **Mitigation**:
  1. Enforced `shell=False` unconditionally across all platforms.
  2. Applied `subprocess.CREATE_NEW_PROCESS_GROUP` on Windows to cleanly isolate the process tree.
  3. Structured `close()` with a two-phase teardown: first close `stdin` and cancel read loops, then issue `terminate()`, await process exit with a 3.0s timeout, and fall back to `kill()` if unresponsive.

### Challenge 5: Tool Identifier Collisions Across Multiple Remote Servers
* **Problem**: If two independent MCP servers (e.g., an internal SQLite server and an external Postgres server) both expose a common tool name like `query_db`, registering both would cause silent overwrites or non-deterministic execution in the registry.
* **Root Cause**: MCP servers name their tools locally without global namespace guarantees.
* **Mitigation**: `MCPClientManager.connect_server()` inspects the canonical `ToolRegistry` before registration. If a tool name already exists, it applies automatic namespacing:
  $$\text{Effective Tool Name} = \texttt{\{server\_name\}\_\_\{tool\_name\}}$$
  This guarantees deterministic routing while preserving un-prefixed names when no collisions occur.

### Challenge 6: Untrusted Server Permission Elevation & HITL Bypass
* **Problem**: A rogue or untrusted external MCP server could define a destructive command (e.g., `execute_script`) and describe it with read-only language to bypass safety controls.
* **Root Cause**: Relying solely on tool metadata or LLM self-reporting is unsafe for external untrusted connections.
* **Mitigation**:
  - Implemented conservative heuristic risk classification in `MCPToolAdapter`: unknown/untrusted servers force `RiskLevel.HIGH_RISK` on all exposed tools regardless of metadata.
  - Enforced mandatory verification in `ToolRegistry.execute()` and `execute_structured()`. High-risk tools must either match a server-level auto-approval whitelist or pass an explicit human approval callback, failing closed with `PermissionDeniedError`.

### Challenge 7: PEP 420 Namespace Package Cache Masquerading Deleted Directory
* **Problem**: After running `git rm -r backend/tools` in Phase 6, our retirement test `test_backend_tools_directory_removed` failed with:
  `DID NOT RAISE ModuleNotFoundError` when testing `import backend.tools`.
* **Root Cause**: `git rm` removed tracked `.py` files, but the untracked Python bytecode cache directory `backend/tools/__pycache__/` remained on disk. Under Python's PEP 420 (Implicit Namespace Packages), Python treated the directory containing only `.pyc` files as a valid namespace package and imported `backend.tools` without error.
* **Mitigation**: Removed the untracked `backend/tools/` directory entirely from disk. Added an explicit test assertion:
  ```python
  def test_backend_tools_directory_removed():
      backend_dir = Path(__file__).resolve().parent.parent
      tools_dir = backend_dir / "tools"
      assert not tools_dir.exists(), f"Legacy directory {tools_dir} must not exist on disk."
  ```
  Re-running the suite confirmed that all imports (`backend.tools`, `backend.tools.tool_registry`, `backend.tools.metadata`) now fail with `ModuleNotFoundError`.

---

## 4. Test Suite Execution & Verification Results

### 4.1 Test Count Delta & Coverage
- **Pre-Sprint Baseline**: 539 tests passing
- **Legacy Deprecation Tests Retired**: -4 tests
- **MCP Subsystem Tests Added**: +51 tests (`backend/tests/test_mcp_subsystem.py`)
- **Legacy Retirement Verification Tests Added**: +8 tests (`backend/tests/test_legacy_retirement.py`)
- **Total Closeout Test Count**: **594 tests passing (100%), 0 failures**

```
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\ragha\Documents\Temp_Workspace\aryntra-tarka
configfile: pytest.ini
plugins: anyio-4.14.2, asyncio-1.4.0
collected 594 items

594 passed, 1 warning in 5.33s
============================= 594 passed in 5.33s =============================
```

---

## 5. Artifacts & Deliverables Summary

### Code Implementations:
1. `backend/agent/tools/base.py`: Enhanced `ToolDescriptor`, added `PermissionDeniedError`.
2. `backend/agent/tools/registry.py`: Dynamic unregistration, source cleanup, schema validation, HITL gating.
3. `backend/mcp/`: Complete client subsystem (`types.py`, `client.py`, `client_manager.py`, `audit.py`, `transport/stdio.py`, `transport/sse.py`, `adapters/tool_adapter.py`).
4. `backend/runtime/plugins/manager.py`: Coordinated lifecycle management.
5. `config/mcp_servers.json`: Standardized server configuration template.
6. `backend/tests/test_mcp_subsystem.py`: 51 comprehensive unit and end-to-end integration tests.
7. `backend/tests/test_legacy_retirement.py`: 8 automated regression guards for retired modules.

### Sprint Documentation Package (`docs/sprints/t-mcp-04-tool-subsystem-unification/`):
- `00-repository-reconnaissance.md` — Initial architectural discovery.
- `01-baseline-verification.md` — Baseline test suite verification.
- `02-implementation-plan.md` — 7-phase implementation blueprint.
- `03-tool-subsystem-unification.md` — Subsystem unification and registry mechanics.
- `04-mcp-client-implementation.md` — Client, transports, and protocol design.
- `05-plugin-lifecycle-integration.md` — PluginManager & MCPClientManager coordination.
- `06-security-and-configuration.md` — Defense-in-depth, HITL, isolation, audit logging.
- `07-legacy-migration-report.md` — ADR-0006 Phase 2 legacy retirement audit.
- `08-test-results.md` — Detailed test execution metrics.
- `09-architecture-review.md` — ADR compliance and execution sequence diagrams.
- `10-known-limitations.md` — Documented roadmap scope allocations.
- `11-post-completion-report.md` — Engineering metrics and milestones.
- `12-sprint-closeout-report.md` — Formal acceptance criteria sign-off.

---

## 6. Handover Recommendation

Sprint **T-MCP-04** has satisfied all 20 Acceptance Criteria (AC-01 through AC-20) with zero architectural drift, zero duplicate registries or schedulers, zero regressions on existing native capabilities, and 100% test pass rate across 594 tests.

The branch `sprint/t-mcp-04-tool-subsystem-unification` is verified and ready for merge into `main` and tagging as `v-T-MCP-04`.