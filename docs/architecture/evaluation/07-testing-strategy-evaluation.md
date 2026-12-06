# Architecture Evaluation Report: Testing Strategy, Isolation & Test Infrastructure (07)

## 1. Executive Summary

- **Component Evaluated**: Test suites in `backend/tests/`, `backend/planner/tests/`, and root `tests/test_planner_sprint32.py`.
- **Evaluation Date**: 2025-02-15
- **Status**: COMPLETE
- **Evidence Base**: [VERIFIED] Pytest execution outputs, test discovery mechanics, mock fixture inspections.
- **Primary Finding**: Aryntra Tarka possesses a solid unit testing baseline (208 passing tests). However, test isolation issues exist (TD-05 / D-011: `tests/test_planner_sprint32.py` triggers `SystemExit: 1` on discovery), and test coverage is exclusively synchronous. Testing Model Context Protocol (MCP) host capabilities requires an expanded async testing infrastructure with simulated stdio/SSE server subprocesses, mock JSON-RPC endpoints, and deterministic LLM response fixtures.

---

## 2. Test Suite Architecture Baseline

| Test Directory / File | Test Count | Status | Notes |
| :--- | :--- | :--- | :--- |
| `backend/tests/` | 134 | PASSING (100%) | Covers `AgentRuntime`, `ExecutionScheduler`, `ToolRegistry`, native tools, and plugin adapters. |
| `backend/planner/tests/` | 74 | PASSING (100%) | Covers dormant `IntelligentPlanner` in isolation using mock LLM responses. |
| `tests/test_planner_sprint32.py` | 0 (uncollected) | FAILED DISCOVERY | Standalone script with unisolated `sys.exit(1)` breaking global pytest run. |
| **Total Verified Passing** | **208** | **STABLE** | Verified in 1.45s runtime. |

---

## 3. MCP Host Testing Framework Requirements

1. **Async Test Runner**: Configure `pytest-asyncio` for native `async def test_*` execution across scheduler and MCP transports.
2. **Mock MCP Server Fixture**: Lightweight in-memory and subprocess mock servers emitting valid JSON-RPC 2.0 responses for `initialize`, `tools/list`, and `tools/call`.
3. **Deterministic LLM Fixtures**: `MockLLMProvider` returning pre-recorded tool-call JSON for Tier-2 planning tests without live Ollama dependencies.
4. **Transport Fault Injection**: Unit tests simulating sudden subprocess crash, stdio pipe breakage, and SSE connection timeout.