"""
agent/planner/schemas.py
Unified canonical execution plan schemas for Aryntra Tarka.

T-MCP-02 (ADR-0001 / Task 3):
    Reconciles the live ExecutionPlanStep/ExecutionPlan with dormant
    PlanStep/ExecutionPlan. Provides backward-compatibility aliases:
    - ExecutionPlanStep.tool -> tool_name
    - ExecutionPlanStep.id   -> step_id
    - ExecutionPlan.plan     -> steps
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ExecutionPlanStep:
    """
    Represents an atomic step within an ExecutionPlan.
    May represent a native tool invocation or an MCP remote tool call.
    """
    step_id: str = ""
    tool_name: str = ""
    parameters: dict[str, Any] = field(default_factory=dict)
    dependencies: list[str] = field(default_factory=list)
    description: Optional[str] = None

    # Backward compatibility aliases for dormant planner / evaluation tests
    @property
    def tool(self) -> str:
        return self.tool_name

    @property
    def id(self) -> str:
        return self.step_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_id": self.step_id,
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "dependencies": self.dependencies,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExecutionPlanStep:
        return cls(
            step_id=str(data.get("step_id") or data.get("id") or ""),
            tool_name=data.get("tool_name") or data.get("tool") or "",
            parameters=data.get("parameters") or {},
            dependencies=[str(d) for d in data.get("dependencies") or []],
            description=data.get("description"),
        )


@dataclass
class ExecutionPlan:
    """
    Represents an ordered execution plan containing one or more steps.
    Supports both Tier-1 deterministic fast-path and Tier-2 DAG plans.
    """
    steps: list[ExecutionPlanStep] = field(default_factory=list)
    query: str = ""
    fast_path: bool = False
    context: dict[str, Any] = field(default_factory=dict)
    tool_name: Optional[str] = None
    parameters: dict[str, Any] = field(default_factory=dict)
    reasoning: str = ""

    # Backward compatibility property for dormant planner tests
    @property
    def plan(self) -> list[ExecutionPlanStep]:
        return self.steps

    def step_at(self, index: int) -> Optional[ExecutionPlanStep]:
        if 0 <= index < len(self.steps):
            return self.steps[index]
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "steps": [s.to_dict() for s in self.steps],
            "query": self.query,
            "fast_path": self.fast_path,
            "context": self.context,
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "reasoning": self.reasoning,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExecutionPlan:
        raw_steps = data.get("steps") or data.get("plan") or []
        steps = [ExecutionPlanStep.from_dict(s) if isinstance(s, dict) else s for s in raw_steps]
        return cls(
            steps=steps,
            query=data.get("query", ""),
            fast_path=data.get("fast_path", False),
            context=data.get("context") or {},
            tool_name=data.get("tool_name"),
            parameters=data.get("parameters") or {},
            reasoning=data.get("reasoning", ""),
        )
