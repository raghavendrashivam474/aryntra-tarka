# Phase 7C: Technical Debt & Architectural Friction Inventory

## 1. Executive Summary & Evidence Classification

Over successive iterative development sprints (from Sprint 0 through Sprint 3.21 and v1.7.0), architectural additions were layered alongside earlier patterns, creating parallel module structures, duplicate files, and dormant codepaths.

**Evidence Status:**
* Parallel Modules & Registries: VERIFIED (`backend/agent/` vs `backend/runtime/` vs `backend/planner/` vs `backend/tools/`)
* Duplicate Tool Implementations: VERIFIED (`backend/plugins/` vs `backend/agent/tools/`)
* Dormant Subsystems: VERIFIED (`backend/models/`, `backend/reasoning/`, `backend/retrieval/`, `backend/planner/intelligent_planner.py`, `backend/providers/embeddings/ollama.py`)
* Test Directory Fragmentation: VERIFIED (`tests/`, `backend/tests/`, `backend/planner/tests/`)

---

## 2. Technical Debt Categorization & Details

### 2.1 Parallel Architecture & Dual Registries (High Friction)

* **Tool Registries:**
  * `backend/agent/tools/registry.py`: The live `ToolRegistry` managing `BaseTool` / `PluginAdapter` instances and async execution.
  * `backend/tools/tool_registry.py`: A disconnected `ToolRegistry` storing rich `ToolMetadata` and prompt formatting for unlinked tools (`clipboard`, `password_generator`, `system_info`).
* **Planners:**
  * `backend/agent/planner/planner.py`: Live regex-based deterministic planner used in all production chat and streaming flows.
  * `backend/planner/intelligent_planner.py`: Dormant LLM-based planner equipped with intent classifiers and prompt builders, active only in isolated evaluation scripts.

### 2.2 Redundant Code & Duplicate Files (Medium Friction)

* **Duplicate Capability Implementations:**
  * `backend/plugins/calculator/tool.py` vs `backend/agent/tools/calculator.py`
  * `backend/plugins/filesystem/tool.py` vs `backend/agent/tools/filesystem.py`
  * `plugin_bootstrap.py` skips the `plugins/` versions because built-in `agent/tools/` implementations take precedence.
* **Duplicated Root Artifacts:**
  * `requirements.txt` at repo root is identical to `backend/requirements.txt`.
  * `pyvenv.cfg` and virtual environment folders exist in the workspace root.

### 2.3 Dormant & Stub Packages (Low Friction)

* `backend/models/`: Contains only empty `__init__.py`.
* `backend/reasoning/`: Contains only empty `__init__.py`.
* `backend/retrieval/`: Contains only empty `__init__.py`.
* `backend/providers/embeddings/ollama.py`: Fully functional Ollama embedding provider, but not integrated into any active runtime workflow.

### 2.4 Test Suite Fragmentation

* Tests are scattered across three directories without a centralized `pytest.ini`:
  * `tests/` (Integration and sprint regression tests)
  * `backend/tests/` (Planner unit test)
  * `backend/planner/tests/` (Goal decomposer unit test)

---

## 3. Prioritized Remediation Roadmap

* **Phase A (Registry & Capability Consolidation):** Unify `backend/agent/tools/` and `backend/tools/` into a single authoritative capability registry.
* **Phase B (Dormant Code Pruning):** Remove redundant plugin duplicates (`backend/plugins/calculator`, `backend/plugins/filesystem`) and retire unreferenced package stubs.
* **Phase C (Persistence Optimization):** Configure SQLite WAL mode and introduce query pagination (`LIMIT 20`) for session loading.
* **Phase D (Test Unification):** Add `pytest.ini` with unified test paths and automated CI workflows.