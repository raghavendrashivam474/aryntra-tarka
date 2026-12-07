"""
backend/tests/test_tool_registry_schemas.py
Verification test suite for Task 2: Unified ToolRegistry Schema APIs.
"""
import pytest
from backend.agent.tools.base import BaseTool, RiskLevel, ToolDescriptor, ToolError
from backend.agent.tools.calculator import CalculatorTool
from backend.agent.tools.datetime_tool import DateTimeTool
from backend.agent.tools.filesystem import FileSystemTool
from backend.agent.tools.registry import ToolRegistry


class TestToolRegistrySchemas:
    @pytest.fixture
    def registry(self) -> ToolRegistry:
        reg = ToolRegistry()
        reg.register(CalculatorTool())
        reg.register(DateTimeTool())
        reg.register(FileSystemTool())
        return reg

    def test_get_tool_schema_individual(self, registry: ToolRegistry):
        schema = registry.get_tool_schema("calculator")
        assert isinstance(schema, ToolDescriptor)
        assert schema.name == "calculator"
        assert schema.risk_level == RiskLevel.READ_ONLY
        assert "expression" in schema.parameters["properties"]

    def test_get_tool_schema_missing_raises_tool_error(self, registry: ToolRegistry):
        with pytest.raises(ToolError) as exc_info:
            registry.get_tool_schema("nonexistent_tool")
        assert "not found" in str(exc_info.value)

    def test_get_all_tool_schemas(self, registry: ToolRegistry):
        schemas = registry.get_all_tool_schemas()
        assert len(schemas) == 3
        names = [s.name for s in schemas]
        assert names == ["calculator", "datetime", "filesystem"]

    def test_get_tool_schemas_alias(self, registry: ToolRegistry):
        schemas = registry.get_tool_schemas()
        assert len(schemas) == 3
        assert [s.name for s in schemas] == ["calculator", "datetime", "filesystem"]

    def test_get_schemas_by_names(self, registry: ToolRegistry):
        schemas = registry.get_schemas_by_names(["filesystem", "calculator"])
        assert len(schemas) == 2
        assert schemas[0].name == "filesystem"
        assert schemas[1].name == "calculator"

    def test_get_schemas_by_names_missing_raises_tool_error(self, registry: ToolRegistry):
        with pytest.raises(ToolError):
            registry.get_schemas_by_names(["calculator", "ghost"])

    def test_duplicate_registration_raises_value_error(self, registry: ToolRegistry):
        with pytest.raises(ValueError) as exc_info:
            registry.register(CalculatorTool())
        assert "already registered" in str(exc_info.value)
