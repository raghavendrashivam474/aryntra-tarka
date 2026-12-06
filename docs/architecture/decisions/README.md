# Architecture Decision Records (ADRs) — Aryntra Tarka
> **Status:** Active Decision Register  
> **Standard:** Michael Nygard ADR Template (Extended)  
> **Decision Owners:** Architecture Lead & Project Owner

## Decision Register
| ADR ID | Title | Status | Workstream | Impacted Subsystem |
| :--- | :--- | :--- | :--- | :--- |
| **`ADR-0001`** | Planner Architecture and Evolution | Proposed | Workstream A | Intelligence (`backend/agent/planner`, `backend/planner`) |
| **`ADR-0002`** | Capability Registry and Metadata Ownership | Proposed | Workstream B | Capability (`backend/agent/tools`, `backend/tools`) |
| **`ADR-0003`** | Plugin and MCP Integration Boundary | Proposed | Workstream C | Runtime & Plugins (`backend/runtime/plugins`) |
| **`ADR-0004`** | MCP Host, Client and Session Architecture | Proposed | Workstream C/G | MCP Core (`backend/mcp/client`, `backend/plugins/mcp`) |
| **`ADR-0005`** | Python/Rust Responsibility and Process Boundaries | Proposed | Workstream D | Systems Boundary (Python Host / Rust DevBridge) |
| **`ADR-0006`** | MCP Security, Trust and Permission Model | Proposed | Workstream F | Security & Governance |
| **`ADR-0007`** | SharedContext and MCP Context Propagation | Proposed | Workstream C | Runtime Context (`backend/runtime/context`) |
| **`ADR-0008`** | MCP Tools, Resources and Prompts Adoption Order | Proposed | Workstream C/G | MCP Protocol Handlers |
| **`ADR-0009`** | SQLite Persistence and Concurrency Strategy | Proposed | Workstream E | Persistence (`backend/core/database.py`, memory) |
| **`ADR-0010`** | EventBus Retention and Telemetry Architecture | Proposed | Workstream E | Observability (`backend/agent/runtime/event_bus.py`) |
| **`ADR-0011`** | Filesystem and Workspace Security | Proposed | Workstream E/F | Security (`backend/agent/tools/filesystem.py`) |
| **`ADR-0012`** | Technical Debt Remediation and Compatibility Strategy | Proposed | Workstream E | Full Platform Roadmap |
