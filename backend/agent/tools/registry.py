"""
agent/tools/registry.py
Central authoritative tool registry for Aryntra Tarka.
T-MCP-02 (ADR-0002):
    Designated as the sole authoritative capability registry.
    Extended with schema discovery methods (get_tool_schema,
    get_all_tool_schemas, get_schemas_by_names) emitting standard
    JSON Schema Draft 7 ToolDescriptor objects.
T-MCP-04 (ADR-0003):
    Added unregister(), validate_input(), and source-aware
    registration for MCP tool lifecycle management.
"""
import asyncio
from typing import Any

from backend.utils.logger import get_logger
from backend.agent.tools.base import BaseTool, ToolDescriptor, ToolError

logger = get_logger(__name__)


class ToolRegistry:
    """
    Registry that holds all available tools.
    Tools are stored by their name property.
    The registry is the single source of truth for tool lookup and capability discovery.
    """

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}
        logger.debug("ToolRegistry initialised")

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------
    def register(self, tool: BaseTool) -> None:
        """
        Register a tool instance.
        Raises:
            ValueError: If a tool with the same name is already registered.
        """
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered.")
        self._tools[tool.name] = tool
        logger.info("Tool registered: '%s'", tool.name)

    def unregister(self, name: str) -> bool:
        """
        Remove a tool from the registry by name.
        Returns True if the tool was found and removed, False otherwise.
        Used by MCPClientManager when a server disconnects or
        a tool is removed from a live MCP server.
        """
        if name not in self._tools:
            logger.warning("Cannot unregister unknown tool: '%s'", name)
            return False
        del self._tools[name]
        logger.info("Tool unregistered: '%s'", name)
        return True

    def unregister_by_source(self, source_prefix: str) -> int:
        """
        Remove all tools whose descriptor source starts with the given prefix.
        Useful for cleaning up all tools from a disconnected MCP server.
        Returns the number of tools removed.
        """
        to_remove = [
            name for name, tool in self._tools.items()
            if tool.get_schema().source.startswith(source_prefix)
        ]
        for name in to_remove:
            del self._tools[name]
            logger.info("Tool unregistered (source=%s): '%s'", source_prefix, name)
        return len(to_remove)

    # ------------------------------------------------------------------
    # Lookup
    # ------------------------------------------------------------------
    def get(self, name: str) -> BaseTool:
        """
        Retrieve a tool by name.
        Raises:
            ToolError: If no tool with that name exists.
        """
        tool = self._tools.get(name)
        if tool is None:
            available = ", ".join(self._tools.keys()) or "none"
            raise ToolError(
                f"Tool '{name}' not found. Available: {available}"
            )
        return tool

    def list_tools(self) -> list[str]:
        """Return a sorted list of all registered tool names."""
        return sorted(self._tools.keys())

    def has_tool(self, name: str) -> bool:
        """Return True if a tool with this name is registered."""
        return name in self._tools

    # ------------------------------------------------------------------
    # Schema discovery
    # ------------------------------------------------------------------
    def get_tool_schema(self, name: str) -> ToolDescriptor:
        """
        Retrieve the JSON Schema Draft 7 ToolDescriptor for a registered tool.
        Raises:
            ToolError: If no tool with that name exists.
        """
        tool = self.get(name)
        return tool.get_schema()

    def get_all_tool_schemas(self) -> list[ToolDescriptor]:
        """Return a list of ToolDescriptors for all registered tools sorted by name."""
        return [self._tools[name].get_schema() for name in sorted(self._tools.keys())]

    def get_tool_schemas(self) -> list[ToolDescriptor]:
        """Alias for get_all_tool_schemas per ADR-0002."""
        return self.get_all_tool_schemas()

    def get_schemas_by_names(self, names: list[str]) -> list[ToolDescriptor]:
        """
        Retrieve ToolDescriptors for a list of tool names.
        Raises:
            ToolError: If any requested tool is not found.
        """
        return [self.get_tool_schema(name) for name in names]

    # ------------------------------------------------------------------
    # Input validation
    # ------------------------------------------------------------------
    def validate_input(self, name: str, params: dict[str, Any]) -> list[str]:
        """
        Validate parameters against the tool's JSON Schema Draft 7 descriptor.
        Returns a list of validation error strings (empty if valid).
        Uses basic structural checks without external jsonschema dependency.
        """
        try:
            descriptor = self.get_tool_schema(name)
        except ToolError as exc:
            return [str(exc)]

        errors: list[str] = []
        schema = descriptor.parameters
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        # Check required fields
        for req in required:
            if req not in params:
                errors.append(f"Missing required parameter: '{req}'")

        # Check for unknown parameters
        for key in params:
            if key not in properties:
                errors.append(f"Unknown parameter: '{key}'")

        # Basic type checks
        for key, value in params.items():
            if key in properties:
                expected_type = properties[key].get("type")
                if expected_type and not self._type_matches(value, expected_type):
                    errors.append(
                        f"Parameter '{key}' expected type '{expected_type}', "
                        f"got '{type(value).__name__}'"
                    )

        return errors

    @staticmethod
    def _type_matches(value: Any, expected: str) -> bool:
        """Basic JSON Schema type matching."""
        type_map = {
            "string": str,
            "integer": int,
            "number": (int, float),
            "boolean": bool,
            "array": list,
            "object": dict,
        }
        py_type = type_map.get(expected)
        if py_type is None:
            return True  # Unknown type — pass through
        return isinstance(value, py_type)

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------
    async def execute(self, name: str, **kwargs: Any) -> str:
        """
        Find a tool by name and execute it.
        Supports both sync and async tools transparently.
        Returns:
            Tool output as a string.
        Raises:
            ToolError: If the tool is not found or execution fails.
        """
        tool = self.get(name)
        logger.info("Executing tool: '%s' | params=%s", name, kwargs)
        try:
            result = tool.execute(**kwargs)
            if asyncio.iscoroutine(result):
                result = await result
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(
                f"Unexpected error in tool '{name}': {exc}"
            ) from exc
        logger.info("Tool '%s' completed successfully", name)
        return result

    async def execute_structured(self, name: str, **kwargs: Any) -> dict[str, Any]:
        """
        Execute a tool and return a structured dict result.
        Supports both sync and async tools transparently.
        If the tool implements execute_structured(), call it directly.
        Otherwise fall back to execute() and wrap the string result.
        Returns:
            Structured dict always.
        Raises:
            ToolError: If the tool is not found or execution fails.
        """
        tool = self.get(name)
        logger.info(
            "Executing tool (structured): '%s' | params=%s", name, kwargs
        )
        try:
            if hasattr(tool, "execute_structured"):
                result = tool.execute_structured(**kwargs)
                if asyncio.iscoroutine(result):
                    result = await result
                logger.info(
                    "Tool '%s' returned structured result | keys=%s",
                    name,
                    list(result.keys()),
                )
                return result
            else:
                raw = tool.execute(**kwargs)
                if asyncio.iscoroutine(raw):
                    raw = await raw
                logger.info("Tool '%s' fallback to string result", name)
                return {"result": raw, "formatted": raw}
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(
                f"Unexpected error in tool '{name}': {exc}"
            ) from exc
