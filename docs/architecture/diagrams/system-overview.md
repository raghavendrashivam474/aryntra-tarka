# Complete System Overview Architecture

```mermaid
flowchart TB
    subgraph ClientLayer ["Client & Interface Layer"]
        BROWSER["Web Browser Client (React 19 + TypeScript + Vite)"]
        CHAT_UI["Chat View (Streaming SSE, Markdown, History)"]
        CC_UI["Command Center View (Live Telemetry Dashboard)"]
        PLUG_UI["Plugin Catalog View (Health & Metrics)"]
    end

    subgraph APILayer ["FastAPI Gateway & Transport (Port 8000)"]
        CORS["CORSMiddleware (Configurable Origins)"]
        ROUTE_CHAT["POST /api/chat & /api/chat/stream"]
        ROUTE_SESS["GET/DELETE /api/chat/sessions"]
        ROUTE_PLUG["GET/POST /api/plugins & /api/plugins/execute"]
        ROUTE_WS["WS /api/ws/runtime"]
        ROUTE_HEALTH["GET /api/version & /api/health"]
    end

    subgraph AgentOrchestration ["Agent Orchestration Core (backend/agent/)"]
        RUNTIME["AgentRuntime (Singleton, LRU Cached)"]
        DECOMPOSER["GoalDecomposer (Multi-Intent Splitter)"]
        PLANNER["Planner (Deterministic Regex Classifier)"]
        COMPOSER["ResponseComposer (Numerical Integrity Guardrails)"]
        EXEC_CTX["ExecutionContext (Step Tracker, Scoped State)"]
        EVENT_BUS["EventBus (Thread-Safe Event Broadcaster)"]
    end

    subgraph CapabilitySubsystem ["Capability & Tool Subsystem (backend/agent/tools & runtime/plugins)"]
        TOOL_REG["ToolRegistry (Async / Sync Execution)"]
        BUILTIN_CALC["CalculatorTool (AST Safe Parsing)"]
        BUILTIN_DT["DateTimeTool (Current Time & Components)"]
        BUILTIN_FS["FileSystemTool (Sandboxed Read-Only)"]
        PLUG_ADAPTER["PluginAdapter (SDK Bridge)"]
        PLUG_MGR["PluginManager (Lazy Loading, Lifecycle States)"]
        WEATHER_PLUG["WeatherPlugin (Open-Meteo Integration)"]
    end

    subgraph RuntimeInfrastructure ["Runtime & Infrastructure Subsystem (backend/runtime/)"]
        SCHEDULER["ExecutionScheduler (DAG Resolver, Concurrency Limit 4)"]
        SHARED_CTX["SharedContext (Namespaced Key-Value Store)"]
        CACHE["RuntimeCache (MemoryCache, Monotonic TTL Eviction)"]
        HTTP_POOL["RuntimeHttpClient (httpx AsyncClient Pool, HTTP/2)"]
        INTEG_CLIENT["IntegrationClient (RetryPolicy + TimeoutPolicy)"]
    end

    subgraph PersistenceLayer ["Persistence & External Services"]
        SQLITE["SQLite Database (tarka.db, messages table)"]
        OLLAMA["Local Ollama Daemon (Port 11434, llama3.2)"]
        OM_API["Open-Meteo Public APIs (Geocoding & Forecast)"]
    end

    BROWSER --> CHAT_UI
    BROWSER --> CC_UI
    BROWSER --> PLUG_UI

    CHAT_UI -->|HTTP SSE Streaming| ROUTE_CHAT
    CHAT_UI -->|REST Session CRUD| ROUTE_SESS
    PLUG_UI -->|REST Execute & Inspect| ROUTE_PLUG
    CC_UI -->|WebSocket Stream| ROUTE_WS

    ROUTE_CHAT --> RUNTIME
    ROUTE_PLUG --> TOOL_REG
    ROUTE_SESS --> SQLITE
    ROUTE_WS --> EVENT_BUS

    RUNTIME --> DECOMPOSER
    DECOMPOSER --> PLANNER
    RUNTIME --> SCHEDULER
    RUNTIME --> COMPOSER
    RUNTIME --> EXEC_CTX
    EXEC_CTX --> SHARED_CTX
    RUNTIME --> EVENT_BUS

    SCHEDULER --> TOOL_REG
    TOOL_REG --> BUILTIN_CALC
    TOOL_REG --> BUILTIN_DT
    TOOL_REG --> BUILTIN_FS
    TOOL_REG --> PLUG_ADAPTER
    PLUG_ADAPTER --> PLUG_MGR
    PLUG_MGR --> WEATHER_PLUG

    WEATHER_PLUG --> CACHE
    WEATHER_PLUG --> INTEG_CLIENT
    INTEG_CLIENT --> HTTP_POOL
    HTTP_POOL --> OM_API

    RUNTIME --> SQLITE
    COMPOSER --> OLLAMA
```