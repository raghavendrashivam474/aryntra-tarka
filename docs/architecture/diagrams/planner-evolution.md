# Planner Evolution Architecture — Existing vs. Target Hybrid Flow

```mermaid
flowchart TD
    subgraph ClientLayer ["Request Boundary"]
        USER_INPUT["User Request / Message"]
    end

    subgraph RuntimeLayer ["AgentRuntime Context"]
        DECOMPOSER["GoalDecomposer.decompose()\n-> list[Goal]"]
        TASK_BUILDER["_build_tasks(goals)\n[Async Normalization]"]
        SCHEDULER["ExecutionScheduler\n[Wave-based DAG Runner]"]
    end

    subgraph ExistingSplitBrain ["Current Split-Brain Reality (D-010)"]
        LIVE_PLANNER["Live Regex Planner\n(backend/agent/planner/planner.py)\n- Synchronous\n- Hardcoded 4 Tools\n- Output: ExecutionPlan(steps)"]
        DORMANT_PLANNER["Dormant LLM Planner\n(backend/planner/intelligent_planner.py)\n- Asynchronous\n- Phantom Metadata Tools\n- Output: ExecutionPlan(plan)"]
    end

    subgraph TargetHybridPlanner ["Target Hybrid Planner Architecture (ADR-0001)"]
        ROUTER["Tiered Intent Router\n(IntentClassifier / Fast Rule Filter)"]
        FAST_PATH["Tier 1: Deterministic Engine\n(Regex Fast Path)\n- Latency: <1ms\n- Math, DateTime, Direct Fallback"]
        INTELLIGENT_PATH["Tier 2: Dynamic LLM Planner\n(PromptBuilder + OllamaLLMProvider)\n- Latency: ~1s\n- Multi-Tool, Discovered MCP Tools"]
        CANONICAL_SCHEMA["Canonical ExecutionPlan Adapter\n- steps: list[ExecutionPlanStep]\n- fallback: bool\n- reasoning: str"]
        DYNAMIC_CATALOG["Authoritative ToolRegistry\n(Native Tools + Discovered MCP Capabilities)"]
    end

    USER_INPUT --> DECOMPOSER
    DECOMPOSER --> TASK_BUILDER

    %% Target Flow
    TASK_BUILDER --> ROUTER
    ROUTER -->|High-Confidence Built-in Intent| FAST_PATH
    ROUTER -->|Complex / Multi-Tool / MCP Intent| INTELLIGENT_PATH
    DYNAMIC_CATALOG -->|Inject Metadata & Schemas| INTELLIGENT_PATH
    FAST_PATH --> CANONICAL_SCHEMA
    INTELLIGENT_PATH --> CANONICAL_SCHEMA
    CANONICAL_SCHEMA --> SCHEDULER
```