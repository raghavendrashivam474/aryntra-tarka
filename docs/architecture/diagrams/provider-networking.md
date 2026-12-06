# Integration & Provider Networking Topology

```mermaid
flowchart TD
    subgraph Host ["Aryntra Tarka Runtime Host"]
        subgraph App ["FastAPI Application (Port 8000)"]
            RT["AgentRuntime"]
            SERVICE["WeatherService"]
            RESOLVER["LocationResolver"]
            LLM_PROV["OllamaLLMProvider"]
            EMB_PROV["OllamaEmbeddingProvider (Dormant)"]
            CACHE["RuntimeCache (MemoryCache)"]
            INTEG["IntegrationClient"]
            POOL["RuntimeHttpClient (httpx AsyncClient, Pool 100)"]
        end

        subgraph LocalDaemons ["Local AI Services"]
            OLLAMA["Ollama Service (Port 11434)"]
        end
    end

    subgraph ExternalAPIs ["External Public APIs (HTTPS)"]
        OM_GEO["Open-Meteo Geocoding API\n(geocoding-api.open-meteo.com)"]
        OM_WEATHER["Open-Meteo Forecast API\n(api.open-meteo.com)"]
    end

    RT -->|Prompt Composition| LLM_PROV
    LLM_PROV -->|HTTP POST /api/generate| OLLAMA
    EMB_PROV -.->|Dormant /api/embeddings| OLLAMA

    RT -->|Weather Tool Call| SERVICE
    SERVICE --> RESOLVER

    RESOLVER -->|Check 'geocoding' Cache| CACHE
    RESOLVER -->|Cache Miss: Geocode| INTEG

    SERVICE -->|Check 'weather' Cache| CACHE
    SERVICE -->|Cache Miss: Forecast| INTEG

    INTEG -->|Managed Pool| POOL
    POOL -->|HTTPS GET /v1/search| OM_GEO
    POOL -->|HTTPS GET /v1/forecast| OM_WEATHER
```