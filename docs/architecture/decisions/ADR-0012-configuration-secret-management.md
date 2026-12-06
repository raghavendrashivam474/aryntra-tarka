# ADR-0012: Configuration, Environment, and Secret Management Architecture

## Status
ACCEPTED

## Date
2025-02-15

## Context
MCP server configurations require parameters such as API tokens, repository access keys, database passwords, and custom paths. We must define how configuration and secrets are stored, resolved, and injected without committing credentials into version control or exposing them in logs.

## Considered Options

### Option A: Hardcoded Configuration Files with Inline Secrets
* Save plaintext JSON files containing API keys and credentials in the repository.
* **Drawbacks:** Severe security violation; risk of accidental credential commits.

### Option B: Environment Variable Resolution with Encrypted Local Storage (Accepted)
* Standardize configuration in `~/.aryntra/mcp_servers.json` (or OS user config directory).
* Support dynamic environment variable substitution syntax: `${ENV_VAR_NAME}`.
* Store sensitive tokens using OS-native secure credential storage (Windows Credential Manager / macOS Keychain / Linux Secret Service) when running in desktop mode.

## Decision
We adopt **Option B: Environment Variable Resolution with Encrypted Local Storage**.

### Configuration Contract (`mcp_servers.json`)
```json
{
  "mcpServers": {
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  }
}

```

## Consequences

### Positive

* **Secret Isolation:** Zero credentials stored in repository code.
* **Ecosystem Compatibility:** Fully compatible with standard Claude Desktop / Cursor MCP configuration formats.

## Compliance & Verification

* Configuration parser tests must verify `${ENV_VAR}` expansion and handle missing variables with clear diagnostic error messages.

```