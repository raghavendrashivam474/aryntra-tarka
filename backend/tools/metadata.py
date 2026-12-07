# coding: utf-8
"""
backend/tools/metadata.py
DEPRECATED: Phase 1 Deprecation Shim (T-MCP-02 / ADR-0006).
Use backend.agent.tools.base.ToolDescriptor instead.
"""
import warnings

warnings.warn(
    "backend.tools.metadata is deprecated and will be removed in Phase 2 (T-MCP-04). "
    "Use backend.agent.tools.base.ToolDescriptor instead.",
    DeprecationWarning,
    stacklevel=2,
)

from backend.agent.tools.base import ToolDescriptor, RiskLevel
from backend.tools.tool_metadata import ToolMetadata, ToolParameter

__all__ = ["ToolDescriptor", "RiskLevel", "ToolMetadata", "ToolParameter"]
