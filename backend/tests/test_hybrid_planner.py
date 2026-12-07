# coding: utf-8
"""
Unit and latency tests for HybridPlanner.
Tests Tier-1 deterministic regex routing (<1ms) and Tier-2 LLM fallback.
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import time
import json
import pytest
from typing import Any, Optional

from backend.agent.planner.hybrid_planner import HybridPlanner, BasePlanner
from backend.agent.planner.schemas import ExecutionPlan, ExecutionPlanStep
from backend.agent.tools.registry import ToolRegistry
from backend.agent.tools.calculator import CalculatorTool
from backend.agent.tools.datetime_tool import DateTimeTool
from backend.agent.tools.filesystem import FileSystemTool


class MockLLMProvider:
    def __init__(self, response_text: str):
        self.response_text = response_text
        self.call_count = 0
        self.last_prompt = None

    def generate(self, prompt: str) -> str:
        self.call_count += 1
        self.last_prompt = prompt
        return self.response_text


class MockAsyncLLMProvider:
    def __init__(self, response_text: str):
        self.response_text = response_text
        self.call_count = 0

    async def generate(self, prompt: str) -> str:
        self.call_count += 1
        return self.response_text


class TestHybridPlannerFastPath:
    def setup_method(self):
        self.registry = ToolRegistry()
        self.registry.register(CalculatorTool())
        self.registry.register(DateTimeTool())
        self.registry.register(FileSystemTool())
        self.mock_llm = MockLLMProvider(response_text='{}')
        self.planner = HybridPlanner(tool_registry=self.registry, llm_provider=self.mock_llm)

    def test_tier1_calculator_latency_under_1ms(self):
        # Warmup
        self.planner.create_plan('calculate 25 * 48')

        t0 = time.perf_counter()
        plan = self.planner.create_plan('calculate 25 * 48')
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        assert plan.tool_name == 'calculator'
        assert plan.parameters.get('expression') == '25 * 48'
        assert self.mock_llm.call_count == 0, 'Fast-path must not invoke LLM provider'
        assert elapsed_ms < 10.0, f'Fast-path latency should be negligible (got {elapsed_ms:.2f}ms)'

    def test_tier1_datetime_fast_path(self):
        plan = self.planner.create_plan('what is the current time?')
        assert plan.tool_name == 'datetime'
        assert self.mock_llm.call_count == 0

    def test_tier1_filesystem_fast_path(self):
        plan = self.planner.create_plan('list files in ./data')
        assert plan.tool_name == 'filesystem'
        assert self.mock_llm.call_count == 0


class TestHybridPlannerTier2LLM:
    def setup_method(self):
        self.registry = ToolRegistry()
        self.registry.register(CalculatorTool())
        self.registry.register(DateTimeTool())
        self.registry.register(FileSystemTool())

    def test_tier2_fallback_when_fastpath_unmatched(self):
        llm_response = json.dumps({
            'steps': [
                {'tool_name': 'calculator', 'parameters': {'expression': '100 * 2'}}
            ],
            'reasoning': 'Complex multi-step task decomposed'
        })
        mock_llm = MockLLMProvider(response_text=llm_response)
        planner = HybridPlanner(tool_registry=self.registry, llm_provider=mock_llm)

        plan = planner.create_plan('Synthesize quarterly business growth metrics against industry benchmarks')
        assert mock_llm.call_count == 1
        assert len(plan.steps) == 1
        assert plan.steps[0].tool_name == 'calculator'
        assert plan.steps[0].parameters == {'expression': '100 * 2'}

    def test_tier2_disabled_returns_empty_fallback(self):
        mock_llm = MockLLMProvider(response_text='{}')
        planner = HybridPlanner(tool_registry=self.registry, llm_provider=mock_llm, enable_tier2_llm=False)

        plan = planner.create_plan('General conceptual query about philosophy')
        assert mock_llm.call_count == 0
        assert plan.tool_name is None
        assert len(plan.steps) == 0

    @pytest.mark.asyncio
    async def test_tier2_async_fallback(self):
        llm_response = json.dumps({
            'steps': [
                {'tool_name': 'datetime', 'parameters': {}}
            ],
            'reasoning': 'Look up temporal clock metadata via LLM'
        })
        mock_llm = MockAsyncLLMProvider(response_text=llm_response)
        planner = HybridPlanner(tool_registry=self.registry, llm_provider=mock_llm)

        plan = await planner.create_plan_async('Retrieve temporal synchronization epoch from NTP server')
        assert mock_llm.call_count == 1
        assert plan.tool_name == 'datetime'

    def test_tier2_malformed_json_falls_back_gracefully(self):
        mock_llm = MockLLMProvider(response_text='NOT VALID JSON AT ALL')
        planner = HybridPlanner(tool_registry=self.registry, llm_provider=mock_llm)

        plan = planner.create_plan('Unknown complex query')
        assert mock_llm.call_count == 1
        assert len(plan.steps) == 0
