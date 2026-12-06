# ADR-0004: Plugin System Alignment with MCP Interface Standards

## Status
ACCEPTED

## Date
2025-02-15

## Context
The repository currently contains a plugin architecture in `backend/plugins/` featuring `BasePlugin`, `PluginManager`, and `PluginAdapter`. With the introduction of the Model Context Protocol (MCP), we must define the precise relationship between native plugins (Python modules loaded in-process) and MCP servers (external processes communicating via JSON-RPC).

## Considered Options

### Option A: Deprecate and Remove Native Plugins in Favor of MCP Only
Force all third-party integrations to be written as external MCP servers.
* **Drawbacks:** High overhead for lightweight in-process extensions, helper utilities, or performance-critical extensions.

### Option B: Keep Plugins and MCP as Disjoint, Competing Systems
Maintain two separate management layers: `PluginManager` for native plugins and `MCPManager` for MCP servers, exposing separate APIs to the frontend and runtime.
* **Drawbacks:** Confuses users, fragments developer documentation, and duplicates lifecycle management UI.

### Option C: Unified Plugin Architecture with MCP as First-Class Plugin Provider (Accepted)
Standardize the plugin concept such that an extension in Aryntra Tarka is either:
* **Native In-Process Plugin:** Inherits from `BasePlugin`, runs in-process, yields native `BaseTool` instances.
* **MCP Server Plugin:** Configured via manifest / config file, managed by `MCPClientManager`, yields `MCPToolAdapter` instances conforming to `BaseTool`.

`PluginManager` acts as the overarching coordinator, delegating MCP server configs to `MCPClientManager` while managing native Python plugin discovery.

## Decision
We adopt **Option C: Unified Plugin Architecture with MCP as First-Class Plugin Provider**.

### Architectural Standards

#### Manifest Specification (`plugin.json` / `mcp_servers.json`)
Standard configuration format supporting both native Python entry points and MCP `stdio`/`SSE` server definitions:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "C:\\Users\\ragha\\Documents"],
      "env": {},
      "disabled": false,
      "autoApprove": []
    }
  }
}

```

#### Tool Uniformity

All tools from both native plugins and MCP servers implement the unified `BaseTool` contract (standardized in `ADR-0002`).

#### Health & Status Reporting

Both native plugins and MCP client sessions expose unified health status dictionaries:

* `status`: `HEALTHY` | `CONNECTING` | `DEGRADED` | `FAILED` | `STOPPED`

## Consequences

### Positive

* **Clear Developer Taxonomy:** Developers can write fast in-process plugins or cross-language MCP servers.
* **Ecosystem Compatibility:** Compatible with official ecosystem MCP servers (Node, Python, Go, Rust) with zero code modifications to the servers.

### Negative

* Requires maintaining subprocess supervision logic (process restarts, zombie prevention) for `stdio` MCP servers.

## Compliance & Verification

* `PluginManager` tests must verify successful registration and discovery of both native plugins and mock MCP server tools.

```