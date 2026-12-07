# coding: utf-8
"""
Tests for Phase 1 legacy module deprecation shims.
Verifies DeprecationWarning emission and API compatibility.
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import importlib
import warnings
import pytest


class TestLegacyDeprecationWarnings:
    def test_tool_registry_deprecation_warning(self):
        if 'backend.tools.tool_registry' in sys.modules:
            del sys.modules['backend.tools.tool_registry']
        with pytest.deprecated_call():
            mod = importlib.import_module('backend.tools.tool_registry')
        assert hasattr(mod, 'ToolRegistry')
        from backend.agent.tools.registry import ToolRegistry as AuthoritativeRegistry
        assert issubclass(mod.ToolRegistry, AuthoritativeRegistry)

    def test_metadata_deprecation_warning(self):
        if 'backend.tools.metadata' in sys.modules:
            del sys.modules['backend.tools.metadata']
        with pytest.deprecated_call():
            mod = importlib.import_module('backend.tools.metadata')
        assert hasattr(mod, 'ToolDescriptor')
        from backend.agent.tools.base import ToolDescriptor
        assert mod.ToolDescriptor is ToolDescriptor

    def test_tool_metadata_deprecation_warning(self):
        if 'backend.tools.tool_metadata' in sys.modules:
            del sys.modules['backend.tools.tool_metadata']
        with pytest.deprecated_call():
            mod = importlib.import_module('backend.tools.tool_metadata')
        assert hasattr(mod, 'ToolDescriptor')
        from backend.agent.tools.base import ToolDescriptor
        assert mod.ToolDescriptor is ToolDescriptor

    def test_intelligent_planner_deprecation_warning(self):
        if 'backend.planner.intelligent_planner' in sys.modules:
            del sys.modules['backend.planner.intelligent_planner']
        with pytest.deprecated_call():
            mod = importlib.import_module('backend.planner.intelligent_planner')
        assert hasattr(mod, 'HybridPlanner')
        from backend.agent.planner.hybrid_planner import HybridPlanner
        assert mod.HybridPlanner is HybridPlanner
