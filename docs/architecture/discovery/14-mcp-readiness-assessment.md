# Phase 7D: MCP (Model Context Protocol) Readiness Assessment

## 1. Executive Summary & Assessment Objective

This assessment evaluates the readiness of the Aryntra Tarka architecture for native integration with the Model Context Protocol (MCP). It assesses protocol compatibility across tools, resources, prompts, execution lifecycles, and network transports.

**Readiness Verdict:** HIGH READINESS (Prerequisites Required)

---

## 2. MCP Core Primitives Alignment

### 2.1 MCP Tools $\leftrightarrow$ Tarka Capabilities

* **Current Alignment:**
  * `BaseTool` (`backend/agent/tools/base.py`) and `PluginBase` (`backend/runtime/plugins/base.py`) already expose `name`, `description`, `input_schema`, `output_schema`, and `async execute(input_data)`.
  * JSON schema definitions in `PluginBase` align directly with the MCP Tool specification (`inputSchema` using JSON Schema objects).
* **Required Transformation:**
  * Map `BaseTool` / `PluginBase` instances to MCP `types.Tool(name, description, inputSchema)`.
  * Wrap MCP tool invocations through `PluginAdapter` / `ToolRegistry.execute_structured()`.

### 2.2 MCP Resources $\leftrightarrow$ Tarka Data & Context

* **Current Alignment:**
  * `SharedContext` (`backend/runtime/context/shared_context.py`) maintains namespaced entities (`location.*`, `weather.*`, `tool.*`).
  * `ConversationPersistence` maintains session message histories.
* **Required Transformation:**
  * Expose persistent session histories as MCP Resources (e.g., `tarka://sessions/{session_id}/messages`).
  * Expose runtime telemetry and event streams as dynamic MCP Resources (e.g., `tarka://runtime/events`).

### 2.3 MCP Prompts $\leftrightarrow$ Tarka Prompt Composition

* **Current Alignment:**
  * `ResponseComposer` (`backend/agent/runtime/response_composer.py`) manages system prompt templates, tool result injection, and numerical integrity rules.
  * `backend/tools/tool_registry.py` provides `to_prompt()` formatting.
* **Required Transformation:**
  * Expose standard system prompts (e.g., Tarka Agent, Tool Reasoning) as MCP Prompts via `prompts/list` and `prompts/get`.

---

## 3. Transport & Protocol Fit

| Transport Mode | Tarka Native Equivalent | MCP Fit & Compatibility |
| :--- | :--- | :--- |
| `stdio` (Standard Input/Output) | CLI / Subprocess execution | Ideal for local desktop agent integrations (e.g., Claude Desktop $\rightarrow$ Tarka MCP Server). |
| HTTP with SSE | `POST /api/chat/stream` | Direct protocol match; MCP Server-Sent Events transport maps natively to FastAPI endpoints. |
| WebSocket | `/api/ws/runtime` | Compatible with real-time bidirectional messaging and telemetry streaming. |

---

## 4. MCP Integration Architecture Target

```text
+-------------------------------------------------------------+
|                      MCP Host / Client                      |
|          (Claude Desktop, Cursor, Custom Agent Host)        |
+------------------------------+------------------------------+
                               |
                               | JSON-RPC 2.0 (stdio / SSE)
                               v
+-------------------------------------------------------------+
|                     Tarka MCP Server Layer                  |
|                                                             |
|   +-------------------+ +------------------+ +----------+   |
|   |   Tools Handler   | | Resource Handler | | Prompts  |   |
|   |   (tools/list,    | | (resources/list, | | (prompts/|   |
|   |    tools/call)    | |  resources/read) | |  list)   |   |
|   +---------+---------+ +--------+---------+ +----+-----+   |
+-------------|--------------------|----------------|---------+
              |                    |                |
              v                    v                v
+-------------------------------------------------------------+
|                     Tarka Runtime Core                      |
|                                                             |
|   +--------------------+  +-------------------------------+ |
|   |    ToolRegistry    |  |     SharedContext / Memory    | |
|   | (Built-in + Plugins|  |  (Entities, Session Messages) | |
|   +--------------------+  +-------------------------------+ |
|                                                             |
|   +-------------------------------------------------------+ |
|   |         ExecutionScheduler & IntegrationClient        | |
|   +-------------------------------------------------------+ |
+-------------------------------------------------------------+

```

---

## 5. Architectural Prerequisites for MCP Implementation

Before implementing the MCP Server interface, the following foundational tasks must be addressed:

1. **Tool Registry Consolidation (`D-007`):** Merge dormant metadata into the active `ToolRegistry` so MCP tool schemas are complete.
2. **Schema Formalization:** Ensure all built-in tools (`calculator`, `datetime`, `filesystem`) provide complete JSON Schema parameter definitions matching `PluginBase`.
3. **Async Normalization:** Standardize all tool executions to `async` to prevent event loop blocking during MCP JSON-RPC handling.
4. **Transport Isolation:** Separate MCP `stdio`/SSE handlers from the web REST/SSE routes to enable standalone headless MCP server execution.

```