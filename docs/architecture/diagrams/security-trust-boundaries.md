# Architecture Diagram: Security Boundaries & Tool Permission Gating

```mermaid
graph TD
    subgraph Untrusted External Zone
        LLM[LLM Output / Tool Call Request]
        MCPServer[External MCP Server Subprocess]
    end

    subgraph Trust Boundary 1: Planning & Parsing
        LLM -->|Unvalidated Tool Calls| Parser[Plan Parser & Schema Validator]
        Parser -->|Validated Typed Plan| Scheduler[ExecutionScheduler]
    end

    subgraph Trust Boundary 2: Permission Gate
        Scheduler --> PGate{Permission Gating Engine}
        PGate -->|Tier 0: Read-Only| AutoApprove[Auto-Approved Execution]
        PGate -->|Tier 1: Low-Risk| WhiteListCheck{Whitelisted in Config?}
        WhiteListCheck -->|Yes| AutoApprove
        WhiteListCheck -->|No| UserPrompt[Human-in-the-Loop UI Modal]
        PGate -->|Tier 2: Destructive / Shell| UserPrompt
        UserPrompt -->|User Grants| AutoApprove
        UserPrompt -->|User Denies| AbortStep[Raise PermissionDeniedException]
    end

    subgraph Trust Boundary 3: Execution Sandboxing
        AutoApprove --> ProcessSup[Async Process Supervisor]
        ProcessSup -->|Sanitized ENV + No Shell| MCPServer
        ProcessSup -->|Job Object / Process Group Isolation| MCPServer
    end

    subgraph Trust Boundary 4: Observability
        AutoApprove --> AuditLog[JSONL Audit Logger]
        AbortStep --> AuditLog
        ProcessSup --> AuditLog
        AuditLog --> Redactor[Secret & Sensitive Key Redactor]
        Redactor --> DiskLog[Audit Trail: ~/.aryntra/logs/audit.jsonl]
    end

    style TrustBoundary1 fill:#eef,stroke:#333
    style TrustBoundary2 fill:#ffe,stroke:#333
    style TrustBoundary3 fill:#fee,stroke:#333
    style TrustBoundary4 fill:#efe,stroke:#333
```