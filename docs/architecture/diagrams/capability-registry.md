# Unified Capability Registry Architecture (ADR-0002)

```mermaid
flowchart TD
    subgraph Sources ["Capability Providers"]
        NATIVE["Native Built-in Tools\n(Calculator, DateTime, Filesystem)"]
        PLUGIN["Layer 6 Dynamic Plugins\n(WeatherPlugin, Custom Plugins)"]
        MCP_SERVER["External MCP Servers\n(DevBridge, Remote MCP Servers)"]
    end

    subgraph Adapters ["Capability Adaptation Layer"]
        BASE_TOOL["BaseTool (Native)\n- name, description\n- input_schema, output_schema\n- execute_structured()"]
        PLUGIN_ADAPTER["PluginAdapter(BaseTool)\n- Wraps PluginBase\n- Health check gate\n- Async bridge"]
        MCP_ADAPTER["MCPToolAdapter(BaseTool)\n- Wraps JSON-RPC tools/call\n- Schema translation\n- Namespace: mcp__<server>__<tool>"]
    end

    subgraph RegistryCore ["Authoritative ToolRegistry (backend/agent/tools/registry.py)"]
        REG_STORE["_tools: dict[str, BaseTool]\n(Single Source of Truth)"]
        REG_EXEC["async execute_structured(name, **kwargs)"]
        REG_METADATA["get_all_schemas() -> JSON Schemas\nto_prompt() -> LLM Capability Block"]
    end

    subgraph Consumers ["Registry Consumers"]
        PLANNER["Hybrid / Intelligent Planner\n(Prompts & Schema Validation)"]
        SCHEDULER["ExecutionScheduler\n(DAG Wave Task Execution)"]
        MCP_HOST["Tarka MCP Server Layer\n(tools/list, tools/call)"]
    end

    NATIVE --> BASE_TOOL
    PLUGIN --> PLUGIN_ADAPTER
    MCP_SERVER --> MCP_ADAPTER

    BASE_TOOL -->|Register| REG_STORE
    PLUGIN_ADAPTER -->|Register| REG_STORE
    MCP_ADAPTER -->|Register| REG_STORE

    REG_STORE --> REG_EXEC
    REG_STORE --> REG_METADATA

    REG_METADATA --> PLANNER
    REG_EXEC --> SCHEDULER
    REG_STORE --> MCP_HOST
```
