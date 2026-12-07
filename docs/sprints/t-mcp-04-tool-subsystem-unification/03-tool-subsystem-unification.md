# Tool Subsystem Unification Report

**Sprint**: T-MCP-04: Tool Subsystem Unification & MCP Client Implementation  
**Status**: Completed  
**Author**: Aryntra Tarka Development Team  
**Date**: December 2026  
**Reference ADRs**: ADR-0006, ADR-0007, ADR-0008, ADR-0009  

---

## 1. Executive Summary

Sprint T-MCP-04 successfully unified Aryntra Tarka's tool subsystem under the canonical architecture:

$$\text{AgentRuntime} \longrightarrow \text{ExecutionScheduler} \longrightarrow \text{ToolRegistry}$$

Prior to this sprint, external MCP capabilities risked introducing parallel registries or independent execution loops. Under T-MCP-04, all tool capabilities—native in-process tools, plugin tools, and remote MCP server tools—are integrated through a single authoritative contract (`BaseTool` and `ToolDescriptor`), registered exclusively in `backend/agent/tools/registry.py`, and scheduled via `backend/runtime/execution/scheduler.py`.

---

## 2. Canonical Contracts & Enhancements

### 2.1 Tool Descriptor (`backend/agent/tools/base.py`)

The `ToolDescriptor` dataclass was extended with an explicit `source` attribute while preserving complete backward compatibility with all native tools:

```python
@dataclass
class ToolDescriptor:
    name: str
    description: str
    parameters: Dict[str, Any]
    required_parameters: List[str]
    risk_level: RiskLevel = RiskLevel.LOW_RISK
    capabilities: List[str] = field(default_factory=list)
    return_type: str = "text"
    version: str = "1.0.0"
    author: str = "system"
    source: str = "native"  # "native" or "mcp:<server_name>"

```

### 2.2 Canonical Registry Enhancements (`backend/agent/tools/registry.py`)

The authoritative `ToolRegistry` received key lifecycle and safety enhancements:

* **Dynamic Unregistration (`unregister(name)`)**: Safely removes individual tool registrations and cleans up alias mappings.
* **Source-Based Unregistration (`unregister_by_source(source_prefix)`)**: Atomically unregisters all tools originating from a specific disconnected MCP server (`source="mcp:<server>"`).
* **Pre-Execution Input Validation (`validate_input(name, params)`)**: Validates parameter types and required fields against JSON Schema before execution.
* **Human-In-The-Loop Permission Gating (`check_permission(name, params)`)**: Enforces `RiskLevel.HIGH_RISK` and `RiskLevel.CRITICAL` gating, blocking unauthorized execution with `PermissionDeniedError`.

---

## 3. Tool Execution Spine

```text
User Goal / Plan Step
         │
         ▼
┌─────────────────────────────────┐
│          AgentRuntime           │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│       ExecutionScheduler        │  <-- Canonical async scheduler
└────────────────┬────────────────┘
                 │ execute_action(tool_name, params)
                 ▼
┌─────────────────────────────────┐
│          ToolRegistry           │  <-- Authoritative Registry
│  ┌───────────────────────────┐  │
│  │ Permission Check (HITL)   │  │
│  │ Input Schema Validation   │  │
│  └─────────────┬─────────────┘  │
└────────────────┼────────────────┘
                 │
        ┌────────┴──────────────────────────┐
        │                                   │
        ▼                                   ▼
┌───────────────────────┐       ┌───────────────────────┐
│      NativeTool       │       │    MCPToolAdapter     │
│   (Local execution)   │       │ (JSON-RPC over pipe)  │
└───────────────────────┘       └───────────────────────┘

```

---

## 4. Acceptance Criteria Verification

| ID | Criterion | Verification Evidence | Status |
| --- | --- | --- | --- |
| **AC-01** | Existing native tools continue to work | All 539 baseline tests pass unmodified | **PASSED** |
| **AC-02** | MCP definitions map to `ToolDescriptor` | `MCPToolAdapter.descriptor` translates JSON Schema | **PASSED** |
| **AC-03** | MCP tools register through authoritative `ToolRegistry` | `MCPClientManager` registers tools via `registry.register()` | **PASSED** |
| **AC-04** | MCP tools execute through existing runtime and scheduler | `test_scheduler_executes_mcp_tool` passes with full lifecycle | **PASSED** |
| **AC-05** | No parallel execution engine exists | Single registry and scheduler across entire backend | **PASSED** |

---

## 5. Architectural Proof of Non-Duplication

* **No second registry**: Verified by `backend/tests/test_legacy_retirement.py`.
* **No second runtime**: `backend/mcp/` contains only transport and protocol adapters; it contains zero execution schedulers or agent loops.
* **No event loop pollution**: All MCP operations are purely asynchronous using `async`/`await` without `asyncio.run()` in tool execution paths.

```