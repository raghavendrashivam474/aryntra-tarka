# Phase 5B: Provider Contracts & Network Topology

## 1. Executive Summary & Evidence Classification
Aryntra Tarka interfaces with external services across two distinct categories:
1. **Tool Integration Providers**: External public Web APIs providing real-world capabilities (Open-Meteo Geocoding and Forecast APIs).
2. **Intelligence Providers**: Local Ollama instance delivering LLM generation and text embeddings.

Evidence Status:
- Open-Meteo Geocoding & Weather Providers: VERIFIED (`backend/plugins/weather/providers/`)
- Ollama LLM Provider: VERIFIED (`backend/providers/llm/ollama.py`)
- Ollama Embedding Provider: VERIFIED (`backend/providers/embeddings/ollama.py`)
- Settings & Network Endpoints: VERIFIED (`backend/config/settings.py`)

---

## 2. External Capability Providers

### 2.1 Open-Meteo Geocoding API (`open-meteo-geocoding`)
- **Base URL**: `https://geocoding-api.open-meteo.com/v1/search`
- **Method**: HTTP GET
- **Parameters**: `name=<query>`, `count=10`, `language=en`, `format=json`, `country=<optional>`
- **Cache Strategy**: Integrated with `RuntimeCache` (`geocoding` namespace, TTL 7 days).
- **Ranking Engine (`LocationResolver`)**: Multi-factor candidate scoring evaluating exact name (+50), country code match (+30), administrative division (+20), log-scaled population (+15), and first-result bias (+5). Rejects results below 0.10 confidence.

### 2.2 Open-Meteo Forecast API (`open-meteo-weather`)
- **Base URL**: `https://api.open-meteo.com/v1/forecast`
- **Method**: HTTP GET
- **Parameters**: `latitude=<float>`, `longitude=<float>`, `current=temperature_2m,apparent_temperature,wind_speed_10m,weather_code,is_day`, `wind_speed_unit=kmh`, `temperature_unit=celsius`, `forecast_days=1`
- **Cache Strategy**: Integrated with `RuntimeCache` (`weather` namespace, TTL 10 minutes).
- **Transformation**: Maps WMO numeric weather codes to canonical descriptions via internal translation table.

---

## 3. Local Intelligence Provider Contracts (Ollama)

### 3.1 LLM Generation Contract (`backend/providers/llm/ollama.py`)
- **Target Endpoint**: Configured via `OLLAMA_BASE_URL` (default: `http://localhost:11434`).
- **Client**: `ollama.AsyncClient(host=settings.ollama_base_url)`.
- **Methods**:
  - `generate(prompt: str) -> str`: Unary generation via `client.generate(model, prompt)`.
  - `generate_stream(prompt: str) -> AsyncIterator[str]`: Token streaming yielding chunks in real time.
  - `ping() -> bool`: Verifies daemon availability via `client.list()`.

### 3.2 Embedding Contract (`backend/providers/embeddings/ollama.py`)
- **Target Endpoint**: Same `OLLAMA_BASE_URL` daemon.
- **Model**: Configured via `OLLAMA_DEFAULT_EMBEDDING_MODEL` (default: `nomic-embed-text`).
- **Interface**: `embed(text: str) -> list[float]`.
- **Status**: VERIFIED as implemented and healthy, but currently dormant in active execution flow (retrieval subsystem has not been linked).

---

## 4. Network Topology & Inconsistencies

```
+-------------------------------------------------------------+
| Aryntra Tarka Host |
| |
| +-----------------------+ +-----------------------+ |
| | FastAPI Backend | | Local Ollama Daemon | |
| | (Port 8000) | | (Port 11434) | |
| +-----------+-----------+ +-----------^-----------+ |
| | | |
| | httpx HTTP/2 (AsyncClient) | ollama HTTP |
| v | |
+---------------+-----------------------------+---------------+
|
| Outbound HTTPS (TLS 1.3)
v
+-------------------------------------------------------------+
| External Cloud APIs |
| |
| - https://geocoding-api.open-meteo.com (Search API) |
| - https://api.open-meteo.com (Forecast API) |
+-------------------------------------------------------------+
```

### Architectural Discrepancies
- **D-015: Stale Pycache Artifact (VERIFIED)**: `backend/providers/llm/__pycache__/xai.cpython-313.pyc` is present in the working tree, but `xai.py` does not exist in the source tree and no references exist in code.
- **D-016: Dormant Embedding Capability (VERIFIED)**: `OllamaEmbeddingProvider` is fully implemented and tested, but never called during runtime conversation or tool execution.
