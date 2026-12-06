# Sprint T-MCP-01 — Engineering Significance & Architectural Impact

## 1. Why This Sprint Matters

Sprint T-MCP-01 marks the formal transition from **discovery** to **governed evolution**. For the first time in the repository's history, every major architectural direction is captured in a formal, evidence-linked, numbered decision record with explicit trade-offs, consequences, and compliance criteria.

### Before T-MCP-01:
- Two competing planners and registries coexisted with incompatible contracts.
- Scheduler concurrency defects were undocumented.
- No formal record existed explaining *why* any architectural choice was made.
- A future engineer inheriting the codebase would face unresolvable ambiguity about which module is authoritative.

### After T-MCP-01:
- Every split-brain has a single approved resolution path (ADR-0001, ADR-0002, ADR-0006).
- Every defect has a scheduled, prioritized remediation sprint (TD-01 → TD-10).
- Every future subsystem (MCP client, permissions, transport isolation) has an approved blueprint with acceptance criteria.
- The documentation authority policy (`docs/README.md`) eliminates competing sources of truth.

---

## 2. Risk Mitigation Achieved

| Risk (Pre-Sprint) | Mitigation Delivered |
| :--- | :--- |
| Accidental activation of dormant planner in production → runtime crash | ADR-0001 compatibility contract + HybridPlanner phased rollout in T-MCP-02 |
| Registry fragmentation blocking MCP tool registration | ADR-0002 unified registry + JSON Schema descriptors |
| Event loop deadlock under async hosts (FastAPI/Tauri) | ADR-0007 `asyncio.to_thread` + DAG execution design |
| Prompt-injection-driven destructive tool execution | ADR-0009 RiskLevel tiers + HITL confirmation gates |
| Zombie MCP subprocesses after host crash | ADR-0010 Job Object / process group tree termination |
| Secret leakage into LLM prompts and logs | ADR-0012 `${ENV_VAR}` expansion + ADR-0011 redaction |

---

## 3. Transition to Implementation

T-MCP-01 hands off a fully specified implementation runway:

1. **Sprint T-MCP-02** (P0): Planner & Registry Consolidation — resolves the two critical split-brains.
2. **Sprint T-MCP-03** (P1): Async Scheduler & LLM Chat Interface — unlocks non-blocking execution.
3. **Sprint T-MCP-04** (Protocol): MCP Client & Transports — first live MCP server connections.
4. **Sprint T-MCP-05** (Security): Permissions, sandboxing, audit logging.
5. **Sprint T-MCP-06** (Desktop): DevBridge integration & E2E hardening.

Each sprint receives a brief in the same evidence-graded format, preserving the decision → implementation → verification chain of custody.