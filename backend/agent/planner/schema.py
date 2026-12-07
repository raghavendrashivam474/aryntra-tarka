"""
agent/planner/schema.py
Alias for schemas.py per ADR-0001 specification.
"""
from backend.agent.planner.schemas import ExecutionPlan, ExecutionPlanStep

__all__ = ["ExecutionPlan", "ExecutionPlanStep"]
