"""
backend/tests/test_execution_plan_schemas.py
Verification test suite for Task 3: Unified ExecutionPlan & ExecutionPlanStep schemas.
"""
import pytest
from backend.agent.planner.schemas import ExecutionPlan, ExecutionPlanStep
from backend.agent.planner.schema import ExecutionPlan as AliasedExecutionPlan


class TestExecutionPlanSchemas:
    def test_execution_plan_step_defaults(self):
        step = ExecutionPlanStep(tool_name="calculator", parameters={"expression": "1 + 1"})
        assert step.tool_name == "calculator"
        assert step.parameters == {"expression": "1 + 1"}
        assert step.step_id == ""
        assert step.dependencies == []
        assert step.description is None

    def test_execution_plan_step_backward_compatibility_aliases(self):
        step = ExecutionPlanStep(
            step_id="step_1",
            tool_name="datetime",
            parameters={},
            dependencies=["step_0"],
            description="Get current time",
        )
        assert step.tool == "datetime"
        assert step.id == "step_1"

    def test_execution_plan_backward_compatibility_plan_property(self):
        step = ExecutionPlanStep(step_id="1", tool_name="weather", parameters={"location": "Tokyo"})
        plan = ExecutionPlan(
            steps=[step],
            query="Weather in Tokyo",
            fast_path=True,
            tool_name="weather",
            parameters={"location": "Tokyo"},
            reasoning="Found weather intent",
        )
        assert plan.plan == plan.steps
        assert len(plan.plan) == 1
        assert plan.step_at(0) == step
        assert plan.step_at(1) is None

    def test_serialization_roundtrip(self):
        step = ExecutionPlanStep(
            step_id="s1",
            tool_name="calculator",
            parameters={"expression": "2 * 3"},
            dependencies=[],
        )
        plan = ExecutionPlan(
            steps=[step],
            query="calculate 2 * 3",
            fast_path=True,
            reasoning="Math operation",
        )
        data = plan.to_dict()
        assert data["query"] == "calculate 2 * 3"
        assert data["fast_path"] is True
        assert len(data["steps"]) == 1
        assert data["steps"][0]["tool_name"] == "calculator"

        restored = ExecutionPlan.from_dict(data)
        assert restored.query == plan.query
        assert restored.fast_path == plan.fast_path
        assert len(restored.steps) == 1
        assert restored.steps[0].tool_name == "calculator"
        assert restored.steps[0].parameters == {"expression": "2 * 3"}

    def test_from_dict_legacy_compatibility(self):
        legacy_data = {
            "plan": [
                {"id": 1, "tool": "datetime", "parameters": {}},
                {"id": 2, "tool": "calculator", "parameters": {"expression": "4 * 4"}, "dependencies": [1]},
            ],
            "reasoning": "multi-step",
        }
        plan = ExecutionPlan.from_dict(legacy_data)
        assert len(plan.steps) == 2
        assert plan.steps[0].step_id == "1"
        assert plan.steps[0].tool_name == "datetime"
        assert plan.steps[1].dependencies == ["1"]

    def test_schema_alias_import(self):
        assert AliasedExecutionPlan is ExecutionPlan
