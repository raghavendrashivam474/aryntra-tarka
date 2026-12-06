# Architecture Diagram: MCP Host & Runtime Execution Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor User as User / UI Client
    participant Runtime as AgentRuntime
    participant Planner as HybridPlanner
    participant Registry as ToolRegistry
    participant Scheduler as ExecutionScheduler
    participant MCPAdapter as MCPToolAdapter
    participant MCPClient as MCPClientManager / Client
    participant MCPServer as MCP Server (Subprocess / SSE)

    User->>Runtime: execute(request: ExecutionRequest)
    Note over Runtime: Create CancellationToken & ExecutionContext
    Runtime->>Planner: create_plan(query, context, registry)
    
    alt Tier-1: Regex Match (<1ms)
        Planner-->>Runtime: ExecutionPlan (single native tool)
    else Tier-2: LLM Multi-Step Plan
        Planner->>Registry: get_all_tool_schemas()
        Registry-->>Planner: JSON Schema tool descriptors (Native + MCP)
        Planner->>Planner: Invoke LLM with System Prompt + Tool Schemas
        Planner-->>Runtime: ExecutionPlan (DAG steps: tool_name, params, deps)
    end

    Runtime->>Scheduler: execute_plan_stream(plan, context, token)
    
    loop For each step in DAG (concurrency up to max_concurrent_tasks)
        Scheduler->>Scheduler: Check CancellationToken
        Scheduler->>Scheduler: Resolve Parameter References ($STEP_X_OUTPUT)
        Scheduler->>User: Yield ExecutionEvent(STEP_STARTED)
        
        alt Target tool is Native BaseTool
            Scheduler->>Registry: get_tool(tool_name)
            Registry-->>Scheduler: native_tool
            Scheduler->>Scheduler: await tool.execute(**params)
        else Target tool is MCP Tool
            Scheduler->>Registry: get_tool(tool_name)
            Registry-->>Scheduler: MCPToolAdapter
            Scheduler->>MCPAdapter: execute(**params)
            MCPAdapter->>MCPClient: call_tool(name, arguments)
            MCPClient->>MCPServer: JSON-RPC 2.0 tools/call request
            MCPServer-->>MCPClient: JSON-RPC 2.0 response {content: [...], isError: false}
            MCPClient-->>MCPAdapter: ToolCallResult
            MCPAdapter-->>Scheduler: ToolResult
        end
        
        Scheduler->>User: Yield ExecutionEvent(STEP_COMPLETED, result)
    end

    Scheduler-->>Runtime: Final Aggregate Result
    Runtime-->>User: ExecutionResponse(status=SUCCESS, result=...)
```

# Component Architecture Overview

```mermaid
graph TD
    subgraph UI & API Gateway
        UI[Desktop / Web UI] --> API[FastAPI / IPC Layer]
    end

    subgraph Agent Core
        API --> AR[AgentRuntime]
        AR --> HP[HybridPlanner]
        AR --> ES[ExecutionScheduler]
        HP --> TR[Unified ToolRegistry]
        ES --> TR
    end

    subgraph Capability Adapters
        TR --> NT[Native BaseTool Instances]
        TR --> MTA[MCPToolAdapter Instances]
        TR --> PA[Legacy PluginAdapter Instances]
    end

    subgraph MCP Subsystem [backend/mcp/]
        MCM[MCPClientManager] --> MTA
        MCM --> MC[MCPClient stdio / SSE]
        MC --> ST[StdioTransport / Process Supervisor]
        MC --> SSET[SSETransport / HTTP Client]
    end

    subgraph External MCP Ecosystem
        ST --> FS[Filesystem MCP Server]
        ST --> GIT[Git MCP Server]
        SSET --> DB[Remote Postgres/SQLite MCP Server]
    end
```