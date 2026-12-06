# 02 — Capability Registry Evaluation (Workstream B)
> **Priority:** Critical  
> **Source Finding:** `D-007` (Parallel Tool Registry Implementations)  
> **Target Subsystems:** `backend/agent/tools/`, `backend/tools/`, `backend/runtime/plugins/`, `backend/planner/`  
> **Evidence Standard:** `VERIFIED` via static code analysis and test execution.

---

## 1. Executive Summary
Aryntra Tarka currently maintains two completely disconnected registry classes:
1. **Live Executable Tool Registry (`backend/agent/tools/registry.py`):** Instantiated as a singleton by `AgentService`. It stores executable `BaseTool` and `PluginAdapter` instances, managing async execution and structured result formatting. However, it exposes zero capability metadata or JSON schemas to the planning layer.
2. **Dormant Metadata Tool Registry (`backend/tools/tool_registry.py`):** Stores rich `ToolMetadata` dataclasses (`purpose`, `use_when`, `do_not_use_when`, `parameters`, `examples`) used exclusively for rendering LLM prompts. It hardcodes eight tools, including three non-existent phantom tools (`clipboard`, `password_generator`, `system_info`), and has no execution capability.

**Key Architectural Verdict:**  
Having separate registries for execution and metadata creates severe synchronization drift. If an MCP server connects at runtime exposing dynamic tools, the live executable registry can hold the adapter, but the dormant metadata registry will never know about it—preventing the planner from discovering it. 

The approved architectural direction is **Separation of Concerns via a Unified Capability Descriptor**: preserve `backend/agent/tools/registry.py` as the sole authoritative registry while enhancing `BaseTool` to expose standard JSON Schema descriptors (`input_schema`, `output_schema`, and optional `routing_hints`). The dormant `backend/tools/` package is marked for deprecation and retirement.

---

## 2. Comparative Analysis of Registry Implementations

| Dimension | Live Registry (`agent/tools/registry.py`) | Dormant Registry (`backend/tools/tool_registry.py`) | Target Unified Model |
| :--- | :--- | :--- | :--- |
| **Primary Responsibility** | Runtime discovery & execution orchestration | Static prompt generation for LLM | Unified capability lifecycle: Metadata + Execution |
| **Stored Entities** | Executable `BaseTool` instances | Static `ToolMetadata` records | `BaseTool` instances with embedded metadata schemas |
| **Execution Support** | `async execute()` and `async execute_structured()` | None (raises `NotImplementedError` if attempted) | Inherited from `BaseTool` async execution |
| **Schema Representation** | None (parameters passed as untyped `**kwargs`) | Custom `ToolParameter` list | Standard JSON Schema (compatible with MCP `inputSchema`) |
| **Plugin Integration** | Wired to `bootstrap_plugins()` via `PluginAdapter` | Completely disconnected from `PluginManager` | Automatic schema extraction from `PluginBase` |
| **Tool Inventory** | `calculator`, `datetime`, `filesystem`, `weather` | 8 hardcoded tools (including 3 unimplemented phantoms) | Dynamic: Native built-ins + Loaded Plugins + Discovered MCP Tools |
| **Collision Handling** | Raises `ValueError` on duplicate name | Overwrites silently on duplicate name | Deterministic namespacing (`mcp:<server>:<tool>`) |

---

## 3. Options Evaluation

### Option A — Consolidate into a Single Monolithic Tool Object
* **Description:** Merge `ToolMetadata` directly into `BaseTool`, making every tool subclass declare all description fields, parameter objects, priority integers, and execution callables in one large class.
* **Pros:** Everything is located in a single file per tool.
* **Cons:** Violates Single Responsibility Principle; bloats lightweight built-in tools; creates friction when adapting third-party MCP tools that already have standard JSON schemas.
* **Verdict:** REJECTED.

### Option B — Metadata Catalog + Separate Execution Engine (Status Quo with Sync Bridge)
* **Description:** Keep `backend/tools/tool_registry.py` and synchronize it via event listeners whenever `agent/tools/registry.py` registers a tool.
* **Pros:** Minimal modification to existing classes.
* **Cons:** High synchronization complexity, distributed state, risk of split-brain bugs during dynamic MCP connection and disconnection.
* **Verdict:** REJECTED.

### Option C — Authoritative Executable Registry with Embedded Descriptors (RECOMMENDED)
* **Description:** Make `backend/agent/tools/registry.py` the single source of truth for the entire platform. Enhance `BaseTool` with `input_schema` and `output_schema` properties (matching `PluginBase` and MCP standards). Have `PromptBuilder` query the live `ToolRegistry` directly to generate planning prompts dynamically.
* **Pros:** Single source of truth; zero synchronization lag; native compatibility with MCP `tools/list` JSON schemas; eliminates phantom tools.
* **Cons:** Requires updating native tools (`calculator`, `datetime`, `filesystem`) to declare `input_schema`.
* **Verdict:** ACCEPTED.

---

## 4. MCP Capability Namespacing & Identity Rules
To prevent naming collisions between native built-ins, plugins, and multiple external MCP servers:
1. **Native Built-ins:** Unprefixed canonical names (`calculator`, `datetime`, `filesystem`).
2. **Local Plugins:** Prefix `plugin:` or direct registration if unique (`weather`).
3. **MCP Discovered Tools:** Deterministic namespace pattern:
   $$\text{tool\_id} = \text{mcp}\_\_\langle\text{server\_name}\rangle\_\_\langle\text{tool\_name}\rangle$$
   *Example:* `mcp__devbridge__inspect_project`, `mcp__github__create_issue`.
4. **Collision Policy:** If an incoming MCP tool collides with a native tool name, namespacing guarantees isolation without overwriting.
