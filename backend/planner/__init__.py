"""
backend.planner
===============
Intelligent planning layer for Tarka.
T-MCP-04 (ADR-0006):
    Uses PEP 562 lazy __getattr__ for deprecated IntelligentPlanner so active
    subpackages (goal_decomposer, models, normalizers) do not trigger
    DeprecationWarning on package import.
"""
from typing import Any
from backend.planner.execution_plan import ExecutionPlan, PlanStep
from backend.planner.prompt_builder import build_planner_system_prompt

__all__ = [
    "IntelligentPlanner",
    "ExecutionPlan",
    "PlanStep",
    "build_planner_system_prompt",
]


def __getattr__(name: str) -> Any:
    if name == "IntelligentPlanner":
        from backend.planner.intelligent_planner import IntelligentPlanner
        return IntelligentPlanner
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
