# Application Flow & Topology Diagram

```mermaid
flowchart TB
    subgraph Browser["Frontend (React 19 + TypeScript + Vite)"]
        ChatUI["ChatWindow Component\n(Local State + SSE Consumer)"]
        CmdCenter["Command Center Dashboard\n(useRuntimeEvents + Reducer)"]
        PluginUI["PluginsPage\n(Tool Inspector & Manual Exec)"]
        WSClient["RuntimeWebSocket Singleton\n(Module Event Buffer: 500 max)"]
    end

    subgraph FastAPIServer["Backend Application Server (FastAPI / Uvicorn)"]
        MainApp["backend/main.py\n(Lifespan: RuntimeHttpClient)"]
        
        subgraph APIRoutes["API Layer (/api)"]
            ChatRoute["/api/chat\n(POST /chat, POST /chat/stream, /sessions)"]
            WSRoute["/api/ws/runtime & /api/runtime/*\n(WebSocket Event Pump & REST State)"]
            PluginRoute["/api/plugins/*\n(GET /all, POST /execute)"]
            HealthRoute["/api/health & /api/version"]
        end

        subgraph ServiceFactory["Service Layer (Singleton)"]
            Factory["agent.services.agent:get_agent_runtime()\n(@lru_cache(maxsize=1))"]
        end

        subgraph AgentSubsystem["Agent Runtime Subsystem (backend/agent)"]
            AgentRT["AgentRuntime (agent/runtime/runtime.py)"]
            PlannerObj["Planner (agent/planner/planner.py)"]
            ToolReg["ToolRegistry (agent/tools/registry.py)"]
            ConvMem["ConversationMemory (agent/memory)"]
            EvtBus["EventBus + ExecutionMonitor"]
        end

        subgraph ExtPlugins["Plugin Ecosystem (backend/plugins)"]
            CalcP["Calculator Plugin"]
            FsP["Filesystem Plugin"]
            WeatherP["Weather Plugin (Open-Meteo)"]
        end

        subgraph ProvidersAndDB["External Services & Persistence"]
            OllamaProv["Ollama LLM Provider\n(http://localhost:11434)"]
            SQLiteDB["SQLite Database\n(tarka.db via core/database.py)"]
            HTTPPool["RuntimeHttpClient\n(Async HTTP/2 Connection Pool)"]
        end
    end

    %% Client-Server Transports
    ChatUI -- "POST /api/chat/stream (SSE)" --> ChatRoute
    CmdCenter -- "useRuntimeEvents" --> WSClient
    WSClient -- "WS /api/ws/runtime (Bi-directional)" --> WSRoute
    PluginUI -- "POST /api/plugins/execute (REST)" --> PluginRoute

    %% Route to Service wiring
    ChatRoute --> Factory
    PluginRoute --> Factory
    WSRoute --> EvtBus

    %% Factory composition
    Factory --> AgentRT
    AgentRT --> PlannerObj
    AgentRT --> ToolReg
    AgentRT --> ConvMem
    AgentRT --> EvtBus
    AgentRT --> OllamaProv

    %% Tool & Plugin wiring
    ToolReg --> CalcP
    ToolReg --> FsP
    ToolReg --> WeatherP
    WeatherP --> HTTPPool

    %% Persistence
    ChatRoute --> SQLiteDB
    ConvMem --> SQLiteDB
```