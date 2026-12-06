# 02 — Intelligence Architecture

| Property | Value |
| :--- | :--- |
| **Project** | Aryntra Tarka |
| **Sprint** | T-MCP-00 — Architecture Discovery & System Mapping |
| **Inspection Date** | 2026-04-03 |
| **Branch** | `investigation/t-mcp-00-architecture-discovery` |
| **Baseline Commit** | `206cb9f` |
| **Phase** | Phase 2 — Intelligence Architecture |

## 1. Executive Summary

This document establishes the verified implementation of Tarka's intelligence pipeline—from user input processing and goal decomposition to tool selection, execution coordination, prompt synthesis, and language model inference.

## 2. Live Request Flow vs Parallel Generation (VERIFIED)

One of the most critical discoveries of T-MCP-00 is the relationship between the two planner modules coexisting in the repository:

* **Active Live Path (`backend/agent/planner/planner.py`):**
  * The live planner is deterministic and rule/regex-based.
  * It is instantiated directly in `backend/agent/services/agent.py` and passed into `AgentRuntime`.
* **Parallel Evaluated Generation (`backend/planner/intelligent_planner.py`):**
  * Contains an LLM-based multi-step planner (`IntelligentPlanner`) with zero-shot JSON plan generation, intent classification (`IntentClassifier`), and prompt builder (`PromptBuilder`).
  * **Adoption Status:** Not wired into the active `agent.services.agent` runtime factory. It is retained in `backend/planner/` and exercised by offline planner evaluation test suites (`backend/planner/tests/test_planner_evaluation.py`).
  * `AgentRuntime` imports only `GoalDecomposer` (`backend/planner/goal_decomposer.py`), `Goal` model (`backend/planner/models/goal.py`), and `normalize_expression` from this package.

## 3. End-to-End Intelligence Pipeline (VERIFIED)

```text
User Request
     │
     ▼
AgentRuntime.process() / process_stream()
     │
     ├── 1. Memory Restore (ConversationPersistence.load_history)
     ├── 2. Goal Decomposition (GoalDecomposer.decompose -> list[Goal])
     │
     ▼
Sequential Goal Loop -> Planner.plan(goal.description)
     │
     ├── Priority 1: Calculator (Regex match + Expression Normalizer)
     ├── Priority 2: DateTime (Regex keyword bank)
     ├── Priority 3: Filesystem (Regex keyword + Path extractor)
     ├── Priority 4: Weather Plugin (Regex match + Registry capability check)
     └── Priority 5: Fallback -> Direct LLM (No tools selected)
     │
     ▼
_build_tasks() -> list[ExecutionTask]
     │
     ▼
ExecutionScheduler.run(tasks) [backend/runtime/execution/scheduler.py]
     │
     ├── on_task_start -> EventBus broadcast + SSE __EXECUTION_EVENT__
     ├── ToolRegistry.execute_structured(tool, **params)
     └── on_task_complete -> EventBus broadcast + SSE __EXECUTION_EVENT__
     │
     ▼
ResponseComposer.build_prompt(context, memory)
     │
     ├── Direct / Single Tool / Multi Tool / Partial Failure Template
     └── Mandatory Numerical Integrity Rules (Strict Anti-Hallucination)
     │
     ▼
OllamaLLMProvider.generate_stream(prompt) -> Final Answer Stream
     │
     ▼
Persistence & Metadata Emission (__METADATA__, stage: COMPLETED)

```

## 4. Component Deep-Dive (VERIFIED)

### 4.1 Goal Decomposition (`backend/planner/goal_decomposer.py`)

* Executes before planning to break multi-part requests into discrete sub-goals.
* Splits text using connector phrases: `"after that"`, `"followed by"`, `"and then"`, `"finally"`, `"next"`, `"then"`, `"also"`, `"and"`.
* Cleans punctuation artefacts (strips trailing `,`, `.`, `!`, `?`, `;`, `:`).
* Detects single-step dependencies using reference heuristics (`"it"`, `"them"`, `"the result"`, `"the temperature"`, `"the output"`).

### 4.2 Live Request Planner (`backend/agent/planner/planner.py`)

* Deterministic regex matcher evaluating incoming goal descriptions against strict keyword banks.
* **Calculator Routing:** Detects calculation verbs, word operators (`"plus"`, `"times"`, `"divided by"`), powers, and fractions. Invokes `normalize_expression` from `backend/planner/normalizers/expression_normalizer.py`.
* **Plugin-Aware Weather Routing:** Checks `_is_weather_intent(text)` and verifies `self._plugin_registry.has_tool("weather")` dynamically before scheduling.
* **Plan Structure:** Returns `ExecutionPlan(steps=[ExecutionPlanStep(tool_name, parameters)])`.

### 4.3 Execution Scheduling (`backend/runtime/execution/scheduler.py`)

* `AgentRuntime._build_tasks()` maps each `Goal` and its first `ExecutionPlanStep` into an `ExecutionTask`.
* `ExecutionScheduler.run(tasks)` orchestrates execution:
* Non-tool tasks complete immediately with empty output for direct LLM handling.
* Tool tasks execute via `registry.execute_structured(task.tool_name, **task.parameters)`.
* Errors (`ToolError` or unexpected exceptions) are trapped into `ExecutionResult(success=False, error=...)` without aborting the loop.
* Results are mapped into `StepResult` entries inside `ExecutionContext`.



### 4.4 Prompt Synthesis & Response Composer (`backend/agent/runtime/response_composer.py`)

* Assembles prompt from completed `ExecutionContext` and `ConversationMemory`.
* **Prompt Strategies:**
* **Direct Conversational:** Short conversational queries.
* **Direct Substantive:** Triggered by substantive verbs (`"plan"`, `"analyze"`, `"explain"`, `"create"`) or word count > 8.
* **Direct With History:** Formats prior turns (`User: ...`, `Tarka: ...`).
* **Single / Multi-Tool:** Formats raw tool outputs.
* **Partial / All Failure:** Informs user of tool errors with practical alternatives.


* **Numerical Integrity Rules (`_NUMERICAL_INTEGRITY_RULES`):** Injected into every tool prompt. Strictly forbids approximation, rounding, or rephrasing (`"approximately"`, `"about"`, `"around"`, `"roughly"`).

### 4.5 LLM Provider Layer (`backend/providers/llm/`)

* **Abstract Contract (`base.py`):** `BaseLLMProvider` with `generate()`, `generate_stream()`, and `ping()`.
* **Ollama Implementation (`ollama.py`):** Wraps `ollama.AsyncClient(host=settings.ollama_base_url)` with model defaulting to `llama3.2`. Uses `client.generate(stream=True)` for token streaming.

## 5. Intelligence Architectural Strengths & Gaps

### Strengths

* **Deterministic Latency on Tool Selection:** Rule-based planning resolves tool selection in sub-millisecond time without LLM round-trip overhead.
* **Failure Isolation:** Step/task failures do not crash the runtime; partial successes are passed to `ResponseComposer` for natural error communication.
* **Strict Anti-Hallucination Guardrails:** Prompt engineering enforces verbatim numerical reproduction from tool outputs.
* **Execution Transparency:** Runtime emits granular events (`EXECUTING_GOAL`, `COMPLETED_GOAL`, `EXECUTING_STEP`, `COMPLETED_STEP`) to SSE and WebSocket listeners.

### Limitations & Gaps

* **Single-Step Goal Restriction:** `AgentRuntime._build_tasks()` only schedules `plan.steps[0]` per goal (`first_step = plan.steps[0]`). Plans containing multiple sequential tool steps per single goal are truncated.
* **Keyword Fragility:** Rule-based intent detection is vulnerable to syntax variations or phrasing outside regex banks.
* **Dormant `IntelligentPlanner`:** The LLM-based `IntelligentPlanner` in `backend/planner/` is disconnected from live production traffic.

## 6. Files Examined in Phase 2

* `backend/agent/planner/planner.py`
* `backend/agent/runtime/runtime.py`
* `backend/agent/runtime/plan_executor.py`
* `backend/agent/runtime/response_composer.py`
* `backend/agent/runtime/execution_context.py`
* `backend/agent/runtime/variable_resolver.py`
* `backend/agent/runtime/result_registry.py`
* `backend/planner/goal_decomposer.py`
* `backend/planner/intelligent_planner.py`
* `backend/planner/intent_classifier.py`
* `backend/planner/execution_plan.py`
* `backend/planner/prompt_builder.py`
* `backend/planner/tool_metadata.py`
* `backend/planner/normalizers/expression_normalizer.py`
* `backend/providers/llm/base.py`
* `backend/providers/llm/ollama.py`
* `backend/runtime/execution/scheduler.py`
* `backend/runtime/execution/task.py`
* `backend/runtime/execution/result.py`

```