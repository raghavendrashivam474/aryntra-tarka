# ADR-0003: Model Context Protocol (MCP) Host Integration Architecture

## Status
ACCEPTED

## Date
2025-02-15

## Context
Aryntra Tarka is evolving into an extensible AI desktop operating system host that connects with Model Context Protocol (MCP) servers (e.g., filesystem, git, memory, terminal, local databases) over standardized transports (`stdio`, `SSE`).

We must establish how MCP capabilities are integrated into the live agent runtime (`backend/agent/runtime.py`), capability registry, and scheduler without breaking existing native tools, violating Guardrail 2 (preserve existing scheduler/plugin infrastructure), or introducing unsustainable runtime complexity.

## Considered Options

### Option A: Complete MCP-Only Host Rewrite
Discard existing `BaseTool`, `PluginManager`, and `ExecutionScheduler`. Rebuild the backend as a pure MCP client where all tools (including native internal utilities) run as external `stdio` subprocesses.
* **Drawbacks:** Violates Guardrail 2; introduces high process overhead and memory consumption for trivial native functions; destroys all 208 existing unit tests.

### Option B: External Microservice Proxy
Run a separate Python/Node microservice that manages MCP server processes and exposes a custom REST/gRPC API to Aryntra Tarka.
* **Drawbacks:** Adds inter-process operational overhead, port management, IPC latency, and dual-daemon failure modes on client desktop installations.

### Option C: Native MCP Host Adapter Layer (Accepted)
Implement an in-process MCP Client subsystem within `backend/mcp/` comprising:
* **`MCPClientManager`:** Manages subprocess lifecycle (`stdio`) and remote sessions (`SSE`).
* **`MCPClient`:** Implements JSON-RPC 2.0 handshake (`initialize`, `ping`), protocol negotiation, and request routing.
* **`MCPToolAdapter`:** Wraps MCP tool descriptors into standard `BaseTool` instances and registers them directly in the authoritative `ToolRegistry`.
* **`MCPResourceAdapter`:** Provides read/subscribe interfaces for MCP resources into the planner context.

Native tools and MCP tools live side-by-side in `ToolRegistry` with identical execution interfaces.

## Decision
We adopt **Option C: Native MCP Host Adapter Layer**.

### Architectural Contract

#### Directory Structure
```text
backend/mcp/
├── __init__.py
├── client.py          # MCP JSON-RPC 2.0 Client implementation
├── manager.py         # MCPClientManager (lifecycle, config, health)
├── transport/
│   ├── base.py        # BaseTransport interface
│   ├── stdio.py       # StdioTransport (subprocess management)
│   └── sse.py         # SSETransport (HTTP/SSE client)
├── adapters/
│   ├── tool.py        # MCPToolAdapter (converts MCP Tool to BaseTool)
│   └── resource.py    # MCPResourceAdapter (reads MCP resources)
└── types.py           # Protocol data models (Pydantic / TypedDict)

```

#### Lifecycle Flow

1. `MCPClientManager.connect_server(config)` spawns transport, conducts JSON-RPC `initialize`, and calls `tools/list`.
2. Each returned MCP tool is wrapped in an `MCPToolAdapter(client, tool_def)` which inherits from `BaseTool`.
3. `ToolRegistry.register_tool(adapter)` makes the MCP tool discoverable by `Planner` and executable by `ExecutionScheduler`.

## Consequences

### Positive

* **Guardrail Compliant:** Retains `AgentRuntime`, `ExecutionScheduler`, and `ToolRegistry` as the execution backbone.
* **Zero-Friction Coexistence:** Native tools and MCP tools share a single unified registry and execution path.
* **Robust Transport Management:** `stdio` subprocesses are supervised directly with heartbeat monitoring and clean shutdown.

### Negative

* Requires robust JSON-RPC 2.0 protocol handling and transport error isolation so that a crashing MCP server subprocess does not bring down the main agent process.

## Compliance & Verification

* Test coverage must verify `MCPClient` against mock `stdio` and `SSE` servers with 100% protocol schema validation.
* Unit tests must validate that `MCPToolAdapter.execute()` routes correctly through `MCPClient.call_tool()` and translates errors into structured `ToolResult` envelopes.

```