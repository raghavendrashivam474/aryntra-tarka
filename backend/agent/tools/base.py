"""
agent/tools/base.py
Abstract base class for all agent tools.
T-MCP-02 (ADR-0002 / ADR-0009):
  Extended with JSON Schema Draft 7 ToolDescriptor, RiskLevel,
  and get_schema() for LLM tool calling and MCP compatibility.
T-MCP-04 (ADR-0003 / ADR-0009):
  Added `source` field to ToolDescriptor for provenance tracking
  and `PermissionDeniedError` for HITL gating.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class RiskLevel(str, Enum):
    """Capability risk classification tier per ADR-0009."""
    READ_ONLY = "read_only"
    LOW_RISK = "low_risk"
    HIGH_RISK = "high_risk"
    CRITICAL = "critical"


@dataclass
class ToolDescriptor:
    """
    Machine-readable capability descriptor adhering to JSON Schema Draft 7.
    Compatible with MCP tools/list input schemas and LLM function calling.
    """
    name: str
    description: str
    parameters: dict[str, Any] = field(default_factory=lambda: {
        "type": "object",
        "properties": {},
        "required": [],
    })
    risk_level: RiskLevel = RiskLevel.LOW_RISK
    timeout_seconds: float = 30.0
    source: str = "native"


class BaseTool(ABC):
    """
    Abstract tool interface.
    Subclass this to add any capability to the agent.
    """
    risk_level: RiskLevel = RiskLevel.LOW_RISK
    timeout_seconds: float = 30.0

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique tool identifier (lowercase, no spaces)."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Short description of what this tool does."""
        ...

    @abstractmethod
    def execute(self, **kwargs: Any) -> str:
        """
        Run the tool and return a plain-text result.
        Args:
            **kwargs: Tool-specific parameters.
        Returns:
            Result as a string, ready to be included in a prompt.
        Raises:
            ToolError: If execution fails.
        """
        ...

    def get_schema(self) -> ToolDescriptor:
        """
        Returns JSON Schema Draft 7 descriptor for LLM tool calling & MCP.
        Default implementation exposes an empty object schema.
        Override in subclasses to provide specific parameter schemas.
        """
        return ToolDescriptor(
            name=self.name,
            description=self.description,
            parameters={
                "type": "object",
                "properties": {},
                "required": [],
            },
            risk_level=self.risk_level,
            timeout_seconds=self.timeout_seconds,
        )


class ToolError(Exception):
    """Raised when a tool fails to execute."""


class PermissionDeniedError(ToolError):
    """
    Raised when execution of a HIGH_RISK or CRITICAL tool is rejected
    or lacks mandatory human approval (ADR-0009).
    Inherits from ToolError so existing runtime error handling catches it cleanly.
    """
