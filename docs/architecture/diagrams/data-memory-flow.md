# Data, State & Memory Architecture Flow

```mermaid
flowchart TD
    subgraph ClientLayer ["Client Session Boundary"]
        REQ["User Request (session_id)"]
    end

    subgraph RuntimeLayer ["Agent Runtime (Per-Request Scope)"]
        RT["AgentRuntime.process()"]
        EXEC_CTX["ExecutionContext (Request Lifetime)"]
        SHARED_CTX["SharedContext (Namespaced Key-Value)"]
    end

    subgraph MemoryLayer ["Session Memory (Sliding Window)"]
        MEM["ConversationMemory (max_messages=20)"]
        BUILD_CTX["build_context_string()"]
    end

    subgraph PersistenceLayer ["Durable Persistence Layer (SQLite)"]
        PERSIST["ConversationPersistence"]
        DB_CONN["sqlite3.connect('tarka.db')"]
        TBL_MSG["messages Table (Indexed by session_id)"]
    end

    subgraph ProcessState ["Process-Scoped In-Memory State"]
        CACHE["RuntimeCache (MemoryCache, Monotonic Expiry)"]
        BUS["EventBus (Thread-Safe _lock)"]
        BUS_HIST["_history: List[RuntimeEvent] (Unbounded)"]
    end

    REQ --> RT
    RT --> PERSIST
    PERSIST --> DB_CONN
    DB_CONN --> TBL_MSG

    TBL_MSG -->|Unbounded History Load| PERSIST
    PERSIST -->|Hydrate Messages| MEM
    MEM -->|Trim to 20 Messages| MEM
    MEM --> BUILD_CTX
    BUILD_CTX --> RT

    RT --> EXEC_CTX
    EXEC_CTX --> SHARED_CTX

    RT -->|Publish Events| BUS
    BUS --> BUS_HIST

    RT -->|Tool / Plugin Execution| CACHE
    RT -->|Persist Response| PERSIST
    PERSIST -->|INSERT Message| TBL_MSG
```