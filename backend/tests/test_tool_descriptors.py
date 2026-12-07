"""
backend/tests/test_tool_descriptors.py
Verification test suite for Task 1: JSON Schema Draft 7 Tool Descriptors.
"""
import pytest
from backend.agent.tools.base import BaseTool, RiskLevel, ToolDescriptor
from backend.agent.tools.calculator import CalculatorTool
from backend.agent.tools.datetime_tool import DateTimeTool
from backend.agent.tools.filesystem import FileSystemTool


def _validate_json_schema_draft7(schema: dict) -> None:
    assert isinstance(schema, dict), "Schema must be a dictionary"
    assert schema.get("type") == "object", "Root schema must be of type 'object'"
    assert "properties" in schema, "Schema must define 'properties'"
    assert isinstance(schema["properties"], dict), "'properties' must be a dict"
    assert "required" in schema, "Schema must define 'required'"
    assert isinstance(schema["required"], list), "'required' must be a list"


class TestToolDescriptors:
    def test_calculator_descriptor(self):
        tool = CalculatorTool()
        desc = tool.get_schema()
        assert isinstance(desc, ToolDescriptor)
        assert desc.name == "calculator"
        assert desc.risk_level == RiskLevel.READ_ONLY
        assert desc.timeout_seconds == 10.0
        _validate_json_schema_draft7(desc.parameters)
        assert "expression" in desc.parameters["properties"]
        assert desc.parameters["properties"]["expression"]["type"] == "string"
        assert "expression" in desc.parameters["required"]

    def test_datetime_descriptor(self):
        tool = DateTimeTool()
        desc = tool.get_schema()
        assert isinstance(desc, ToolDescriptor)
        assert desc.name == "datetime"
        assert desc.risk_level == RiskLevel.READ_ONLY
        assert desc.timeout_seconds == 5.0
        _validate_json_schema_draft7(desc.parameters)
        assert desc.parameters["required"] == []

    def test_filesystem_descriptor(self):
        tool = FileSystemTool()
        desc = tool.get_schema()
        assert isinstance(desc, ToolDescriptor)
        assert desc.name == "filesystem"
        assert desc.risk_level == RiskLevel.READ_ONLY
        _validate_json_schema_draft7(desc.parameters)
        assert "path" in desc.parameters["properties"]
        assert desc.parameters["properties"]["path"]["default"] == "."

    def test_custom_tool_default_descriptor(self):
        class CustomTool(BaseTool):
            @property
            def name(self) -> str:
                return "custom_tool"
            @property
            def description(self) -> str:
                return "A custom test tool"
            def execute(self, **kwargs) -> str:
                return "executed"

        tool = CustomTool()
        desc = tool.get_schema()
        assert desc.name == "custom_tool"
        assert desc.risk_level == RiskLevel.LOW_RISK
        assert desc.timeout_seconds == 30.0
        _validate_json_schema_draft7(desc.parameters)
