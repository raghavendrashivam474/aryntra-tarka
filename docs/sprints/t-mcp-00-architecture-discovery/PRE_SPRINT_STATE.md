# Sprint T-MCP-00 — Pre-Sprint State

## 1. Repository Baseline (`v1.7.0`)
At the start of Sprint T-MCP-00, the repository stood at commit `f332f16` (tagged `v1.7.0` — Layer 6 Plugin Lifecycle Framework).

### 1.1 Git & Working Tree Status
- **Branch**: `main` (tracking `origin/main`, up to date).
- **Working Tree**:
  - 1 modified file: `README.md` (owner portfolio URL updated to `https://raghav.live`).
  - Untracked local virtual environment folders (`Lib/`, `Scripts/`, `Include/`, `pyvenv.cfg`, `.venv/`), SQLite database (`tarka.db`), and environment files (`.env`, `frontend/.env.local`).
  - All local secret and database files verified as properly ignored by `.gitignore` and never committed to git history.

---

## 2. Pre-Sprint Architectural Ambiguities
Before this audit, several key aspects of the platform were ambiguous or inconsistently documented:
1. **Version Ambiguity**: `README.md`, `backend/api/version.py`, `backend/config/settings.py`, and `frontend/src/constants/version.ts` reported conflicting version numbers (`1.0.0`, `1.5.0`, `3.11`) despite git tags reaching `v1.7.0`.
2. **Planning Engine Confusion**: The repository contained two separate planning directories (`backend/agent/planner/` and `backend/planner/`), leaving it unclear whether LLM-based planning or deterministic regex planning was active in production.
3. **Tool Registry Duplication**: Two distinct `ToolRegistry` classes (`backend/agent/tools/registry.py` and `backend/tools/tool_registry.py`) coexisted with overlapping responsibilities.
4. **Directory Structure Drift**: `docs/ARCHITECTURE.md` referenced directory paths (`backend/persistence/`, `backend/memory/`, `backend/services/`) that did not match the actual filesystem layout.
5. **Streaming Transport Split**: Both Server-Sent Events (`/api/chat/stream`) and WebSockets (`/api/ws/runtime`) were present without a unified architectural specification explaining their division of labor.
