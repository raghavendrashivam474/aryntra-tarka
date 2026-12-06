# Intelligence Pipeline Diagram

```mermaid
flowchart TB
    subgraph ClientLayer["Client Interaction"]
        UserMsg["User Message\n(session_id, raw text)"]
        StreamConsumer["SSE Stream Reader / UI"]
    end

    subgraph RuntimeOrchestration["AgentRuntime (agent/runtime/runtime.py)"]
        Init["process() / process_stream()\nEmit UNDERSTANDING Stage"]
        PersistUser["ConversationPersistence.save_message('user')\nMemory Reconstitution"]
        Decomp["GoalDecomposer (planner/goal_decomposer.py)\nSplit by connectors: 'and then', 'after that'"]
        EmitPlanning["Emit PLANNING Stage"]
    end

    subgraph PlanningLayer["Planning Layer (agent/planner/planner.py)"]
        RulePlanner["Planner.plan(goal.description)\n(Rule & Regex Intent Classifier)"]
        
        subgraph IntentPriority["Rule-Based Routing Priority"]
            direction TB
            CalcRule["1. Math Keywords & Regex -> CalculatorTool"]
            DateRule["2. DateTime Keywords -> DateTimeTool"]
            FSRule["3. Filesystem Keywords & Path -> FileSystemTool"]
            WeatherRule["4. Weather Regex + Plugin Check -> WeatherPlugin"]
            DirectRule["5. Unmatched -> Direct LLM (No Tools)"]
        end

        TaskBuilder["_build_tasks()\nMap Goal + PlanStep[0] -> ExecutionTask"]
    end

    subgraph ExecutionLayer["Runtime Execution (runtime/execution/scheduler.py)"]
        Scheduler["ExecutionScheduler.run(tasks)"]
        HookStart["on_task_start -> Emit EXECUTING_GOAL & EXECUTING_STEP\nPublish to EventBus"]
        ToolExec["registry.execute_structured(tool_name, **params)"]
        HookEnd["on_task_complete -> Emit COMPLETED_GOAL / FAILED_GOAL\nPublish to EventBus"]
        ContextWriter["_apply_results_to_context()\nPopulate ExecutionContext"]
    end

    subgraph CompositionLayer["Response Synthesis (agent/runtime/response_composer.py)"]
        Composer["ResponseComposer.build_prompt(context, memory)"]
        
        subgraph PromptBranches["Template Selection"]
            DirectPrompt["Direct Conversational / Substantive / History"]
            SingleToolPrompt["Single Tool Result + Numerical Integrity Rules"]
            MultiToolPrompt["Multi-Tool Results + Numerical Integrity Rules"]
            FailPrompt["Partial Failure / All Failed Templates"]
        end

        LLMProvider["OllamaLLMProvider.generate_stream(prompt)\n(Ollama AsyncClient: llama3.2)"]
    end

    subgraph Finalization["Response Delivery & Persistence"]
        PersistAssistant["ConversationPersistence.save_message('assistant')"]
        EmitMeta["Emit __METADATA__ + COMPLETED Stage"]
    end

    %% Flow Connections
    UserMsg --> Init
    Init --> PersistUser --> Decomp --> EmitPlanning --> RulePlanner
    RulePlanner --> IntentPriority --> TaskBuilder --> Scheduler
    Scheduler --> HookStart --> ToolExec --> HookEnd --> ContextWriter
    ContextWriter --> Composer --> PromptBranches --> LLMProvider
    LLMProvider -- "Yield text tokens" --> StreamConsumer
    LLMProvider --> PersistAssistant --> EmitMeta --> StreamConsumer
```