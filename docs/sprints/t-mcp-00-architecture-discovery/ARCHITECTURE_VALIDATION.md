# Sprint T-MCP-00 — Architecture Validation

## 1. Verified Architectural Invariants
Through direct code inspection across all layers, the following system invariants were verified as active in `v1.7.0`:

1. **Deterministic Tool Selection Invariant (`VERIFIED`)**:
   - In live execution, the LLM never selects tools or generates tool arguments. `Planner.plan()` deterministically matches regex patterns and extracts parameters before any LLM invocation occurs.
2. **Numerical Integrity Invariant (`VERIFIED`)**:
   - `CalculatorTool` evaluates expressions via safe AST parsing (`_safe_eval`) and returns exact numeric and formatted values. `ResponseComposer` injects mandatory `_NUMERICAL_INTEGRITY_RULES` forbidding the LLM from rounding, approximating, or recalculating tool outputs.
3. **Filesystem Sandboxing Invariant (`VERIFIED`)**:
   - `FileSystemTool` resolves target paths against `Path.cwd()` and blocks any path traversal outside the project root directory.
4. **Shared HTTP Pool Invariant (`VERIFIED`)**:
   - All plugin HTTP calls via `IntegrationClient` delegate to the singleton `RuntimeHttpClient` (`max_connections=100`, `max_keepalive_connections=20`, `http2=True`) managed by the FastAPI lifespan hook.
5. **Lazy Plugin Instantiation Invariant (`VERIFIED`)**:
   - `PluginLoader` registers plugin classes as factories in `PluginManager`. Plugin instances are instantiated and health-checked lazily upon retrieval (`manager.get(name)`).
6. **Request Context Isolation Invariant (`VERIFIED`)**:
   - Every call to `AgentRuntime.process()` or `process_stream()` creates a fresh `ExecutionContext` and `SharedContext` with a unique `request.id` UUID, destroyed upon request completion.

---

## 2. Reconciled Architectural Divergences
The validation audit resolved key architectural questions by distinguishing active production pathways from dormant or legacy modules:

| Component | Active Production Pathway (`VERIFIED`) | Dormant / Legacy Pathway (`VERIFIED`) |
| :--- | :--- | :--- |
| **Planner** | `backend/agent/planner/planner.py` | `backend/planner/intelligent_planner.py` |
| **Tool Registry** | `backend/agent/tools/registry.py` | `backend/tools/tool_registry.py` |
| **Calculator / Filesystem** | `backend/agent/tools/calculator.py`, `filesystem.py` | `backend/plugins/calculator/`, `backend/plugins/filesystem/` |
| **LLM Provider** | `backend/providers/llm/ollama.py` | Stale `xai.cpython-313.pyc` bytecode (source removed) |
| **Embedding Provider** | None linked in active runtime | `backend/providers/embeddings/ollama.py` |
