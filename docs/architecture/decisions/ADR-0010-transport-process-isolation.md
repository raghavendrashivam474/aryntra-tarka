# ADR-0010: MCP Subprocess Transport Sandboxing & Resource Isolation

## Status
ACCEPTED

## Date
2025-02-15

## Context
Model Context Protocol servers communicating over `stdio` are spawned as child processes of Aryntra Tarka. An unconstrained child process can inherit sensitive parent environment variables, consume unbounded CPU/RAM, hang indefinitely, or spawn untracked grandchild processes.

## Considered Options

### Option A: Raw `subprocess.Popen` with Direct Shell Invocation
* Spawn servers using `shell=True` and default `os.environ`.
* **Drawbacks:** Vulnerable to command injection; exposes all user API keys and secrets; leaves orphan processes on crash.

### Option B: Isolated Asyncio Process Supervisor (Accepted)
* Spawn `stdio` servers strictly via `asyncio.create_subprocess_exec()` (never `shell=True`).
* Sanitize child environment variables (pass only explicit allow-listed keys).
* Assign child processes to dedicated OS process groups (Job Objects on Windows / `setpgrp()` on POSIX) for atomic tree termination.
* Apply memory quotas and heartbeat health checks.

## Decision
We adopt **Option B: Isolated Asyncio Process Supervisor**.

### Architectural Specification

1. **Process Creation in `StdioTransport`:**
   * Explicit argument vectors (e.g., `["npx", "-y", "@modelcontextprotocol/server-filesystem", "path"]`).
   * `shell=False` strictly enforced.

2. **Environment Variable Sanitization:**
   * Default environment contains only essential system paths (`PATH`, `SYSTEMROOT`, `TEMP`, `HOME`).
   * Secrets and server-specific variables are injected explicitly from server configuration.

3. **Clean Lifecycle & Zombie Prevention:**
   * **On Windows:** Attach child processes to a Windows Job Object configured with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`.
   * **On Linux/macOS:** Set `preexec_fn=os.setpgrp` and terminate using `os.killpg(os.getpgid(proc.pid), signal.SIGTERM)`.

## Consequences

### Positive
* **Clean Process Cleanup:** Closing or crashing Aryntra Tarka cleanly kills all spawned MCP subprocesses without leaving zombie Node or Python processes.
* **Security Hardening:** Eliminates shell injection vulnerabilities.

### Negative
* Platform-specific process management code required for Windows vs. POSIX in `StdioTransport`.

## Compliance & Verification
* Integration tests must verify process tree termination upon client shutdown.