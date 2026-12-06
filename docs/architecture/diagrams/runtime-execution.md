# Runtime Execution & Capability Flow

```mermaid
flowchart TD
    subgraph ClientLayer ["Client & API Boundary"]
        REQ["Chat / Plugin HTTP Request"]
        WS_REQ["WebSocket Connection (/api/ws/runtime)"]
    end

    subgraph AgentRuntimeLayer ["Agent Runtime Layer (backend/agent/runtime)"]
        RT["AgentRuntime (Singleton)"]
        EXEC_CTX["ExecutionContext"]
        SCHED["ExecutionScheduler"]
        COMPOSER["ResponseComposer"]
    end

    subgraph ContextLayer ["Context & Memory Subsystem"]
        SHARED_CTX["SharedContext (Namespaced Store)"]
        NS_LOC["location.*"]
        NS_TOOL["tool.*"]
        NS_PLUGIN["plugin.*"]
    end

    subgraph CapabilityLayer ["Capability & Tool Ecosystem"]
        AGENT_REG["Agent ToolRegistry"]
        BUILTIN_CALC["CalculatorTool (AST Safe)"]
        BUILTIN_DT["DateTimeTool"]
        BUILTIN_FS["FileSystemTool (Sandboxed)"]
        PLUG_ADAPTER["PluginAdapter"]
        PLUG_MGR["PluginManager (Lazy Factory)"]
        PLUG_WEATHER["WeatherPlugin (Open-Meteo)"]
    end

    subgraph PerformanceLayer ["Integration & Performance Infrastructure"]
        CACHE["RuntimeCache (MemoryCache, Monotonic TTL)"]
        HTTP_POOL["RuntimeHttpClient (httpx AsyncClient Pool, HTTP/2)"]
        INTEG_CLIENT["IntegrationClient (RetryPolicy + TimeoutPolicy)"]
    end

    REQ --> RT
    RT --> EXEC_CTX
    EXEC_CTX --> SHARED_CTX
    SHARED_CTX --> NS_LOC
    SHARED_CTX --> NS_TOOL
    SHARED_CTX --> NS_PLUGIN

    RT --> SCHED
    SCHED --> AGENT_REG
    AGENT_REG --> BUILTIN_CALC
    AGENT_REG --> BUILTIN_DT
    AGENT_REG --> BUILTIN_FS
    AGENT_REG --> PLUG_ADAPTER

    PLUG_ADAPTER --> PLUG_MGR
    PLUG_MGR --> PLUG_WEATHER

    PLUG_WEATHER --> CACHE
    PLUG_WEATHER --> INTEG_CLIENT
    INTEG_CLIENT --> HTTP_POOL

    SCHED --> COMPOSER
    COMPOSER --> RT
```