# Phase 3B: Capability & Plugin Ecosystem Discovery

## 1. Capability Layer Overview & Evidence

Aryntra Tarka features a dual capability architecture:
1. **Built-in Tools**: Native, synchronous CPU-bound operations (`calculator`, `datetime`, `filesystem`).
2. **Dynamic Plugins**: Modular, asynchronous integrations adhering to the `PluginBase` SDK (`weather`, external providers).

**Evidence Status:**
* `BaseTool` & `ToolRegistry`: VERIFIED (`backend/agent/tools/base.py`, `registry.py`)
* `PluginAdapter`: VERIFIED (`backend/agent/tools/plugin_adapter.py`)
* `PluginBase` & `PluginLifecycle`: VERIFIED (`backend/runtime/plugins/base.py`, `lifecycle.py`)
* `PluginManager` & `PluginLoader`: VERIFIED (`backend/runtime/plugins/manager.py`, `loader.py`)
* `WeatherPlugin` & Location Resolver: VERIFIED (`backend/plugins/weather/tool.py`, `location_resolver.py`, `service.py`)
* Dormant Prompt Registry: VERIFIED (`backend/tools/tool_registry.py`)

---

## 2. Tool Registry & Built-in Capabilities

### 2.1 Agent Tool Interface (`backend/agent/tools/base.py`)

All tools register as subclasses of `BaseTool`:

```python
class BaseTool(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...
    @property
    @abstractmethod
    def description(self) -> str: ...
    @abstractmethod
    def execute(self, **kwargs: Any) -> str: ...

```

### 2.2 Active Built-in Tools (`backend/agent/tools/`)

* **`CalculatorTool` (`calculator.py`):**
* Safe arithmetic evaluation using Python AST parsing (`ast.parse(mode="eval")`). Evaluates binary ops, unary ops, and permitted math functions (`sqrt`, `abs`, `round`, `floor`, `ceil`).
* Explicitly rejects `eval()`, arbitrary functions, and non-whitelisted AST nodes.
* Implements `execute_structured()` to return exact floats alongside formatted strings.


* **`DateTimeTool` (`datetime_tool.py`):**
* Provides local datetime strings and structured components (`hour`, `minute`, `second`, `date`, `time`, `timestamp`).


* **`FileSystemTool` (`filesystem.py`):**
* Read-only directory listing.
* Enforces security sandbox: verifies `target.resolve()` starts with project working root `Path.cwd()`, raising `ToolError` on path traversal attempts.



---

## 3. Dynamic Plugin SDK & Lifecycle Architecture

### 3.1 Plugin SDK Contract (`backend/runtime/plugins/base.py`)

```python
class PluginBase(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...
    @property
    @abstractmethod
    def description(self) -> str: ...
    @property
    @abstractmethod
    def version(self) -> str: ...
    @property
    def input_schema(self) -> Dict: return {}
    @property
    def output_schema(self) -> Dict: return {}
    @abstractmethod
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]: ...
    def health_check(self) -> bool: return True

```

### 3.2 Plugin Lifecycle State Machine (`backend/runtime/plugins/lifecycle.py`)

```text
 [REGISTERED] --(First Use / Bootstrap)--> [LOADING]
                                               |
                       +-----------------------+-----------------------+
                       |                                               |
                   (Success)                                        (Failure)
                       v                                               v
                    [READY] <-------------------------------------- [FAILED]
                       |
                  (Execute)
                       v
                    [BUSY]
                       |
                 (Complete)
                       v
                    [IDLE] --(Explicit Unload)--> [UNLOADED]

```

### 3.3 `PluginManager` & Lazy Loading (`backend/runtime/plugins/manager.py`)

* Plugins are registered as factory functions without instantiating them at startup.
* Instantiation occurs on first execution demand (`manager.get(name)`).
* `PluginLifecycle` records monotonic timestamps (`registered_at`, `loaded_at`, `last_executed_at`), execution counts, and active error messages.

### 3.4 Plugin-to-Tool Bridging (`backend/agent/tools/plugin_adapter.py`)

* `PluginAdapter` wraps a `PluginBase` instance as a `BaseTool`.
* `execute()` and `execute_structured()` run `plugin.health_check()` before delegating to `await plugin.execute(input_data=kwargs)`.
* Translates structured dictionary output into formatted string responses for prompt composition.

---

## 4. Live Integration: Open-Meteo Weather Pipeline

The live weather capability demonstrates the full end-to-end integration stack:

1. **Trigger:** `WeatherPlugin.execute({"location": "Tokyo"})`.
2. **Location Resolution:** `LocationResolver.resolve()` checks `RuntimeCache` (`geocoding` namespace). On miss, queries Open-Meteo Geocoding API via `IntegrationClient` and stores in cache with a 7-day TTL.
3. **Context Injection:** Sets `location` entity and `location.*` keys in `SharedContext`.
4. **Weather Fetching:** `WeatherService.get_weather()` checks `RuntimeCache` (`weather` namespace). On miss, executes Open-Meteo Forecast API with retry policy via `IntegrationClient` and caches for 10 minutes.
5. **Output Normalization:** Translates WMO weather codes (e.g., Code 0 → `"Clear Sky"`, Code 95 → `"Thunderstorm"`) and outputs structured response.

---

## 5. Architectural Inconsistencies & Parallel Registries

* **Dual Tool Registry (`D-007` / `D-010`):**
* Live execution uses `backend/agent/tools/registry.py` (`ToolRegistry` holding `BaseTool` / `PluginAdapter` instances).
* An isolated metadata registry exists at `backend/tools/tool_registry.py` (`ToolRegistry` holding `ToolMetadata`). It defines prompts for tools not implemented in live execution (`clipboard`, `password_generator`, `system_info`).


* **Duplicate Plugins vs Built-in Tools:**
* `backend/plugins/calculator/tool.py` and `backend/plugins/filesystem/tool.py` exist in parallel with `backend/agent/tools/calculator.py` and `backend/agent/tools/filesystem.py`. `plugin_bootstrap.py` skips the plugin versions because built-in tools take precedence.



```