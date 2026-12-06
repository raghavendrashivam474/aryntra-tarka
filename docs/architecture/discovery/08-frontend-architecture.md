# Phase 6A: Frontend Architecture Discovery

## 1. Executive Summary & Evidence Classification
The Aryntra Tarka user interface is a single-page application built on React 19, TypeScript, Vite, and Tailwind CSS. It communicates with the backend via REST, Server-Sent Events (SSE), and WebSockets, providing interactive chat, streaming execution timelines, plugin management, and real-time operational monitoring.

Evidence Status:
- Frontend Core & Entrypoint: VERIFIED (`frontend/src/main.tsx`, `App.tsx`, `index.html`)
- Routing & Navigation: VERIFIED (`frontend/src/components/Layout.tsx`, `App.tsx`)
- REST & SSE Chat Client: VERIFIED (`frontend/src/services/api.ts`, `ChatWindow.tsx`)
- WebSocket Client & Buffer: VERIFIED (`frontend/src/services/websocket.ts`, `useRuntimeEvents.ts`)
- Build & Proxy Configuration: VERIFIED (`frontend/vite.config.ts`, `vercel.json`, `package.json`)

---

## 2. Component Hierarchy & Navigation Model

### 2.1 View Switching Architecture

Rather than utilizing an external router library (e.g., `react-router-dom`), navigation is managed via top-level application state in `frontend/src/App.tsx`:

```tsx
type ActiveView = "chat" | "command-center" | "plugins" | "settings";

```

Navigation transitions are executed inside `Layout.tsx`, rendering one of four views:

* **`ChatWindow`:** Active conversation interface, session history drawer, and streaming execution timeline.
* **`CommandCenterPage`:** Live telemetry dashboard displaying active goals, execution latency, and event stream.
* **`PluginsPage`:** Plugin catalog, health checks, execution metrics, and manual invocation modals.
* **`Settings`:** Backend endpoint URLs, model selectors, and theme configuration.

---

## 3. Dual Streaming & Transport Mechanics

### 3.1 Chat Streaming (Server-Sent Events)

* **Endpoint:** `POST /api/chat/stream`
* **Client Handler:** `api.streamChat(message, sessionId, onChunk, onEvent, onComplete, onError)` in `frontend/src/services/api.ts`.
* **Protocol:** Raw chunk streaming via `ReadableStreamDefaultReader` over HTTP `POST`.
* **Protocol Demultiplexing:**
* Chunks starting with `__EXECUTION_EVENT__{...}` are parsed as `ExecutionEvent` objects and dispatched to `onEvent()`.
* All other chunks represent generated tokens and are appended to `currentResponse` via `onChunk()`.



### 3.2 Command Center Telemetry (WebSockets)

* **Endpoint:** `/api/ws/runtime` (`ws://localhost:8000/api/ws/runtime`)
* **Client Class:** `RuntimeWebSocket` (`frontend/src/services/websocket.ts`).
* **Resilience:**
* **Keep-Alive:** Sends `ping` text frame every `20,000ms`.
* **Auto-Reconnect:** On disconnect, triggers reconnect after `2,000ms`, doubling up to a `30,000ms` cap.


* **Module-Level Event Buffer:**
* Incoming `RuntimeEvent` objects are written to a module-scoped array `eventBuffer` capped at 500 items via FIFO eviction (`eventBuffer.shift()`).
* Storing the buffer outside React component state ensures events are preserved when users switch between `/chat` and `/command-center`.



---

## 4. Frontend State & Hook Architecture

| Hook | Source File | Responsibilities | Scope |
| --- | --- | --- | --- |
| `useConversations` | `frontend/src/hooks/useConversations.ts` | Manages session list, active session ID, message history, and session deletion. | Per-component (shared via props in App) |
| `useRuntimeEvents` | `frontend/src/hooks/useRuntimeEvents.ts` | Subscribes to `runtimeSocket`, synchronizes with module-level `eventBuffer`, exposes `events` array and `connectionStatus`. | Component lifecycle; syncs with global buffer |
| `useCommandCenter` | `frontend/src/hooks/useCommandCenter.ts` | Computes derived metrics (active, completed, failed goals; tool call frequency; execution timeline). | Derived from `useRuntimeEvents` |

```