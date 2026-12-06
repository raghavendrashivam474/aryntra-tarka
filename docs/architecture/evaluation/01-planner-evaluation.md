# 01 — Planner Architecture Evaluation (Workstream A)
> **Priority:** Critical  
> **Source Finding:** `D-010` (Dual Planner Implementations)  
> **Target Subsystems:** `backend/agent/planner/`, `backend/planner/`, `backend/agent/runtime/`  
> **Evidence Standard:** `VERIFIED` via static code analysis and test execution.

---

## 1. Executive Summary
Aryntra Tarka currently contains two mutually incompatible planning subsystems:
1. **Live Production Planner (`backend/agent/planner/planner.py`):** Synchronous regex/keyword-matching engine instantiated directly by `AgentService`. It routes exclusively to four hardcoded capabilities (`calculator`, `datetime`, `filesystem`, and `weather`).
2. **Dormant Intelligent Planner (`backend/planner/intelligent_planner.py`):** Asynchronous LLM-based DAG planner with intent classification (`IntentClassifier`) and dynamic prompt construction (`PromptBuilder`). It is disconnected from `AgentRuntime` and executed only in offline test suites (`backend/planner/tests/`).

**Key Architectural Verdict:**  
Directly swapping the dormant planner into production would trigger immediate runtime crashes due to structural schema mismatches (`steps[0].tool_name` vs `plan[0].tool`), synchronous/asynchronous execution boundary conflicts, missing provider methods (`.chat()` vs `.generate()`), and references to phantom capabilities (`clipboard`, `password_generator`, `system_info`). 

The approved architectural path is **Option C (Incremental Planner Evolution)**: preserve the deterministic regex planner as the sub-millisecond Tier-1 fast path while establishing a unified `BasePlanner` contract, schema adapter, and dynamic capability catalog for Tier-2 intelligent planning.

---

## 2. Deep-Dive Comparative Analysis

| Evaluation Dimension | Live Planner (`agent/planner/planner.py`) | Dormant Planner (`planner/intelligent_planner.py`) | Runtime Impact / Conflicts |
| :--- | :--- | :--- | :--- |
| **Execution Mode** | Synchronous: `def plan(self, message: str) -> ExecutionPlan` | Asynchronous: `async def plan(self, user_message: str, history=None) -> ExecutionPlan` | `AgentRuntime._build_tasks()` is synchronous. Calling the dormant planner requires restructuring the goal loop or wrapping with `asyncio.run()`. |
| **Input Signature** | Single goal string: `message: str` | Message string + optional history list: `user_message: str, conversation_history: list[dict] \| None` | Live runtime passes only `goal.description`. It does not pass multi-turn conversation memory into planning. |
| **Plan Model Definition** | `backend.agent.planner.planner.ExecutionPlan` | `backend.planner.execution_plan.ExecutionPlan` | Completely separate dataclasses sharing the same class name in different modules. |
| **Step Representation** | `ExecutionPlanStep(tool_name: str, parameters: dict)` | `PlanStep(step: int, tool: str, parameters: dict, reason: str)` | **Direct Crash Risk:** `AgentRuntime._build_tasks()` accesses `first_step.tool_name`. `PlanStep` defines `tool`, raising `AttributeError`. |
| **Step Array Property** | `plan.steps: list[ExecutionPlanStep]` | `plan.plan: list[PlanStep]` | `AgentRuntime` checks `if plan.steps:`. Evaluating a dormant plan raises `AttributeError: 'ExecutionPlan' object has no attribute 'steps'`. |
| **Tool Registry Coupling** | Injected `ToolRegistry` (`backend/agent/tools/registry.py`) | Static import `get_all_tool_metadata()` (`backend/planner/tool_metadata.py`) | Dormant planner validates against a hardcoded dict that includes non-existent tools (`clipboard`, `password_generator`, `system_info`). |
| **Provider Contract** | Not coupled to LLM provider (Pure regex) | Couples to `self._llm.chat(messages, temperature=0.0)` | `OllamaLLMProvider` and `BaseLLMProvider` implement `generate(prompt)` and `generate_stream(prompt)`. Neither implements `.chat()`. |
| **Multi-Step Scheduling** | Returns list of steps, but `AgentRuntime` truncates to `plan.steps[0]` | Produces multi-step sequential plans (`plan.plan`) with placeholder variables (`WEATHER_TEMP_C`) | Even if multi-step plans are produced, `AgentRuntime._build_tasks()` discards all steps after index 0. |
| **Planning Latency** | **<0.5ms** (deterministic CPU regex) | **800ms – 3,500ms** (local Ollama LLM round-trip) | Drastic latency regression on simple queries if all requests hit the LLM planner. |
| **Failure Handling** | Fallback to empty plan (`steps=[]`) -> Direct LLM | Retries twice on JSON parse failure; falls back to `fallback: true` | Graceful fallback design in both, but dormant planner consumes 3 LLM calls before falling back. |

---

## 3. Options Evaluation

### Option A — Preserve Current Regex Planner
* **Description:** Retain `backend/agent/planner/planner.py` as the sole planner. Deprecate and remove `backend/planner/`.
* **Pros:** Guaranteed sub-millisecond latency; zero risk of prompt injection during planning; zero runtime regressions; simple codebase.
* **Cons:** Cannot dynamically plan for newly discovered MCP tools; relies on hardcoded regex banks; fragile to paraphrasing; incapable of multi-tool reasoning over arbitrary external APIs.
* **Verdict:** REJECTED as a long-term strategy. While safe, it permanently limits Tarka to hardcoded built-ins.

### Option B — Immediate Replacement with Dormant Planner
* **Description:** Point `AgentService` to `IntelligentPlanner`, retire the regex planner, and route all requests through the LLM.
* **Pros:** Instant multi-step plan generation; supports natural language tool selection.
* **Cons:** Breaks production immediately due to schema incompatibilities (`tool_name` vs `tool`), async/sync call mismatches, missing `.chat()` provider method, and references to nonexistent tools. Increases request latency by 1–3 seconds per query.
* **Verdict:** REJECTED. Violates Constitution Principle 1 (Runtime Stability) and sprint safety rules.

### Option C — Incremental Planner Evolution (RECOMMENDED)
* **Description:** Define a unified `BasePlanner` abstract interface. Introduce a Tiered/Hybrid Routing strategy:
  1. **Tier 1 (Fast Path):** Deterministic pattern matching (`IntentClassifier` / Regex) handles high-confidence intents (`CALCULATION`, `DATETIME`, simple conversational fallback) in <1ms.
  2. **Tier 2 (Intelligent Path):** Complex, multi-tool, or external MCP tool requests route to an LLM-backed planner implementing the unified plan schema.
  3. **Schema Bridge:** Standardize on a single canonical `ExecutionPlan` contract compatible with both `AgentRuntime` and `PlanExecutor`.
  4. **Dynamic Metadata:** Point prompt generation to the live `ToolRegistry` so discovered plugins and MCP tools are automatically included in LLM planning prompts.
* **Pros:** Zero regressions for existing capabilities; sub-millisecond execution for standard queries; dynamic scalability for MCP tools; testable behind an explicit feature flag or interface boundary.
* **Cons:** Requires phased migration across Sprints T-MCP-01 and T-MCP-02.
* **Verdict:** ACCEPTED.

---

## 4. Contract Reconciliation Requirements
To achieve Option C without breaking `AgentRuntime`:
1. **Canonical Schema Contract (`backend/agent/planner/schema.py`):**
   ```python
   @dataclass
   class ExecutionPlanStep:
       step_number: int
       tool_name: str
       parameters: dict[str, Any]
       reason: str = ""

   @dataclass
   class ExecutionPlan:
       steps: list[ExecutionPlanStep]
       fallback: bool = False
       reasoning: str = ""
```

2. Provider .chat() Adapter: Provide a standardized .chat(messages) facade on
   BaseLLMProvider that formats messages for models or calls Ollama's native chat endpoint.
3. Runtime Async Normalization: Convert AgentRuntime._build_tasks() from synchronous to 
   asynchronous (async def _build_tasks(...)) so planners can execute async operations 
   without thread-blocking hacks.
