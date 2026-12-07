# coding: utf-8
"""
agent/planner/hybrid_planner.py
Two-tier Hybrid Planner implementing ADR-0004 and T-MCP-02.

Tier 1: Deterministic regex fast-path (<1ms, 0 LLM calls)
Tier 2: LLM fallback planning for multi-step / unstructured requests
"""
from __future__ import annotations

import asyncio
import json
import re
from abc import ABC, abstractmethod
from typing import Any, Optional

from backend.agent.planner.planner import Planner
from backend.agent.planner.schemas import ExecutionPlan, ExecutionPlanStep
from backend.agent.tools.registry import ToolRegistry
from backend.utils.logger import get_logger

logger = get_logger(__name__)

_JSON_BLOCK_PATTERN = re.compile(r'```(?:json)?\s*([\s\S]*?)```', re.IGNORECASE)


class BasePlanner(ABC):
    """Abstract base interface for all agent planners."""

    @abstractmethod
    def create_plan(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Generate an ExecutionPlan for a given user query."""
        pass

    def plan(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Synchronous planning entry point."""
        return self.create_plan(query, context)

    async def aplan(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Asynchronous planning entry point."""
        return await self.create_plan_async(query, context)

    async def create_plan_async(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Generate an ExecutionPlan asynchronously."""
        return self.create_plan(query, context)


class HybridPlanner(BasePlanner):
    """
    Hybrid two-tier planner.
    Tier 1 executes fast regex-based routing in <1ms without LLM latency.
    Tier 2 queries the configured LLM provider when fast-path matches no tool.
    """

    def __init__(
        self,
        tool_registry: ToolRegistry,
        llm_provider: Optional[Any] = None,
        enable_tier2_llm: bool = True,
    ) -> None:
        self.tool_registry = tool_registry
        self.llm_provider = llm_provider
        self.enable_tier2_llm = enable_tier2_llm
        self._regex_planner = Planner(tool_registry=tool_registry)

    def plan(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Alias for create_plan() to maintain runtime compatibility."""
        return self.create_plan(query, context)

    async def aplan(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Alias for create_plan_async() to maintain runtime compatibility."""
        return await self.create_plan_async(query, context)

    def create_plan(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """
        Execute Tier-1 regex planning; fallback to Tier-2 LLM planning if needed.
        """
        fast_plan = self._regex_planner.create_plan(query, context)
        if (
            fast_plan
            and len(fast_plan.steps) > 0
            and fast_plan.steps[0].tool_name
            and fast_plan.steps[0].tool_name != "unknown"
        ):
            logger.debug("[HybridPlanner] Fast-path matched: %s", fast_plan.tool_name)
            return fast_plan

        if self.enable_tier2_llm and self.llm_provider:
            try:
                llm_plan = self._create_llm_plan(query, context)
                if llm_plan and len(llm_plan.steps) > 0:
                    return llm_plan
            except Exception as exc:
                logger.warning("[HybridPlanner] Tier-2 LLM planning failed: %s", exc)

        return fast_plan

    async def create_plan_async(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Asynchronous planning entry point."""
        fast_plan = self._regex_planner.create_plan(query, context)
        if (
            fast_plan
            and len(fast_plan.steps) > 0
            and fast_plan.steps[0].tool_name
            and fast_plan.steps[0].tool_name != "unknown"
        ):
            return fast_plan

        if self.enable_tier2_llm and self.llm_provider:
            try:
                return await self._create_llm_plan_async(query, context)
            except Exception as exc:
                logger.warning("[HybridPlanner] Tier-2 async LLM planning failed: %s", exc)

        return fast_plan

    def _build_llm_prompt(self, query: str) -> str:
        """Construct system prompt containing available tool descriptors."""
        schemas = self.tool_registry.get_all_tool_schemas()
        tools_desc = []
        for s in schemas:
            item = '- ' + s.name + ': ' + s.description + ' (parameters: ' + json.dumps(s.parameters) + ')'
            tools_desc.append(item)
        tools_str = chr(10).join(tools_desc) if tools_desc else 'No tools available.'

        prompt_lines = [
            'You are an intelligent task planner. Given the user query and available tools, produce a JSON execution plan.',
            '',
            'Available Tools:',
            tools_str,
            '',
            'Respond ONLY with a JSON object matching this schema:',
            '{',
                "  \"steps\": [",
                "    {\"tool_name\": \"<name>\", \"parameters\": {<args>}}",
                "  ],",
                "  \"reasoning\": \"<short explanation>\"",
            '}',
            '',
            'User Query: ' + query,
        ]
        return chr(10).join(prompt_lines)

    def _parse_llm_response(self, raw_response: str) -> ExecutionPlan:
        """Extract and parse JSON plan from LLM response."""
        text = raw_response.strip()
        match = _JSON_BLOCK_PATTERN.search(text)
        if match:
            text = match.group(1).strip()

        try:
            data = json.loads(text)
        except Exception:
            start = text.find('{')
            end = text.rfind('}')
            if start != -1 and end != -1:
                data = json.loads(text[start : end + 1])
            else:
                return ExecutionPlan(
                    steps=[],
                    tool_name=None,
                    parameters={},
                    reasoning='Could not parse LLM response: ' + raw_response[:100],
                )

        steps_data = data.get('steps', [])
        steps = []
        for s in steps_data:
            tool_name = s.get('tool_name') or s.get('tool')
            params = s.get('parameters', {})
            if tool_name and self.tool_registry.has_tool(tool_name):
                steps.append(ExecutionPlanStep(tool_name=tool_name, parameters=params))

        reasoning = data.get('reasoning', 'LLM generated plan')
        tool_name = steps[0].tool_name if steps else None
        parameters = steps[0].parameters if steps else {}

        return ExecutionPlan(
            steps=steps,
            tool_name=tool_name,
            parameters=parameters,
            reasoning=reasoning,
        )

    def _create_llm_plan(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Synchronous wrapper for Tier-2 LLM planning."""
        prompt = self._build_llm_prompt(query)

        if hasattr(self.llm_provider, 'generate'):
            gen_fn = self.llm_provider.generate
            if asyncio.iscoroutinefunction(gen_fn):
                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    loop = None
                if loop and loop.is_running():
                    import concurrent.futures
                    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                        response_str = pool.submit(lambda: asyncio.run(gen_fn(prompt))).result()
                else:
                    response_str = asyncio.run(gen_fn(prompt))
            else:
                response_str = gen_fn(prompt)
        elif callable(self.llm_provider):
            response_str = self.llm_provider(prompt)
        else:
            return ExecutionPlan(
                steps=[],
                tool_name=None,
                parameters={},
                reasoning='LLM provider not callable',
            )

        if not isinstance(response_str, str):
            response_str = str(response_str)

        return self._parse_llm_response(response_str)

    async def _create_llm_plan_async(
        self, query: str, context: Optional[Any] = None
    ) -> ExecutionPlan:
        """Asynchronous implementation for Tier-2 LLM planning."""
        prompt = self._build_llm_prompt(query)

        if hasattr(self.llm_provider, 'generate'):
            gen_fn = self.llm_provider.generate
            if asyncio.iscoroutinefunction(gen_fn):
                response_str = await gen_fn(prompt)
            else:
                response_str = gen_fn(prompt)
        elif callable(self.llm_provider):
            response_str = self.llm_provider(prompt)
        else:
            return ExecutionPlan(
                steps=[],
                tool_name=None,
                parameters={},
                reasoning='LLM provider not callable',
            )

        if not isinstance(response_str, str):
            response_str = str(response_str)

        return self._parse_llm_response(response_str)
