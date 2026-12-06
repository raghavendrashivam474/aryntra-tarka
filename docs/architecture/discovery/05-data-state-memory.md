# Phase 4: Data, State & Memory Architecture Discovery

## 1. Executive Summary & Evidence Classification

The Aryntra Tarka data and memory architecture separates durable conversation history from transient execution and caching state. Durable storage uses an embedded SQLite database, while session history, tool execution results, cross-plugin entities, and runtime events are maintained in transient in-memory structures.

**Evidence Status:**
* SQLite Storage & Schema: VERIFIED (`backend/core/database.py`)
* SQLite Persistence Service: VERIFIED (`backend/agent/memory/persistence.py`)
* In-Memory Conversation Memory: VERIFIED (`backend/agent/memory/conversation.py`)
* Transient Request & Shared Context: VERIFIED (`backend/agent/runtime/execution_context.py`, `backend/runtime/context/shared_context.py`)
* Event Bus In-Memory Buffering: VERIFIED (`backend/agent/runtime/event_bus.py`, `backend/agent/runtime/events.py`)
* In-Memory Cache Subsystem: VERIFIED (`backend/runtime/cache/cache.py`, `backend/runtime/cache/memory_cache.py`)

---

## 2. Durable Storage Architecture (SQLite)

### 2.1 Database Configuration & Connection Lifecycle (`backend/core/database.py`)

* **Engine:** Embedded SQLite (`sqlite3` standard library).
* **Database File:** Configurable via `SQLITE_DB_PATH` environment variable; defaults to `tarka.db` at application root.
* **Connection Pattern:** Per-query synchronous connection creation (`get_db_connection()`) and explicit closure (`conn.close()`). No connection pooling.
* **Row Factory:** Configured with `sqlite3.Row` for dictionary-style attribute access.
* **Pragma Settings:** No pragmas are configured. Write-Ahead Logging (`PRAGMA journal_mode=WAL;`), busy timeouts (`PRAGMA busy_timeout`), and foreign key enforcement (`PRAGMA foreign_keys=ON;`) are absent.

### 2.2 Schema Definition

```sql
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_session ON messages(session_id);

```

### 2.3 Persistence Operations (`backend/agent/memory/persistence.py`)

The `ConversationPersistence` class provides static methods:

* `save_message(session_id, role, content)`: Inserts a single message record.
* `load_history(session_id)`: Retrieves all messages for a session ordered by `timestamp ASC`. Does not apply a SQL `LIMIT` clause.
* `list_sessions()`: Groups by `session_id`, extracting message count, maximum timestamp (`updated_at`), and a preview string (first user message up to 60 characters).
* `delete_session(session_id)`: Deletes all message rows matching `session_id`.

---

## 3. In-Memory Session Memory (`backend/agent/memory/conversation.py`)

### 3.1 Structure & Sliding Window

* **Class:** `ConversationMemory`.
* **Default Capacity:** `max_messages = 20` (corresponding to 10 user-assistant dialogue exchanges).
* **Eviction Strategy:** FIFO sliding window. When `len(_history) > max_messages`, the oldest message at index `0` is popped (`_history.pop(0)`).
* **Prompt Injection:** `build_context_string()` compiles messages into plain text:

```text
User: <message>
Assistant: <response>

```

### 3.2 Hydration Mechanism in `AgentRuntime`

On every incoming user request (`process` or `process_stream`):

1. `AgentRuntime._build_session_memory(session_id)` is invoked.
2. It fetches all rows for `session_id` from SQLite via `ConversationPersistence.load_history(session_id)`.
3. It iterates over every historical message, replaying them into `ConversationMemory(max_messages=20)`.
4. If a session has accumulated 500 messages in SQLite, all 500 are read into Python memory, causing 480 evictions, leaving the most recent 20 messages in the active memory buffer.

---

## 4. Transient State & Execution Scoping

| State Component | Storage Medium | Scope & Lifetime | Eviction / Cleanup Policy |
| --- | --- | --- | --- |
| `messages` table | SQLite file (`tarka.db`) | Durable across process restarts | Explicit deletion via `DELETE /api/chat/sessions/{id}` |
| `ConversationMemory` | In-memory Python list | Instantiated per request; discarded after response | Capped at 20 messages (FIFO) |
| `ExecutionContext` | In-memory object | Request lifecycle (`process` / `process_stream`) | Garbage collected after response completion |
| `SharedContext` | In-memory dict | Request lifecycle (`self.shared` in `ExecutionContext`) | Garbage collected with `ExecutionContext` |
| `RuntimeCache` | In-memory nested dict | Process lifetime (`cache` module singleton) | Monotonic TTL lazy eviction + explicit delete |
| `EventBus._history` | In-memory list | Process lifetime (`EventBus` singleton) | Unbounded; cleared via explicit `clear_history()` |
| Frontend Event Buffer | In-memory TypeScript array | Browser session tab lifetime (`eventsBuffer` in hook) | Capped at 500 events (FIFO) |

---

## 5. Concurrency, Locking & Thread Safety

### 5.1 SQLite Under Concurrency

* `sqlite3` in standard rollback journal mode locks the entire database file during writes.
* Because `save_message()` is synchronous and called within async FastAPI request handlers, concurrent write operations can block the asyncio event loop or encounter SQLite lock contention (`OperationalError: database is locked`).

### 5.2 Thread-Safe Structures

* **`EventBus`:** Synchronized using `threading.Lock()`. Handlers are invoked within a `try-except` block so observer failures cannot abort execution.
* **`ExecutionContext` / `SharedContext`:** Explicitly documented as not thread-safe. Thread isolation is achieved by creating a fresh instance per execution run.

---

## 6. Architectural Discrepancies & Bottlenecks

### `D-011`: Unbounded Session Query Loading (VERIFIED)

`ConversationPersistence.load_history()` retrieves the entire history of a session from SQLite (`SELECT ... WHERE session_id = ? ORDER BY timestamp ASC`) without a `LIMIT` clause, relying on client-side popping in `ConversationMemory`. As sessions grow, query latency and memory consumption scale linearly.

### `D-012`: Default SQLite Concurrency Limitations (VERIFIED)

The SQLite connection does not configure WAL mode (`PRAGMA journal_mode=WAL`), busy timeouts, or asynchronous disk I/O (e.g., via `aiosqlite`). Under concurrent multi-user workloads, file lock contention may trigger write failures.

### `D-013`: Redundant DDL Table Checks (VERIFIED)

Every operation in `ConversationPersistence` (`save_message`, `load_history`, `list_sessions`, `delete_session`) invokes `init_db()`, executing `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS` before every SQL query.

### `D-014`: Unbounded In-Memory Event Growth (VERIFIED)

`EventBus._history` stores every `RuntimeEvent` emitted across all requests indefinitely in process memory without an automated eviction or max-size cap.

```