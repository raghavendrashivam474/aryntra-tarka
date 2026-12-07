"""
agent/tools/registry.py
Central authoritative tool registry for Aryntra Tarka.
T-MCP-02 (ADR-0002):
    Designated as the sole authoritative capability registry.
    Extended with schema discovery methods (get_tool_schema,
    get_all_tool_schemas, get_schemas_by_names) emitting standard
    JSON Schema Draft 7 ToolDescriptor objects.
T-MCP-04 (ADR-0003 / ADR-0009):
    Added unregister(), validate_input(), source-aware registration,
    and capability risk tier / HITL permission gating.
"""
import asyncio
from typing import Any, Awaitable, Callable, Optional

from backend.utils.logger import get_logger
from backend.agent.tools.base import (
    BaseTool,
    PermissionDeniedError,
    RiskLevel,
    ToolDescriptor,
    ToolError,
)

logger = get_logger(__name__)

# Async callback signature: (tool_name, parameters, risk_level) -> bool
ApprovalCallback = Callable[[str, dict[str, Any], RiskLevel], Awaitable[bool] | bool]


class ToolRegistry:
    """
    Registry that holds all available tools.
    Tools are stored by their name property.
    The registry is the single source of truth for tool lookup and capability discovery.
    """

    def __init__(
        self,
        approval_callback: Optional[ApprovalCallback] = None,
        enforce_approval: bool = False,
    ) -> None:
        self._tools: dict[str, BaseTool] = {}
        self._auto_approved: set[str] = set()
        self._approval_callback: Optional[ApprovalCallback] = approval_callback
        self._enforce_approval: bool = enforce_approval
        logger.debug("ToolRegistry initialised")

    # ------------------------------------------------------------------
    # Permission & HITL configuration (ADR-0009)
    # ------------------------------------------------------------------
    def set_approval_callback(
        self,
        callback: Optional[ApprovalCallback],
        enforce: bool = True,
    ) -> None:
        """Configure the human-in-the-loop approval callback."""
        self._approval_callback = callback
        self._enforce_approval = enforce

    def add_auto_approved(self, tool_name: str) -> None:
        """Whitelist a tool name for automatic approval."""
        self._auto_approved.add(tool_name)

    def remove_auto_approved(self, tool_name: str) -> None:
        """Remove a tool name from the auto-approval whitelist."""
        self._auto_approved.discard(tool_name)

    def is_auto_approved(self, tool_name: str) -> bool:
        """Return True if a tool is whitelisted for auto-approval."""
        return tool_name in self._auto_approved

    async def check_permission(
        self, name: str, params: dict[str, Any]
    ) -> bool:
        """
        Verify whether a tool is permitted to execute under ADR-0009.
        - READ_ONLY and LOW_RISK: allowed by default unless CRITICAL/HIGH_RISK.
        - HIGH_RISK and CRITICAL: require auto-approval or explicit approval_callback
          when enforce_approval is enabled (or always when callback is set).
        Raises:
            PermissionDeniedError: If execution is denied.
        """
        tool = self.get(name)
        schema = tool.get_schema()
        risk = schema.risk_level

        # Tier 0 (READ_ONLY) is always permitted
        if risk == RiskLevel.READ_ONLY:
            return True

        # Tier 1 (LOW_RISK) is permitted unless strict enforcement without whitelist
        if risk == RiskLevel.LOW_RISK:
            return True

        # Tier 2 (HIGH_RISK) & Tier 3 (CRITICAL)
        if name in self._auto_approved and risk != RiskLevel.CRITICAL:
            logger.info("Tool '%s' (risk=%s) auto-approved", name, risk.value)
            return True

        if self._approval_callback is not None:
            decision = self._approval_callback(name, params, risk)
            if asyncio.iscoroutine(decision):
                decision = await decision
            if not decision:
                raise PermissionDeniedError(
                    f"Permission denied for tool '{name}' (risk={risk.value})"
                )
            return True

        if self._enforce_approval or schema.source.startswith("mcp:"):
            raise PermissionDeniedError(
                f"Tool '{name}' has risk level '{risk.value}' and requires "
                "explicit human approval before execution."
            )

        return True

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
        """
        if name not in self._tools:
            logger.warning("Cannot unregister unknown tool: '%s'", name)
            return False
        del self._tools[name]
        self._auto_approved.discard(name)
        logger.info("Tool unregistered: '%s'", name)
        return True

    def unregister_by_source(self, source_prefix: str) -> int:
        """
        Remove all tools whose descriptor source starts with the given prefix.
        Returns the number of tools removed.
        """
        to_remove = [
            name for name, tool in self._tools.items()
            if tool.get_schema().source.startswith(source_prefix)
        ]
        for name in to_remove:
            del self._tools[name]
            self._auto_approved.discard(name)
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
        """
        try:
            descriptor = self.get_tool_schema(name)
        except ToolError as exc:
            return [str(exc)]

        errors: list[str] = []
        schema = descriptor.parameters
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        for req in required:
            if req not in params:
                errors.append(f"Missing required parameter: '{req}'")

        for key in params:
            if key not in properties:
                errors.append(f"Unknown parameter: '{key}'")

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
            return True
        if expected in ("integer", "number") and isinstance(value, bool):
            return False
        return isinstance(value, py_type)

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------
    async def execute(self, name: str, **kwargs: Any) -> str:
        """
        Find a tool by name, check permissions, and execute it.
        Supports both sync and async tools transparently.
        Returns:
            Tool output as a string.
        Raises:
            ToolError / PermissionDeniedError: If not found, denied, or fails.
        """
        tool = self.get(name)
        await self.check_permission(name, kwargs)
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
        """
        tool = self.get(name)
        await self.check_permission(name, kwargs)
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
