# Frontend & Observability Architecture Flow

```mermaid
flowchart TD
    subgraph Browser ["Frontend Browser Client (React 19 + Vite)"]
        UI["Layout & Active View Switcher"]
        CHAT_UI["ChatWindow Component"]
        CC_UI["CommandCenterPage Component"]
        HOOK_CHAT["useConversations Hook"]
        HOOK_CC["useRuntimeEvents Hook"]
        BUF["eventBuffer: RuntimeEvent[] (500 FIFO Buffer)"]
        WS_CLIENT["RuntimeWebSocket Service (Ping 20s, Auto-Reconnect)"]
    end

    subgraph BackendAPI ["Backend API Layer (FastAPI)"]
        API_CHAT["POST /api/chat/stream (SSE)"]
        API_WS["WS /api/ws/runtime"]
    end

    subgraph RuntimeEngine ["Agent Runtime Subsystem"]
        RT["AgentRuntime"]
        BUS["EventBus (Thread-Safe Lock)"]
        LOGGER["Logger (sys.stdout, DEBUG)"]
        INTEG_LOG["log_integration_call()"]
    end

    UI --> CHAT_UI
    UI --> CC_UI

    CHAT_UI --> HOOK_CHAT
    HOOK_CHAT -->|POST /api/chat/stream| API_CHAT

    API_CHAT -->|Stream Chunks + __EXECUTION_EVENT__| CHAT_UI
    API_CHAT --> RT

    CC_UI --> HOOK_CC
    HOOK_CC --> BUF
    WS_CLIENT --> BUF
    WS_CLIENT -->|WebSocket Connection| API_WS

    API_WS --> BUS
    RT -->|Publish Events| BUS
    BUS -->|Push Events| API_WS

    RT --> LOGGER
    RT --> INTEG_LOG
```