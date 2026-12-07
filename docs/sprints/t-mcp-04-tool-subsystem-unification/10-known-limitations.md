# Known Limitations & Deferred Capabilities

**Sprint**: T-MCP-04: Tool Subsystem Unification & MCP Client Implementation  
**Status**: Completed  
**Author**: Aryntra Tarka Development Team  
**Date**: December 2026  

---

## 1. Executive Summary

Sprint T-MCP-04 focused on core tool unification, in-process Python MCP client architecture, and basic stdio/SSE transports. Certain advanced features, peripheral transports, and UI integrations were explicitly scoped for future sprints. This document inventories these known limitations and their planned roadmap allocations.

---

## 2. Inventory of Known Limitations

### 2.1 Transport Capabilities
1. **WebSocket Transport**:
   - *Current State*: The MCP client supports `stdio` subprocesses and HTTP `sse` streaming. Direct WebSocket transport (`ws://` / `wss://`) is not yet implemented.
   - *Mitigation*: The majority of MCP tool servers communicate over `stdio` and `sse`. `BaseTransport` provides an extensible base class for adding `WebSocketTransport` in future sprints.
   - *Target Sprint*: T-MCP-05 or future transport hardening sprint.

2. **mTLS & Client Certificate Authentication for SSE**:
   - *Current State*: `SSETransport` supports standard HTTP authentication headers and TLS encryption via system CA certificates. Custom client-side mTLS certificate bundles are not yet exposed via configuration.
   - *Mitigation*: Sufficient for local and intranet MCP services.
   - *Target Sprint*: T-MCP-06 / Enterprise Security.

### 2.2 Protocol Scope
1. **MCP Prompts & Resources Subsystems**:
   - *Current State*: T-MCP-04 specifically implemented the **Tools** subsystem (`tools/list`, `tools/call`). Protocol support for MCP **Prompts** (`prompts/list`, `prompts/get`) and **Resources** (`resources/list`, `resources/read`) is scaffolded in data models but not yet wired to the prompt/context assembly pipeline.
   - *Target Sprint*: T-MCP-05: MCP Context, Resources, and Dynamic Prompting.

2. **Dynamic Server Reconnection Backoff**:
   - *Current State*: If an external `stdio` subprocess crashes or exits unexpectedly, the client marks the server as disconnected and unregisters its tools. Automatic exponential backoff reconnection is not active.
   - *Mitigation*: `MCPClientManager.connect_server()` can be called programmatically to re-establish the connection.
   - *Target Sprint*: T-MCP-05.

### 2.3 User Experience & Tool Selection
1. **HITL Graphical Confirmation Dialogs**:
   - *Current State*: High-risk approval is enforced at the registry level via programmatic approval callbacks (`ToolRegistry.set_approval_callback()`). In headless/test mode, unapproved high-risk tools raise `PermissionDeniedError`. Interactive graphical / CLI approval prompts will be connected in UI integration sprints.
   - *Target Sprint*: T-MCP-06.

2. **Dynamic LLM Tool Filtering**:
   - *Current State*: All tools registered in `ToolRegistry` are available for planner execution. In deployments with dozens of external MCP servers (100+ tools), context window optimization through vector-indexed dynamic tool retrieval will be beneficial.
   - *Target Sprint*: T-MCP-07: Dynamic Capability Indexing.