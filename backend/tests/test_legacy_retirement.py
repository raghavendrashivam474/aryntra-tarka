"""
backend/tests/test_legacy_retirement.py
T-MCP-04 (ADR-0006 Phase 2) — Legacy retirement verification.

The Phase 1 deprecation shims (backend/tools/*, backend/planner/
intelligent_planner.py) were retired in this sprint. The four original
deprecation-warning tests were retired together WITH the shims they
verified (documented in 07-legacy-migration-report.md) and replaced
with these retirement checks — the legacy surface must stay gone and
the canonical subsystem must remain authoritative.
"""
import importlib
import sys

import pytest

_RETIRED_MODULES = [
    "backend.tools.tool_registry",
    "backend.tools.metadata",
    "backend.tools.tool_metadata",
    "backend.planner.intelligent_planner",
]


@pytest.mark.parametrize("module_name", _RETIRED_MODULES)
def test_retired_module_is_not_importable(module_name: str):
    """Each retired legacy module must no longer be importable."""
    sys.modules.pop(module_name, None)
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module(module_name)


def test_backend_tools_directory_removed():
    """The backend/tools package itself must be gone."""
    sys.modules.pop("backend.tools", None)
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("backend.tools")


def test_canonical_subsystem_remains_authoritative():
    """The canonical tool subsystem must remain intact and authoritative."""
    from backend.agent.tools.registry import ToolRegistry
    from backend.agent.tools.base import (
        BaseTool,
        PermissionDeniedError,
        RiskLevel,
        ToolDescriptor,
        ToolError,
    )
    registry = ToolRegistry()
    assert registry.list_tools() == []
    desc = ToolDescriptor(name="x", description="x")
    assert desc.source == "native"
    assert RiskLevel.READ_ONLY.value == "read_only"
    assert issubclass(PermissionDeniedError, ToolError)


def test_planner_package_no_longer_exports_intelligent_planner():
    """backend.planner must not advertise the retired planner."""
    import backend.planner as pkg
    assert "IntelligentPlanner" not in getattr(pkg, "__all__", [])
    assert not hasattr(pkg, "IntelligentPlanner")


def test_active_planner_subpackages_still_importable():
    """Actively consumed subpackages must remain intact after retirement."""
    from backend.planner.goal_decomposer import GoalDecomposer  # noqa: F401
    from backend.planner.models.goal import Goal  # noqa: F401
    from backend.planner.normalizers.expression_normalizer import (  # noqa: F401
        normalize_expression,
    )
    from backend.planner.execution_plan import ExecutionPlan  # noqa: F401
