# Security & Configuration Report

**Sprint**: T-MCP-04: Tool Subsystem Unification & MCP Client Implementation  
**Status**: Completed  
**Author**: Aryntra Tarka Development Team  
**Date**: December 2026  
**Reference ADRs**: ADR-0009, ADR-0010, ADR-0011, ADR-0012  

---

## 1. Executive Summary

Sprint T-MCP-04 integrated comprehensive defense-in-depth security controls for external MCP tool execution and configuration management. The security architecture enforces capability risk tiering, human-in-the-loop (HITL) approval gating, hardened subprocess isolation, structured audit logging with secret redaction, and environment variable expansion.

---

## 2. Capability Risk Classification & HITL Gating (ADR-0009)

### 2.1 Risk Tiering Matrix

All tools registered in `ToolRegistry` are tagged with an explicit `RiskLevel`:
* **`READ_ONLY`**: Non-destructive read/query operations (e.g., read file, ping, fetch docs).
* **`LOW_RISK`**: Reversible or low-impact operations (e.g., temporary calculations, local formatting).
* **`HIGH_RISK`**: State-altering operations (e.g., write file, network requests, database mutation, code execution).
* **`CRITICAL`**: System-level administrative actions (e.g., shell command execution, file deletion, permission modification).

### 2.2 Untrusted MCP Server Policy

Untrusted or external MCP servers never receive elevated permissions by default. When tool definitions lack explicit risk metadata, `MCPToolAdapter` infers risk using heuristic verb analysis:
* Read-only verbs (`get`, `list`, `read`, `fetch`, `search`) from **trusted** servers map to `READ_ONLY`.
* All other tools, and **all tools from untrusted servers**, default to `HIGH_RISK`.

### 2.3 Human-In-The-Loop Execution Gating

The `ToolRegistry` enforces permission checks prior to invoking any tool:
1. `HIGH_RISK` and `CRITICAL` tools require explicit authorization.
2. If an approval callback is set (`set_approval_callback(callback)`), it is invoked with `(tool_name, params)`. If the callback returns `False`, execution is blocked immediately with `PermissionDeniedError`.
3. If no approval callback is configured and the tool is not on the session's auto-approved whitelist, execution is blocked by default (`PermissionDeniedError`).

---

## 3. Subprocess Isolation & Hardening (ADR-0010)

`StdioTransport` enforces strict process isolation controls:
1. **`shell=False` Strictly Enforced**: All commands are executed directly via `asyncio.create_subprocess_exec` using tokenized argument lists. Shell interpreters (`cmd.exe`, `/bin/sh`) are prohibited.
2. **Environment Variable Allowlist**: Child processes inherit only safe system variables (`PATH`, `SYSTEMROOT`, `TEMP`, `TMP`, `USER`, `HOME`) plus explicitly declared server environment configurations.
3. **Process Group Termination**: Child processes are spawned in isolated process groups and terminated cleanly on disconnect with timeout-based `SIGKILL` enforcement.

---

## 4. Structured Audit Logging & Secret Redaction (ADR-0011)

The audit logger (`backend/mcp/audit.py`) records all MCP interactions in structured JSONL format (`logs/mcp_audit.jsonl`).

### 4.1 Recursive Secret Redaction

All parameter dictionaries, headers, and environment variables pass through `redact_sensitive_data()` prior to serialization. Any key matching regex `(?i)(password|secret|token|api[_-]?key|auth|bearer|credential|private[_-]?key)` has its value replaced with `"[REDACTED]"`.

---

## 5. Configuration Management (ADR-0012)

The primary configuration file is `config/mcp_servers.json`:

```json
{
  "mcpServers": {
    "sqlite-server": {
      "transport": "stdio",
      "command": "uvx",
      "args": ["mcp-server-sqlite", "--db-path", "./data/app.db"],
      "env": {
        "SQLITE_TIMEOUT": "5000"
      },
      "trust": "trusted",
      "auto_approve": ["read_query"]
    },
    "fetch-server": {
      "transport": "stdio",
      "command": "uvx",
      "args": ["mcp-server-fetch"],
      "env": {
        "API_KEY": "${EXTERNAL_API_KEY}"
      },
      "trust": "untrusted"
    }
  }
}

```

* **Environment Expansion**: Values matching `${VAR_NAME}` are expanded from the host environment at load time. Unset variables default to empty strings without crashing.
* **Validation**: Schema is validated with comprehensive error handling for missing commands, invalid transports, and malformed JSON.

---

## 6. Acceptance Criteria Verification

| ID | Criterion | Verification Evidence | Status |
| --- | --- | --- | --- |
| **AC-11** | Trust and risk classifications enforced | `test_mcp_tool_adapter_risk_inference` and `test_untrusted_server_high_risk` pass | **PASSED** |
| **AC-12** | High-risk execution requires human approval | `test_high_risk_tool_blocked_without_approval` and callback tests pass | **PASSED** |
| **AC-13** | Subprocess isolation & secret redaction tested | `test_audit_logger_redacts_secrets` and stdio environment tests pass | **PASSED** |
| **AC-14** | Configuration validation works correctly | `test_mcp_config_env_expansion` and config loading tests pass | **PASSED** |

```