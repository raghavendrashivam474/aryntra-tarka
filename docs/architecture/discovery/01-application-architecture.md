# 01 — Application Architecture

| Property | Value |
| :--- | :--- |
| **Project** | Aryntra Tarka |
| **Sprint** | T-MCP-00 — Architecture Discovery & System Mapping |
| **Inspection Date** | 2026-04-03 |
| **Branch** | `investigation/t-mcp-00-architecture-discovery` |
| **Baseline Commit** | `2bd9beb` (branched from `f332f16`) |
| **Phase** | Phase 1 — Application Architecture |

## 1. Overview & Execution Scope

This document provides an implementation-verified map of Tarka's application lifecycle, frontend/backend topology, API surface, routing mechanisms, service instantiation graph, and communication transports.

## 2. Backend Architecture (VERIFIED)

### 2.1 Entry Point & Lifespan Management

* **File:** `backend/main.py`
* **Application Framework:** FastAPI with Uvicorn ASGI server.
* **Lifespan Context (`@asynccontextmanager`):**
  * **Startup:** Initializes `RuntimeHttpClient.get_client()` connection pool.
  * **Shutdown:** Awaits `RuntimeHttpClient.close()`.
* **CORS Configuration:** Explicitly allows `http://localhost:3000`, `http://127.0.0.1:3000`, `http://localhost:5173`, and `http://127.0.0.1:5173` with credentials, all methods, and all headers exposed.
* **Import-Time Side Effects:** `backend/api/routes/chat.py` invokes `init_db()` at top-level module import rather than delegating database initialization to FastAPI lifespan.

### 2.2 API Surface & Endpoint Mapping

All application endpoints are mounted under `/api` via `api_router` (`backend/api/__init__.py`), with version metadata mounted at `/api/version`.

| Endpoint | HTTP Method / Protocol | Handler Location | Transport Type | Primary Responsibility |
| :--- | :--- | :--- | :--- | :--- |
| `/api/` | `GET` | `backend/api/routes/health.py:root` | REST (JSON) | Returns application name, version (1.0.0), and status |
| `/api/health` | `GET` | `backend/api/routes/health.py:health` | REST (JSON) | Health probe returning `{ status: "healthy" }` |
| `/api/version` | `GET` | `backend/api/version.py:get_version` | REST (JSON) | Returns version metadata for frontend About dialog |
| `/api/chat` | `POST` | `backend/api/routes/chat.py:chat` | REST (JSON) | Non-streaming chat endpoint returning `ChatResponse` |
| `/api/chat/stream` | `POST` | `backend/api/routes/chat.py:chat_stream` | SSE (`text/event-stream`) | Real-time chat streaming with execution events and metadata |
| `/api/chat/sessions` | `GET` | `backend/api/routes/chat.py:list_sessions` | REST (JSON) | Lists active sessions with preview and message counts |
| `/api/chat/sessions/{id}` | `DELETE` | `backend/api/routes/chat.py:delete_session` | REST (JSON) | Permanently deletes conversation history for a session |
| `/api/chat/history/{id}` | `GET` | `backend/api/routes/chat.py:get_chat_history` | REST (JSON) | Returns chronological conversation history |
| `/api/plugins/` | `GET` | `backend/api/routes/plugins.py:list_plugins` | REST (JSON) | Returns all loaded external plugins (excluding built-ins) |
| `/api/plugins/all` | `GET` | `backend/api/routes/plugins.py:list_all_tools` | REST (JSON) | Returns all registered tools (built-ins and plugins) |
| `/api/plugins/execute` | `POST` | `backend/api/routes/plugins.py:execute_plugin` | REST (JSON) | Direct synchronous invocation of a tool by name |
| `/api/ws/runtime` | `WebSocket` | `backend/api/routes/runtime_ws.py:websocket_runtime` | WS (JSON messages) | Live event stream for runtime monitoring and Command Center |
| `/api/runtime/state` | `GET` | `backend/api/routes/runtime_ws.py:get_runtime_state` | REST (JSON) | Returns event history count and latest event |
| `/api/runtime/events` | `GET` | `backend/api/routes/runtime_ws.py:get_runtime_events` | REST (JSON) | Returns full event history array |
| `/api/runtime/clear` | `POST` | `backend/api/routes/runtime_ws.py:clear_runtime_history` | REST (JSON) | Clears in-memory `EventBus` history |

### 2.3 Dependency Injection & Service Layer Graph

The application instantiates its core runtime using a cached singleton factory in `backend/agent/services/agent.py`:

```text
get_agent_runtime() [@lru_cache(maxsize=1)]
  ├── 1. OllamaLLMProvider (model: settings.ollama_default_model)
  ├── 2. ToolRegistry
  │     ├── CalculatorTool (built-in)
  │     ├── DateTimeTool (built-in)
  │     └── FileSystemTool (built-in)
  ├── 3. bootstrap_plugins(registry, "backend/plugins") -> PluginAdapter instances
  ├── 4. Planner(plugin_registry=registry) [backend/agent/planner/planner.py]
  ├── 5. ConversationMemory(max_messages=20)
  ├── 6. EventBus + ExecutionMonitor [backend/api/routes/runtime_ws.py]
  └── 7. AgentRuntime [backend/agent/runtime/runtime.py]

```

## 3. Frontend Architecture (VERIFIED)

### 3.1 Technology Stack & Build Pipeline

* **Core:** React 19.2.7, React DOM 19.2.7, TypeScript ~6.0.2, Vite 8.1.1.
* **Routing:** React Router DOM 7.18.1 (`BrowserRouter`).
* **Styling & Rendering:** Tailwind CSS 3.4.19, Lucide React icons, `react-markdown` 10.1.0, `react-syntax-highlighter` 16.1.1.
* **Linter:** oxlint 1.71.0.

### 3.2 Page and Component Hierarchy

* **Entry (`frontend/src/main.tsx`):** Mounts `<App />` inside React `<StrictMode>`.
* **Root Router (`frontend/src/App.tsx`):**
* `/command-center` → `CommandCenterPage` (fullscreen standalone monitoring view without layout shell).
* `/*` → Enclosed within `<Layout>` (desktop sidebar + mobile drawer + `TopBar` with theme toggle):
* `/` → `ChatWindow` (conversational interface, live timeline, message stream).
* `/plugins` → `PluginsPage` (tool inspector, health status, manual execution panel).
* `/settings` → `SettingsPage` (appearance theme switcher, conversation clearing, version info dialog).





### 3.3 Client-Server Communication Transports

* **Server-Sent Events (`sendMessageStreaming` in `services/api.ts`):**
* Connects to `POST /api/chat/stream` using browser `fetch()` + `ReadableStreamDefaultReader`.
* Parses incoming SSE frames prefixed with `data: `:
* `__EXECUTION_EVENT__{...}` → Dispatched to `onStageUpdate` callback for live timeline updates.
* `__METADATA__{...}` → Captured as execution metadata (duration, tool counts).
* Text content → Dispatched to `onChunk` callback.
* `[DONE]` → Terminates stream and invokes `onDone(finalMetadata)`.




* **WebSocket Client (`services/websocket.ts`):**
* Singleton `RuntimeWebSocket` managing persistent connection to `ws://localhost:8000/api/ws/runtime`.
* Features automatic reconnect with exponential backoff (2s doubling up to 30s) and 20s heartbeat keepalive ping.
* **Data Preservation Pattern:** Employs a module-level `eventBuffer` (capped at 500 events) surviving React unmount and navigation. `useRuntimeEvents` restores buffered history on mount.



## 4. Key Architectural Findings & Observations (VERIFIED)

* **Dual Streaming Transport Pattern (Resolved D-003):**
Chat streaming uses HTTP POST SSE (`/api/chat/stream`), while real-time agent execution observability uses bi-directional WebSockets (`/api/ws/runtime`).
* **Synchronous Plugin Execution in Threadpool:**
Routes in `backend/api/routes/plugins.py` (`list_plugins`, `list_all_tools`, `execute_plugin`) are declared with synchronous `def`, executing in FastAPI’s external threadpool rather than native `async def`.
* **Absence of Authorization / Trust Boundaries:**
All REST, SSE, and WebSocket endpoints are entirely unauthenticated. Any connected client can execute arbitrary registered tools (`POST /api/plugins/execute`), delete all conversation sessions (`DELETE /api/chat/sessions/{id}`), or wipe telemetry history (`POST /api/runtime/clear`).
* **Hardcoded Client URLs:**
`frontend/src/services/api.ts` hardcodes `http://localhost:8000`. Only WebSocket URL in `websocket.ts` supports environment override (`VITE_WS_URL`).
* **Coupling between API Layer and Plugin Internals:**
`backend/api/routes/plugins.py` reaches into private attributes of `PluginAdapter` (`tool._plugin.version`, `tool._plugin.health_check()`) instead of accessing a public interface contract.

## 5. Files Examined in Phase 1

* `backend/main.py`
* `backend/config/settings.py`
* `backend/api/__init__.py`
* `backend/api/version.py`
* `backend/api/routes/health.py`
* `backend/api/routes/chat.py`
* `backend/api/routes/plugins.py`
* `backend/api/routes/runtime_ws.py`
* `backend/agent/schemas/chat.py`
* `backend/agent/services/agent.py`
* `backend/utils/logger.py`
* `frontend/src/main.tsx`
* `frontend/src/App.tsx`
* `frontend/src/constants/version.ts`
* `frontend/src/types/index.ts`
* `frontend/src/types/plugins.ts`
* `frontend/src/types/runtime.ts`
* `frontend/src/services/api.ts`
* `frontend/src/services/websocket.ts`
* `frontend/src/hooks/useConversations.ts`
* `frontend/src/hooks/useRuntimeEvents.ts`
* `frontend/src/hooks/useCommandCenter.ts`
* `frontend/src/components/Layout.tsx`
* `frontend/src/components/ChatWindow.tsx`
* `frontend/src/pages/PluginsPage.tsx`
* `frontend/src/pages/CommandCenterPage.tsx`
* `frontend/src/pages/Settings.tsx`

```