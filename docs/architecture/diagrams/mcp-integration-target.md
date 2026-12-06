# Target MCP Architecture Integration

```mermaid
flowchart TD
    subgraph HostClients ["MCP Client Hosts"]
        CLAUDE["Claude Desktop"]
        CURSOR["Cursor IDE / Agentic Tools"]
        CUSTOM_CLIENT["Custom MCP Client Application"]
    end

    subgraph MCPBoundary ["Tarka MCP Server Layer (Proposed Target)"]
        STDIO_TRANSPORT["stdio Transport (Local Subprocess)"]
        SSE_TRANSPORT["HTTP SSE Transport (Network Access)"]
        MCP_PROTOCOL["MCP Protocol Engine (JSON-RPC 2.0 Router)"]

        subgraph MCPHandlers ["MCP Protocol Handlers"]
            H_TOOLS["Tools Handler\n- tools/list\n- tools/call"]
            H_RES["Resources Handler\n- resources/list\n- resources/read\n- resources/subscribe"]
            H_PROMPTS["Prompts Handler\n- prompts/list\n- prompts/get"]
        end
    end

    subgraph TarkaCore ["Aryntra Tarka Core Engine"]
        TOOL_REG["ToolRegistry (Unified Built-ins + Plugins)"]
        SHARED_CTX["SharedContext & Telemetry Bus"]
        PERSIST["ConversationPersistence (Session Messages)"]
        PROMPT_MGR["Prompt Templates & Composer Rules"]
        SCHED["ExecutionScheduler & IntegrationClient"]
    end

    CLAUDE -->|stdio| STDIO_TRANSPORT
    CURSOR -->|HTTP SSE| SSE_TRANSPORT
    CUSTOM_CLIENT -->|HTTP SSE| SSE_TRANSPORT

    STDIO_TRANSPORT --> MCP_PROTOCOL
    SSE_TRANSPORT --> MCP_PROTOCOL

    MCP_PROTOCOL --> H_TOOLS
    MCP_PROTOCOL --> H_RES
    MCP_PROTOCOL --> H_PROMPTS

    H_TOOLS -->|Execute Invocations| TOOL_REG
    H_TOOLS -->|Schedule Tasks| SCHED
    H_RES -->|Read Context & Telemetry| SHARED_CTX
    H_RES -->|Read Message History| PERSIST
    H_PROMPTS -->|Fetch System Prompts| PROMPT_MGR
```