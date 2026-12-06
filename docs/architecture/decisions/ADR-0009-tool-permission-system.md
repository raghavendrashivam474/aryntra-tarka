# ADR-0009: Capability-Based Tool Permission System & Human-in-the-Loop (HITL) Gating

## Status
ACCEPTED

## Date
2025-02-15

## Context
When Aryntra Tarka connects to MCP servers, tools may range from benign read-only operations (e.g., `get_time`, `list_directory`, `search_docs`) to potentially destructive or sensitive operations (e.g., `write_file`, `delete_file`, `execute_bash_command`, `send_email`). Executing all tools automatically without boundary validation exposes users to catastrophic prompt injection attacks.

## Considered Options

### Option A: Binary All-or-Nothing Permission
* Global toggle: Either run in "Autonomous Mode" (execute everything) or "Manual Mode" (confirm every single tool call).
* **Drawbacks:** Causes prompt fatigue in manual mode (confirming clock checks) and extreme vulnerability in autonomous mode.

### Option B: Capability-Based Risk Tiers with Configurable Auto-Approval (Accepted)
* Classify every tool into explicit Risk Tiers:
  * **Tier 0 (Read-Only / Safe):** Pure computations, read-only queries, system metrics. Auto-approved by default.
  * **Tier 1 (State Modification / Low Risk):** Creating new scratch files, modifying internal agent state. Auto-approved if configured in workspace settings.
  * **Tier 2 (Destructive / High Risk):** Overwriting existing files, deleting directories, executing shell commands, outbound network requests. **Mandatory Human Confirmation** unless explicitly whitelisted in `mcp_servers.json` with regex parameter constraints.
* Integrate a confirmation interceptor in `ExecutionScheduler` that pauses execution and emits a `PERMISSION_REQUIRED` event to the UI client.

## Decision
We adopt **Option B: Capability-Based Risk Tiers with Configurable Auto-Approval**.

### Architectural Specification

1. **Tool Risk Definition on `ToolDescriptor`:**
   ```python
   class RiskLevel(str, Enum):
       READ_ONLY = "read_only"       # Tier 0: Auto-approved
       LOW_RISK = "low_risk"         # Tier 1: Configurable auto-approval
       HIGH_RISK = "high_risk"       # Tier 2: Mandatory confirmation
       CRITICAL = "critical"         # Tier 3: Mandatory confirmation with 2-step verification

   class ToolDescriptor:
       name: str
       description: str
       parameters: dict[str, Any]
       risk_level: RiskLevel = RiskLevel.LOW_RISK

```

2. **Permission Check Hook in `ExecutionScheduler`:**
```python
async def _check_permission(self, step: ExecutionPlanStep, tool: BaseTool, context: ExecutionContext) -> bool:
    if tool.risk_level == RiskLevel.READ_ONLY:
        return True
    if context.is_auto_approved(tool.name, step.parameters):
        return True
    # Request confirmation from UI via IPC event and await user decision
    approval = await context.request_user_approval(step)
    if not approval.granted:
        raise PermissionDeniedException(f"User rejected execution of tool {tool.name}")
    return True

```



## Consequences

### Positive

* **Safety:** Prevents accidental or injected destructive operations against the user's filesystem and operating system.
* **Granular Control:** Power users can whitelist specific tools or parameter paths while keeping high-risk tools guarded.

### Negative

* Requires UI layer to support rendering interactive confirmation modals during plan execution.

## Compliance & Verification

* Unit tests must verify that `RiskLevel.HIGH_RISK` tools trigger permission checks and raise `PermissionDeniedException` when unapproved.

```