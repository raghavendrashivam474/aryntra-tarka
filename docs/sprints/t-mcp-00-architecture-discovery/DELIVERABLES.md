# Sprint T-MCP-00 — Deliverables Inventory

## 1. Architecture Discovery Documents (`docs/architecture/discovery/`)
| # | File | Phase | Description |
| :--- | :--- | :--- | :--- |
| 00 | `00-repository-baseline.md` | Phase 0 | Git baseline, file inventory, hygiene audit, initial discrepancies. |
| 01 | `01-application-architecture.md` | Phase 1 | FastAPI entrypoints, routes, CORS, React 19 SPA boundaries. |
| 02 | `02-intelligence-architecture.md` | Phase 2 | Goal decomposition, regex planner vs dormant LLM planner, composer. |
| 03 | `03-runtime-architecture.md` | Phase 3A | `ExecutionScheduler` DAG engine, `SharedContext`, HTTP pool, TTL cache. |
| 04 | `04-capability-ecosystem.md` | Phase 3B | `BaseTool` built-ins, `PluginBase` SDK, `PluginManager` lifecycle, Weather plugin. |
| 05 | `05-data-state-memory.md` | Phase 4 | SQLite schema, `ConversationPersistence`, 20-message `ConversationMemory`. |
| 06 | `06-integration-architecture.md` | Phase 5A | `IntegrationClient`, `RetryPolicy`, `TimeoutPolicy`, response envelopes. |
| 07 | `07-provider-contracts.md` | Phase 5B | Open-Meteo Geocoding/Forecast APIs, Ollama LLM & Embedding providers. |
| 08 | `08-frontend-architecture.md` | Phase 6A | React views, hooks, SSE demultiplexing, WebSocket 500-event buffer. |
| 09 | `09-observability-operations.md` | Phase 6B | Logger, `EventBus`, fragmented test suites, Render/Vercel manifests. |
| 10 | `10-discrepancy-register.md` | Phase 7 | Reconciled register of 20 verified architectural discrepancies (`D-001`–`D-020`). |
| 11 | `11-security-analysis.md` | Phase 7A | Auth boundaries, CORS, AST math safety, filesystem path sandboxing. |
| 12 | `12-performance-analysis.md` | Phase 7B | HTTP/2 pooling, monotonic cache hit latency, SQLite lock/hydration analysis. |
| 13 | `13-technical-debt.md` | Phase 7C | Parallel registries, duplicate plugins, dormant stubs, remediation roadmap. |
| 14 | `14-mcp-readiness-assessment.md` | Phase 7D | MCP Tools/Resources/Prompts mapping, stdio/SSE transport fit, prerequisites. |
| 15 | `FINAL-ARCHITECTURE-REPORT.md` | Phase 7 | Consolidated capstone architectural report across all 7 phases. |

---

## 2. Editable Architecture Diagrams (`docs/architecture/diagrams/`)
| # | File | Phase | Diagram Scope |
| :--- | :--- | :--- | :--- |
| 01 | `application-flow.md` | Phase 1 | Frontend SPA to FastAPI REST, SSE, and WebSocket boundary flow. |
| 02 | `intelligence-pipeline.md` | Phase 2 | Goal decomposition, deterministic planning, scheduler, and LLM composition. |
| 03 | `runtime-execution.md` | Phase 3 | Runtime context layering, tool/plugin execution, cache, and HTTP pool. |
| 04 | `data-memory-flow.md` | Phase 4 | SQLite persistence, session hydration, sliding window, and in-memory state. |
| 05 | `provider-networking.md` | Phase 5 | Host network topology, Ollama daemon, and Open-Meteo HTTPS integration. |
| 06 | `frontend-observability.md` | Phase 6 | Dual SSE/WebSocket streaming, module event buffer, and `EventBus` telemetry. |
| 07 | `system-overview.md` | Phase 7 | Complete end-to-end multi-layer system architecture diagram. |
| 08 | `mcp-integration-target.md` | Phase 7 | Target MCP Server layer bridging MCP hosts to Tarka runtime core. |

---

## 3. Sprint Governance Package (`docs/sprints/t-mcp-00-architecture-discovery/`)
- `README.md`
- `EXECUTIVE_SUMMARY.md`
- `OBJECTIVES.md`
- `PRE_SPRINT_STATE.md`
- `IMPLEMENTATION.md`
- `ARCHITECTURE_VALIDATION.md`
- `DEFINITION_OF_DONE.md`
- `DELIVERABLES.md`
- `ENGINEERING_SIGNIFICANCE.md`
- `SPRINT_REPORT.md`
- Master Sprint Index: `docs/sprints/README.md`
