# ADR-0006: Legacy and Duplicate Code Deprecation & Retirement Strategy

## Status
ACCEPTED

## Date
2025-02-15

## Context
During baseline evaluation, two severe split-brain code duplications were verified:
1. `backend/tools/` (dormant metadata registry) vs `backend/agent/tools/` (live executable registry) [D-007].
2. `backend/planner/` (dormant LLM planner) vs `backend/agent/planner/` (live regex planner) [D-010].

We must establish a clean, risk-mitigated deprecation and retirement process to eliminate duplicate maintenance burdens without causing unintended breaks in downstream callers or existing test fixtures.

## Considered Options

### Option A: Immediate Hard Deletion in Sprint T-MCP-01
- Delete `backend/tools/` and `backend/planner/` immediately.
- **Drawbacks**: Violates the T-MCP-01 policy (Architecture Evaluation only; zero unapproved runtime modifications); risks breaking import paths in unmerged branches.

### Option B: Leave Both Directories Indefinitely
- Keep all duplicate files in perpetuity without deprecation notices.
- **Drawbacks**: Causes ongoing developer confusion, architectural drift, and accidental imports of broken/dormant modules.

### Option C: Two-Phase Deprecation and Aliasing (Accepted)
- **Phase 1 (Sprint T-MCP-02)**:
  - Consolidate authoritative logic into `backend/agent/tools/` and `backend/agent/planner/`.
  - Place deprecation warnings (`warnings.warn(..., DeprecationWarning)`) in legacy files in `backend/tools/` and `backend/planner/`.
  - Re-export authoritative classes through legacy modules as backward-compatible aliases where feasible.
- **Phase 2 (Sprint T-MCP-04)**:
  - Verify all internal references, tests, and documentation point exclusively to `backend/agent/`.
  - Safely remove deprecated legacy directories (`backend/tools/`, `backend/planner/`).

## Decision
We adopt **Option C: Two-Phase Deprecation and Aliasing**.

### Retirement Lifecycle Table:
| Component | Current State | Phase 1 Action (T-MCP-02) | Phase 2 Action (T-MCP-04) |
| :--- | :--- | :--- | :--- |
| `backend/tools/tool_registry.py` | Dormant duplicate registry | Add `DeprecationWarning`; alias to `backend.agent.tools.registry.ToolRegistry` | Delete file & directory |
| `backend/tools/metadata.py` | Standalone metadata class | Migrate schema definitions to `backend.agent.tools.base.ToolDescriptor` | Delete file |
| `backend/planner/intelligent_planner.py` | Incompatible dormant planner | Refactor into `backend/agent/planner/hybrid_planner.py`; deprecate old path | Delete file |
| `tests/test_planner_sprint32.py` | Unisolated standalone script | Isolate into standard pytest function in `backend/tests/` | Delete root script |

## Consequences

### Positive
- Zero breaking changes for existing imports during the transition period.
- Clear compiler/linter feedback guiding developers to authoritative modules.
- Clean, uncluttered final repository structure after Phase 2.

### Negative
- Requires maintaining temporary compatibility shims across Sprints T-MCP-02 and T-MCP-03.

## Compliance & Verification
- Unit test suite will verify deprecation warnings are emitted when legacy paths are imported.
- Repository linters will fail CI if new code imports from deprecated paths.