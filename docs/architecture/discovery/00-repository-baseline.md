# 00 — Repository Baseline

| Property | Value |
|---|---|
| Project | Aryntra Tarka |
| Sprint | T-MCP-00 — Architecture Discovery & System Mapping |
| Inspection date | 2026-12-07 |
| Branch | investigation/t-mcp-00-architecture-discovery |
| HEAD inspected | f332f16 (tag: v1.7.0) |
| Remote | https://github.com/raghavendrashivam474/aryntra-tarka.git |
| Phase | Phase 0 — Repository Safety & Initial Reconnaissance |

## 1. Purpose and Evidence Labels

This document anchors the entire T-MCP-00 discovery effort to a specific repository state. Every later discovery document (01–14) must reference the commit recorded here.

- **VERIFIED** — confirmed directly in code, git, or command output during this sprint
- **DOCUMENTED** — claimed by project documentation, not yet independently verified
- **INFERRED** — reasonable interpretation; not established
- **UNKNOWN** — insufficient evidence at this time

## 2. Repository State (VERIFIED)

| Item | Value |
|---|---|
| Branch at sprint start | main |
| HEAD at sprint start | f332f16 = origin/main = tag v1.7.0 |
| Working tree at sprint start | clean |
| Discovery branch | investigation/t-mcp-00-architecture-discovery (created from f332f16) |
| Tags (newest first) | v1.7.0, v1.6.0, v1.5.1, v0.3.21, v0.3.20.1 |

Recent history (inspected window):

```text
9b8e06a (tag: v1.6.0) docs(engineering): establish engineering handbook
56435d7 feat(runtime): add performance and caching infrastructure
2821f43 feat(runtime): introduce execution scheduler and shared context
5be4679 feat(runtime): add plugin lifecycle management
f332f16 (tag: v1.7.0) docs(release): add v1.7.0 runtime foundation release notes
```

### 2.1 Working-Tree Change Introduced During Phase 0

README.md was modified by the project owner during Phase 0 (portfolio link update).

Left uncommitted in the working tree by owner choice. It must NOT be bundled into any T-MCP-00 commit - use targeted 'git add <file>' only from now on.

No other working-tree changes exist. No destructive git commands were executed. No release tags were modified.

## 3. Artifact, Secret and Generated-File Tracking (VERIFIED)

Checked paths: .env, .env.local, tarka.db, pyvenv.cfg, frontend/.env, frontend/.env.local, root venv (Lib/, Scripts/).

None of the checked files (.env, .env.local, tarka.db, pyvenv.cfg, frontend/.env*) are tracked in git.
- Root virtual environment (Lib/, Scripts/) is NOT tracked in git.

Ignore rules matched:

- .gitignore:16:.env	.env
- .gitignore:17:.env.local	.env.local
- .gitignore:49:tarka.db	tarka.db

configs/, knowledge/ and scripts/ contain no tracked files (empty directories in the working tree).

Security impact of any tracked secret files is assessed in Phase 5 (07-security-assessment.md).

## 4. Repository Structure (VERIFIED — presence only; usage NOT established)

Top level:

```
backend/ frontend/ docs/ tests/ tools/ configs/(empty) knowledge/(empty) scripts/(empty)
.env .env.example .gitignore .gitattributes render.yaml requirements.txt tarka.db
CHANGELOG.md CONTRIBUTING.md LICENSE README.md SPRINT_v1.5.2_RELEASE_NOTES.md

Python venv at repository root (pyvenv.cfg, Lib/, Include/, Scripts/)
```


### 4.1 Backend inventory

Multiple coexisting module generations are present. Existence is VERIFIED; which generation actually serves live requests is the central Phase 2/3 question.

| Tree | Contents (abridged) | Status |
|---|---|---|
| backend/agent/ | runtime/ (runtime.py, plan_executor, event_bus, goal_queue, recovery_engine, response_composer, result_registry, variable_resolver, observability/), planner/, tools/ (registry, plugin_adapter, plugin_bootstrap), services/, memory/ (conversation, persistence), schemas/ | INFERRED sprint-3.x generation |
| backend/planner/ | intelligent_planner, intent_classifier, goal_decomposer, execution_plan, prompt_builder, tool_metadata, expression_normalizer + normalizers/expression_normalizer (second copy), models/goal | INFERRED planner generation |
| backend/runtime/ | cache/, context/, execution/, integrations/, performance/, plugins/ | DOCUMENTED v1.7.0 Runtime Foundation |
| backend/plugins/ | calculator/, filesystem/, weather/ (open-meteo providers) | DOCUMENTED |
| backend/providers/ | llm/ (base, ollama), embeddings/ (base, ollama) | presence VERIFIED |
| backend/tools/ | tool_registry.py, tool_metadata.py | second registry/metadata location |
| backend/api/ | routes/ (chat, health, plugins, runtime_ws), version.py | HTTP surface |
| backend/core/ | database.py | presence VERIFIED |
| backend/reasoning/, backend/retrieval/, backend/models/ | __init__.py only (empty placeholder packages) | VERIFIED empty |
| tests | root tests/ (sprint-numbered), backend/agent/runtime/tests, backend/planner/tests, backend/tests, tests/observability | multiple generations |

### 4.2 Frontend inventory

- Entry: src/main.tsx → src/App.tsx
- Routes: / (ChatWindow), /plugins, /settings, /command-center (fullscreen, no Layout wrapper)
- Components: chat set (ChatWindow, ChatInput, MessageBubble, ToolBadge, TypingIndicator, MarkdownRenderer...) + CommandCenter/ (Dashboard, EventLog, GoalCard, GoalDetailsDrawer, MetadataPanel, SummaryPanel, Timeline, ToolPanel)
- Hooks: useCommandCenter, useConversations, useRuntimeEvents, useTheme
- Services: api.ts, websocket.ts
- Types: index.ts, plugins.ts, runtime.ts

## 5. Entry Points Identified (VERIFIED)

backend/main.py:

- FastAPI app built from settings; docs at /docs and /redoc.
- Lifespan initialises RuntimeHttpClient on startup and closes it on shutdown — first VERIFIED data point that the v1.7.0 performance framework is wired into the live application lifecycle.
- CORS: localhost/127.0.0.1 on ports 3000 and 5173.
- Routers: api_router at /api (expected: chat, health, plugins, runtime_ws — to be confirmed in Phase 1) + /api/version.
- backend/api/version.py hard-codes APP_VERSION "1.0.0" and SPRINT "3.11".

frontend/src/main.tsx renders App inside StrictMode; App.tsx defines the router (see 4.2).

## 6. Documentation Inventory (DOCUMENTED)

- docs/ARCHITECTURE.md — v1.0.0-era specification (~1128 lines): six-layer model, request lifecycle, data flow, persistence, "Why Server-Sent Events", "Why Rule-Based Planning".
- docs/CONSTITUTION.md — ten engineering principles (runtime stability, plugins over modifications, external dependency isolation...).
- docs/engineering/ — handbook (standards, patterns, playbooks, lessons, templates, reviews) + RELEASE_v1.7.0.md, which claims the runtime flow: Planner → Execution Scheduler → Shared Context → Plugin Manager → Plugin → Runtime Cache → Integration Client → HTTP Client → External API.
- docs/sprints/, docs/BACKLOG.md, docs/DEPLOYMENT.md, docs/ROADMAP.md, CHANGELOG.md.

## 7. Phase 0 Discrepancy Register

| ID | Finding | Evidence | Label |
|---|---|---|---|
| D-001 | Version drift: README v1.0.0, ARCHITECTURE.md v1.0.0, api/version.py 1.0.0/sprint-3.11 vs repo tag v1.7.0 | README.md; ARCHITECTURE.md footer; backend/api/version.py; git tag | VERIFIED |
| D-002 | Documented backend structure (persistence/, memory/, services/ at backend root; six layers) does not match actual tree (agent/memory, agent/services, core/database, plus undocumented agent/, runtime/, plugins/ trees) | ARCHITECTURE.md Project Structure vs file tree | VERIFIED |
| D-003 | Docs claim SSE streaming; code contains runtime_ws.py + websocket.ts | ARCHITECTURE.md; file tree | INFERRED — both may exist (chat SSE vs runtime WS); verify Phase 1 |
| D-004 | "Stateless API" principle vs runtime-owned plugin instances, caches, lifecycle state | ARCHITECTURE.md vs v1.7.0 release notes | UNKNOWN — Phase 3 |
| D-005 | README roadmap lists Plugin System as planned; plugins shipped since v1.5.x | README.md roadmap vs backend/plugins/ | VERIFIED |
| D-006 | requirements.txt duplicated at root and backend/ with identical content | both files | VERIFIED |
| D-007 | Parallel module generations: agent/planner vs planner/, agent/tools vs tools/, agent/runtime vs runtime/; duplicate expression_normalizer inside backend/planner | file tree | VERIFIED existence; authority UNKNOWN — Phases 2–3 |
| D-008 | Artifact/secret hygiene: .env, tarka.db, root venv at repo root — tracking status recorded in section 3 | git ls-files / check-ignore | VERIFIED status; impact assessed Phase 5 |
| D-009 | reasoning/, retrieval/ are empty placeholder packages | file tree | VERIFIED |
| D-010 | "Why Rule-Based Planning" (ARCHITECTURE.md) vs "Intelligent Planner" module and LLM-centric historical baseline | ARCHITECTURE.md Technology Decisions vs module names | INFERRED — verify Phase 2 |

## 8. Investigation Plan

| Phase | Focus | Planned output |
|---|---|---|
| 1 | Application architecture: full route wiring, request tracing, frontend API client | 01-application-architecture.md |
| 2 | Intelligence pipeline: which planner, plan format, tool selection, response composition | 02-intelligence-architecture.md |
| 3 | Runtime & capabilities: scheduler, shared context, registries, plugin lifecycle, integrations — and which live paths actually use v1.7.0 infrastructure | 03-runtime-architecture.md, 04-capability-ecosystem.md |
| 4 | Data, cache, configuration | 05-data-architecture.md, 06-integration-architecture.md |
| 5 | Security, performance, testing | 07, 08, 09 |
| 6 | Deployment, dependencies | 10, 11 |
| 7 | Reconciliation | 12, 13, 14 + FINAL-ARCHITECTURE-REPORT.md |

Priority verification for Phase 3: the v1.7.0 release-notes diagram claims Planner → Execution Scheduler → Shared Context → Plugin Manager. Confirm in code whether the live request path actually routes through backend/runtime/execution/scheduler.py, or whether execution remains inside backend/agent/runtime/plan_executor.py.

## 9. Unresolved Questions

1. Which runtime serves live requests: agent/runtime or runtime/ (or both, in different flows)?
2. Which planner is authoritative: planner/intelligent_planner.py or agent/planner/planner.py?
3. Which streaming transports are actually used (SSE, WebSocket, or both for different features)?
4. Do backend/tools/ and backend/agent/tools/ both register tools — and into which registry?
5. Is the v1.7.0 scheduler adopted by the live execution path, or only by plugins?
6. Is planning rule-based, LLM-based, or hybrid? (D-010)

## 10. Files Examined During Phase 0

README.md; docs/ARCHITECTURE.md (heading outline, lines 1–130, extension-guide tail); docs/CONSTITUTION.md; docs/engineering/README.md; docs/engineering/RELEASE_v1.7.0.md; backend/main.py; backend/api/version.py; frontend/src/main.tsx; frontend/src/App.tsx; file trees of backend/, frontend/src/, docs/, tests/, tools/; root and backend requirements.txt; frontend/package.json; git metadata (status, branch, log, tags, remote, rev-parse).
