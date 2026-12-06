# Architecture Evaluation Report: Security, Trust Boundaries & Resource Isolation (06)

## 1. Executive Summary

- **Scope Evaluated**: Security posture, permission boundaries, subprocess isolation, credential management, and audit logging for Model Context Protocol (MCP) host operations.
- **Evaluation Date**: 2025-02-15
- **Status**: COMPLETE
- **Evidence Base**: [VERIFIED] Inspection of `backend/agent/tools/`, `backend/agent/scheduler.py`, `backend/plugins/`, process execution models.
- **Primary Finding**: Currently, tool execution in Aryntra Tarka occurs with full host user permissions, without parameter boundary checks, execution sandboxing, capability-based permission gating (e.g. read-only vs write vs network), or structured audit logging. Introducing arbitrary MCP servers (which spawn external subprocesses executing arbitrary code) requires a comprehensive security architecture encompassing:
  1. Capability-based permission tiers and user confirmation gates.
  2. Subprocess transport isolation, resource quotas, and environment variable sanitation.
  3. Structured, tamper-resistant audit logging.
  4. Secure credential and configuration management.

---

## 2. Threat Modeling for Desktop MCP Host

| Threat Vector | Description | Current Exposure | Mitigation Architecture |
| :--- | :--- | :--- | :--- |
| **T1: Prompt Injection / Tool Exploitation** | Untrusted context or web content tricks LLM into invoking destructive tools (e.g. `filesystem.delete_file("/")`, `bash.execute("rm -rf")`). | Critical | Capability Tiers + User Confirmation Modal + Auto-Approve Whitelists (ADR-0009). |
| **T2: Malicious MCP Server** | A configured third-party MCP server attempts to access parent process memory, environment secrets, or arbitrary network endpoints. | High | Subprocess sandboxing, environment isolation, restricted PATH, stdio pipes without shell execution (ADR-0010). |
| **T3: Secret Leakage** | API keys, database connection strings, or user tokens are passed in cleartext to LLM prompts or logged to disk. | High | Secret masking, encrypted storage for server configs, strict context redaction (ADR-0012). |
| **T4: Denial of Service / Runaway Processes** | An MCP tool hangs indefinitely, allocates unbounded memory, or spawns zombie processes. | Medium | Hard per-step timeouts, process group kill signals, memory limits, health check heartbeats (ADR-0008, ADR-0010). |
| **T5: Repudiation / Silent Execution** | Tools execute destructive changes without user visibility or forensic trace. | Medium | Structured audit logging capturing step ID, tool name, resolved parameters, execution duration, and outcome (ADR-0011). |

---

## 3. Security Architecture Decisions Reference
- **ADR-0009**: Capability-Based Tool Permission System and Human-in-the-Loop Confirmation
- **ADR-0010**: MCP Subprocess Transport Sandboxing and Resource Isolation
- **ADR-0011**: Structured Audit Logging and Execution Observability
- **ADR-0012**: Configuration, Environment, and Secret Management