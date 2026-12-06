# Phase 7A: Security Architecture Analysis

## 1. Executive Summary & Evidence Classification

The security posture of Aryntra Tarka reflects a local-first, single-tenant design. While sandboxing of filesystem access and mathematical evaluation is strictly enforced, the application lacks authentication, authorization, and rate limiting across its external endpoints.

**Evidence Status:**
* Missing Authentication / Authorization: VERIFIED (`backend/main.py`, `backend/api/routes/`)
* Permissive CORS Configuration: VERIFIED (`backend/main.py`)
* Filesystem Path Traversal Defense: VERIFIED (`backend/agent/tools/filesystem.py`)
* AST-Based Expression Evaluation Safety: VERIFIED (`backend/agent/tools/calculator.py`)
* Unsanitized HTML / Content Injection: VERIFIED (`frontend/src/components/ChatWindow.tsx`)

---

## 2. Authentication & Authorization Boundaries

### 2.1 Complete Absence of Auth Gates

* **Public Endpoints:** All REST, SSE, and WebSocket endpoints are unauthenticated.
* **Sensitive Operations:**
  * `POST /api/plugins/execute`: Allows arbitrary direct execution of any registered tool with user-supplied arguments.
  * `DELETE /api/chat/sessions/{id}`: Deletes conversation histories without ownership verification.
  * `POST /api/runtime/clear`: Clears process-wide telemetry and event histories.
* **Risk Assessment:** In an unauthenticated local environment, risk is mitigated by network isolation. However, if deployed to cloud PaaS (e.g., Render) as configured in `render.yaml`, endpoints are accessible to the public internet.

### 2.2 Cross-Origin Resource Sharing (CORS) Policy

* `backend/main.py` configures `CORSMiddleware`:

```python
origins = settings.allowed_origins.split(",") if settings.allowed_origins else ["*"]

```

If `ALLOWED_ORIGINS` is unset, it defaults to `["*"]` with `allow_credentials=True`. This allows arbitrary web pages to execute cross-origin requests against local Tarka instances if accessible.

---

## 3. Capability Sandboxing & Input Validation

### 3.1 Filesystem Sandboxing (`backend/agent/tools/filesystem.py`)

The filesystem tool implements defensive path resolution to prevent directory traversal:

```python
target = (_ROOT / path).resolve()
if not str(target).startswith(str(_ROOT)):
    raise ToolError(f"Access denied: '{path}' resolves outside project root.")

```

* Restricts file listings exclusively to subdirectories of `Path.cwd()`.
* Rejects paths attempting `../../` directory escapes.
* Restricts operations strictly to read-only directory enumeration; no file write or deletion logic is exposed.

### 3.2 Mathematical Expression Safety (`backend/agent/tools/calculator.py`)

* Completely eliminates standard Python `eval()` or `exec()`.
* Parses input via Python Abstract Syntax Trees (`ast.parse(expression, mode="eval")`).
* Evaluates nodes against a strict whitelist:
* **Allowed Binary Operators:** `Add`, `Sub`, `Mult`, `Div`, `Pow`, `USub`, `UAdd`, `Mod`, `FloorDiv`.
* **Allowed Functions:** `sqrt`, `abs`, `round`, `floor`, `ceil`.


* Any unapproved AST node (e.g., `ast.Import`, `ast.Call` to non-whitelisted functions, attribute lookups) immediately raises `ToolError`.

---

## 4. Frontend Injection Defense

* Markdown rendering in `frontend/src/components/ChatWindow.tsx` uses `react-markdown` with `remarkGfm`.
* Code blocks are rendered through Prism syntax highlighting without `dangerouslySetInnerHTML`.
* HTML tags within markdown text are treated as plain text strings by default, mitigating Cross-Site Scripting (XSS) risks.

---

## 5. Security Recommendations for MCP Readiness

* **Endpoint Authentication:** Introduce bearer token validation (e.g., `Authorization: Bearer <API_KEY>`) for REST, SSE, and WebSocket connections.
* **MCP Capability Scoping:** Enforce per-client authorization scopes for MCP tools, distinguishing read-only operations (e.g., weather, time) from local file system access.
* **CORS Hardening:** Explicitly disallow wildcard origins when running in non-development environments.

```