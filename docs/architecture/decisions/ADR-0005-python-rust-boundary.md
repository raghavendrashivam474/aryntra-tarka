# ADR-0005: Python/Rust Boundary and DevBridge Role in MCP Architecture

## Status
ACCEPTED

## Date
2025-02-15

## Context
Aryntra Tarka contains both a Python backend (`backend/`) and a Rust native bridge crate (`devbridge/`). As we introduce Model Context Protocol (MCP) host capabilities, we must define where MCP protocol handling, transport management, and native system bindings reside, preventing architectural coupling, compilation fragility, or platform portability issues.

## Considered Options

### Option A: Implement MCP Host Layer in Rust (`devbridge`)
- Implement all JSON-RPC 2.0 client protocols, stdio process supervision, and SSE client networking in Rust inside `devbridge/`, exposing Rust bindings to Python via PyO3 C-extensions.
- **Drawbacks**: Creates tight compile-time coupling between Python and the Rust toolchain; breaks headless Python development; makes debugging MCP server integrations significantly more difficult; requires cross-compilation toolchains for every Python environment.

### Option B: Complete Rust Rewrite of Backend
- Discard Python backend and rewrite all agent logic, planners, tools, and registries in Rust.
- **Drawbacks**: Unnecessary, high-risk total rewrite violating Guardrail 2; throws away existing verified Python test suites and rapid Python AI ecosystem integrations.

### Option C: Python-First MCP Host with Asynchronous IPC to DevBridge (Accepted)
- Implement all MCP client protocol logic, transport handling (`stdio`, `SSE`), tool wrapping, and scheduling purely in Python (`backend/mcp/`).
- Maintain `devbridge` (Rust) as an independent native acceleration and OS integration layer communicating with the Python backend via standardized localhost JSON-RPC/IPC or stdin/stdout JSON streaming.
- Ensure the Python backend remains 100% functional in headless / CLI / container environments without requiring a compiled Rust binary.

## Decision
We adopt **Option C: Python-First MCP Host with Asynchronous IPC to DevBridge**.

### Architectural Standards:
1. **Host Independence**:
   - `backend/` must never import a compiled Rust C-extension directly or require `cargo build` to run unit tests or execute MCP workflows.
2. **DevBridge Capabilities**:
   - When running inside the Tauri desktop shell, DevBridge manages desktop window lifecycle, system tray, native file dialogs, and deep OS monitoring, forwarding requests to the Python agent runtime over IPC.
3. **MCP Tool Placement**:
   - All MCP protocol negotiation, tool discovery (`tools/list`), and execution (`tools/call`) are orchestrated by Python `MCPClientManager`.
   - Native Rust utilities can be exposed as standard MCP servers (e.g. `aryntra-os-mcp`) communicating over stdio if high-performance OS capabilities are needed.

## Consequences

### Positive
- **High Portability**: Python backend runs seamlessly on Windows, macOS, Linux, and headless servers without Rust toolchain prerequisites.
- **Fast Iteration**: Python MCP client code can be modified, tested, and iterated in seconds.
- **Standardized Extension**: Rust capabilities plug into the backend using the exact same MCP stdio protocol as external tools.

### Negative
- Inter-process communication between Rust UI and Python backend adds ~1ms IPC latency (negligible compared to LLM and I/O durations).

## Compliance & Verification
- Unit test suite must continue running cleanly without `cargo` installed.
- Continuous Integration (CI) pipelines must maintain separate verification stages for Python (`pytest`) and Rust (`cargo test`).