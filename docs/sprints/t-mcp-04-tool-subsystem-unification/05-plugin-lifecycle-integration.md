# Plugin Lifecycle Integration Report

**Sprint**: T-MCP-04: Tool Subsystem Unification & MCP Client Implementation  
**Status**: Completed  
**Author**: Aryntra Tarka Development Team  
**Date**: December 2026  
**Reference ADRs**: ADR-0007, ADR-0008  

---

## 1. Executive Summary

Sprint T-MCP-04 established clean lifecycle coordination between the existing plugin subsystem (`backend/runtime/plugins/manager.py`) and the new external MCP client subsystem (`backend/mcp/client_manager.py`).

Per architecture requirements, MCP servers are **not** forced into the local `BasePlugin` inheritance hierarchy. Local plugins represent in-process Python extensions with custom lifecycle hooks, whereas MCP servers represent external out-of-process services communicating over JSON-RPC 2.0. Instead, `PluginManager` acts as an optional orchestration coordinator that monitors, reports unified status, and triggers graceful shutdown across both native plugins and connected MCP servers.

---

## 2. Integration Architecture

```text
                   ┌─────────────────────────────────────────┐
                   │              PluginManager              │
                   │   (backend/runtime/plugins/manager.py)  │
                   └──────────────┬──────────────────┬───────┘
                                  │                  │
            ┌─────────────────────┘                  └──────────────────┐
            ▼                                                           ▼
┌───────────────────────────────┐ ┌───────────────────────────────────┐
│     Native Plugin Manager     │ │         MCPClientManager          │
│   (In-Process BasePlugins)    │ │ (External Subprocess / SSE Conns) │
└───────────────┬───────────────┘ └───────────────────┬───────────────┘
                │ registers tools                     │ registers tools
                ▼                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                            ToolRegistry                             │
│                 (backend/agent/tools/registry.py)                   │
└─────────────────────────────────────────────────────────────────────┘

```

---

## 3. Coordinated Lifecycle Methods

1. **Manager Attachment (`attach_mcp_manager(mcp_manager)`)**:
Associates an instance of `MCPClientManager` with the central `PluginManager`.
2. **Unified Status Inspection (`unified_status()`)**:
Returns an aggregated dictionary containing:
* `native_plugins`: Status, version, and tool counts for all loaded in-process plugins.
* `mcp_servers`: Server name, transport type, trust status, and tool counts for all active MCP client connections.
* `total_tools`: Grand total of tools registered across native and external sources.


3. **Graceful Cascading Shutdown (`shutdown_all()`)**:
Sequentially executes graceful shutdown of all native plugins followed by `MCPClientManager.disconnect_all()`, ensuring all child subprocesses, SSE streams, and registry entries are cleanly torn down.

---

## 4. Preservation of Native Plugin Behavior

All pre-existing native plugin tests (`backend/runtime/plugins/tests/`) continue to pass completely unmodified:

* Native plugin discovery, registration, and invocation operate identically to pre-sprint baselines.
* Zero breaking changes were introduced to `BasePlugin`, `PluginContext`, or `PluginManifest`.

---

## 5. Acceptance Criteria Verification

| ID | Criterion | Verification Evidence | Status |
| --- | --- | --- | --- |
| **AC-10** | `PluginManager` integration preserves existing native-plugin behavior | Full plugin test suite passes; unified status and shutdown verified | **PASSED** |

```