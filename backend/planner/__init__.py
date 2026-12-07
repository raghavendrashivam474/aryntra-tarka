"""
backend.planner
===============
Planning layer package for Tarka.

T-MCP-04 (ADR-0006 Phase 2):
    backend.planner.intelligent_planner.py has been RETIRED.
    The authoritative planner is backend.agent.planner.hybrid_planner.HybridPlanner.

    This package retains actively consumed subpackages:
        - goal_decomposer   (consumed by backend/agent/runtime/runtime.py)
        - models.goal       (consumed by runtime.py, goal_queue.py)
        - normalizers       (consumed by backend/agent/planner/planner.py)
        - execution_plan / prompt_builder / tool_metadata
          (consumed by legacy Sprint 3.15 planner and its tests;
          retained pending future consolidation — see
          docs/sprints/t-mcp-04-tool-subsystem-unification/07-legacy-migration-report.md)
"""
from backend.planner.execution_plan import ExecutionPlan, PlanStep
from backend.planner.prompt_builder import build_planner_system_prompt

__all__ = [
    "ExecutionPlan",
    "PlanStep",
    "build_planner_system_prompt",
]
