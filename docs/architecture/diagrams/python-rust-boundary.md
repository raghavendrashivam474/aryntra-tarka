# Architecture Diagram: Python/Rust Boundary & DevBridge Interaction

```mermaid
graph TB
    subgraph Desktop Shell [Tauri / Rust Layer]
        TauriUI[Tauri WebView / Frontend UI]
        DevBridge[DevBridge Native Rust Engine]
        TauriUI <-->|Tauri IPC Commands| DevBridge
    end

    subgraph Boundary Protocol [Asynchronous Localhost IPC / JSON-RPC]
        DevBridge <-->|JSON-RPC 2.0 over WebSocket / Stdio Pipe| PyBridge[IPC Adapter]
    end

    subgraph Agent Runtime [Python Backend Layer]
        PyBridge --> AR[AgentRuntime]
        AR --> HP[HybridPlanner]
        AR --> ES[ExecutionScheduler]
        AR --> TR[ToolRegistry]
        
        ES --> NT[Native Python Tools]
        ES --> MTA[MCPToolAdapter]
        
        MTA --> MCM[MCPClientManager]
        MCM --> ST[StdioTransport]
        MCM --> SSET[SSETransport]
    end

    subgraph External MCP Ecosystem
        ST --> MCPServer1[Filesystem MCP Server]
        ST --> MCPServer2[Terminal / Git MCP Server]
        SSET --> MCPServer3[Remote Knowledge Server]
    end

    style DesktopShell fill:#f9f,stroke:#333,stroke-width:1px
    style AgentRuntime fill:#bbf,stroke:#333,stroke-width:1px
    style BoundaryProtocol fill:#dfd,stroke:#333,stroke-width:1px
```