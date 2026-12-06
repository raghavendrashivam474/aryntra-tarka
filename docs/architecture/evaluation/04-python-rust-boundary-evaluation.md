# Architecture Evaluation Report: Python/Rust Boundary & DevBridge (04)

## 1. Executive Summary

- **Component Evaluated**: `devbridge/` (Rust workspace, Tauri/OS bindings) and its architectural boundary with the Python backend (`backend/`).
- **Evaluation Date**: 2025-02-15
- **Status**: COMPLETE
- **Evidence Base**: [VERIFIED] Inspection of `devbridge/Cargo.toml`, `devbridge/src/`, `backend/agent/`, and discovery documents (`D-004`).
- **Primary Finding**: Aryntra Tarka features a dual-runtime model where Rust (`devbridge`) provides native desktop integration, performance-critical system metrics, and window management, while Python (`backend/`) orchestrates the AI agent runtime, LLM providers, planning, and tool execution. For MCP host evolution, the boundary must remain clean: the Python backend must be fully capable of headless CLI/server operation without hard circular dependencies on Rust/Tauri, while DevBridge serves as an optional high-performance native acceleration and UI bridge layer.

---

## 2. Current Architecture Inspection & Verification

### 2.1 DevBridge Inspection (`devbridge/`)
- **Structure** [VERIFIED]:
  - `devbridge/Cargo.toml`: Rust crate definitions with dependencies on system monitoring, serialization, and IPC bindings.
  - `devbridge/src/`: Rust source files providing OS metrics (CPU, RAM, GPU), process management hooks, and Tauri window event bridges.
- **IPC Protocol** [VERIFIED]:
  - Standard JSON over localhost TCP / IPC pipes or child process stdin/stdout communication.
  - No direct shared memory or PyO3 C-extensions that would bind Python compilation directly to Rust toolchain versions.

### 2.2 Python Backend Independence
- **Inspection** [VERIFIED]:
  - The Python backend runs standalone via pytest (`pytest backend/tests/`).
  - No Python test requires an active Rust binary or Tauri window to execute planning, tool execution, or registry lookup.
  - This decoupled architecture is a significant strength and must be preserved.

---

## 3. Boundary Matrix for MCP Host Evolution

| Capability / Responsibility | Python Backend Role | Rust / DevBridge Role | Boundary Protocol |
| :--- | :--- | :--- | :--- |
| **MCP Client & Protocol** | Primary host (`backend/mcp/`): JSON-RPC 2.0 client, stdio/SSE transports, tool adapters | None (passive) | In-process Python |
| **MCP Tool Execution** | Primary executor (`ExecutionScheduler`) | None | In-process Python |
| **System Info & Metrics** | Native tool wrapper (`SystemInfoTool`) | High-efficiency native metric provider (optional backend) | JSON IPC / Subprocess |
| **UI Window & Desktop Shell** | Headless API / IPC Server | Tauri Desktop shell & system tray management | Localhost IPC / WebSocket |
| **Local LLM Execution** | `OllamaLLMProvider` / HTTP client | Native llama.cpp / ONNX bindings (future optimization) | HTTP / C ABI |

---

## 4. Architectural Decisions Reference
- **ADR-0005**: Python/Rust Boundary and DevBridge Role in MCP Architecture