# DataPilot

DataPilot is a multi-tenant document intelligence application. Teams upload documents, DataPilot indexes them into a vector store, and users ask grounded questions with citations. The backend is FastAPI, the UI is built with PyDataUI, and retrieval uses Gemini embeddings + Qdrant with LangGraph/LangChain.

## Features

- Organization-scoped authentication with JWT (`owner`, `admin`, `member`).
- Document upload and background indexing for PDF, DOCX, TXT, CSV, and XLSX.
- Cited RAG question answering over an organization's own documents.
- Bring-your-own-key (BYOK) Gemini API keys, encrypted at rest per organization.
- Optional deployment-wide Gemini key as a fallback.
- Per-route API rate limiting backed by Redis (slowapi).
- PyDataUI dashboard, chat, and settings pages mounted under `/ui`.
- Alembic migrations for PostgreSQL and Celery workers for ingestion.

## Stack

| Layer | Technology |
| --- | --- |
| API | FastAPI, Granian / Uvicorn |
| UI | PyDataUI, mounted at `/ui` |
| Database | PostgreSQL, SQLAlchemy async, Alembic |
| Vector store | Qdrant (`datapilot-ai` collection, cosine) |
| Embeddings / LLM | Gemini (`gemini-embedding-001`, LangChain Google GenAI) |
| Orchestration | LangGraph + LangChain tools/checkpointing |
| Queue | Redis + Celery (`document_processing` queue) |
| Rate limiting | slowapi + Redis |
| Secrets | Fernet encryption (`cryptography`) |

## Architecture

```text
Browser
  |
  v
PyDataUI (/ui)  --->  FastAPI (/auth, /documents, /settings)
                          |            |             |
                          v            v             v
                     PostgreSQL      Qdrant        Redis
                    (tenants,      (vectors,     (rate limits,
                     documents,     payloads)     Celery broker)
                     chunks)
                          ^
                          |
                    Celery worker
                 (document_processing)
```

Document ingestion:

1. Upload is validated (extension, MIME type, size) and the file is stored locally.
2. A `documents` row is created with status `queued`.
3. A Celery task is dispatched, and the file is chunked and embedded with Gemini.
4. Chunks/vectors are stored in PostgreSQL and Qdrant.
5. Status moves through `queued` -> `processing` -> `indexed`, or `failed`.

Queries run through a LangGraph agent with a search tool scoped to the caller's organization. Answers include citations from retrieved chunks.

## Project layout

```text
main.py                     FastAPI application entrypoint, middleware, health routes
core/
  config.py                 Pydantic settings loaded from .env
  rate_limiter.py           Shared slowapi Limiter (Redis-backed)
  llm.py                    Gemini LLM, LangGraph agent, Postgres checkpointer
  security.py               JWT creation/validation, password hashing
  crypto.py                 Fernet encryption for stored API keys
api/
  deps.py                   Auth dependencies, role checks, DB session
  v1/auth.py                Register, login, profile, admin check
  v1/documents.py           Upload, list, delete, query; upload/query rate limits
  v1/settings.py            BYOK Gemini key management
db/                         Models and async session setup
services/                   Auth, documents, settings, embeddings, retrieval, RAG tools
workers/
  celery_app.py             Celery configuration (Redis broker/backend)
  document_tasks.py         Document processing task
frontend/
  app.py                    PyDataUI app and page registration
  helpers.py                Navigation, API client helpers, shared sidebar
  pages/                    login, register, dashboard, chatbot, settings
migrations/                 Alembic environment and versions
tests/                      Unit tests
```

## Quick start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL
- Qdrant (hosted or local via Docker)
- Redis (rate limiting + Celery)
- A Gemini API key is optional at startup; one is required per organization or as `GEMINI_API_KEY` before uploads/queries work.

### 1. Install dependencies

```bash
uv venv --python 3.11
uv pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and replace every value with your own. Never commit `.env` or real credentials.

Minimum configuration:

```dotenv
APP_NAME=DataPilot
APP_ENV=development
DEBUG=false

DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/datapilot
JWT_SECRET_KEY=replace-with-a-long-random-value
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRY_MINUTES=30
SECRETS_ENCRYPTION_KEY=replace-with-a-stable-random-value

REDIS_URL=redis://localhost:6379/0
QDRANT_URL=https://your-cluster.qdrant.io
QDRANT_API_KEY=your-qdrant-api-key
QDRANT_COLLECTION=datapilot-ai
EMBEDDING_DIM=3072

# Optional deployment-wide fallback key for organizations without BYOK.
GEMINI_API_KEY=
```

The database URL must use the async driver (`postgresql+asyncpg://`). A local Qdrant can be started with:

```bash
docker run --rm -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

### 3. Apply migrations

```bash
uv run alembic upgrade head
```

Alembic reads the database URL from the application settings; `alembic.ini` intentionally does not store one. Check the current revision with:

```bash
uv run alembic current
```

### 4. Run the API

```bash
uv run granian --interface asgi main:app --port 8000
```

Alternatives:

```bash
uv run uvicorn main:app --reload --port 8000
uv run main.py
```

- API documentation: http://localhost:8000/docs
- UI: http://localhost:8000/ui
- Health: http://localhost:8000/health
- Database health: http://localhost:8000/DBHealth

### 5. Run the Celery worker

In a separate terminal:

```bash
uv run celery -A workers.celery_app.celery_app worker \
  -Q document_processing --loglevel=INFO
```

Without a worker, uploads are still accepted, but queued Celery processing will not run. The app also schedules an in-process indexing background task after upload.

### 6. First use

1. Open `/ui/register` and create an organization (the first user becomes `owner`).
2. Sign in at `/ui/login`.
3. Add your Gemini API key at `/ui/settings`, or set `GEMINI_API_KEY` on the server.
4. Upload documents from `/ui` and query them from `/ui/chatbot`.

## Environment variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `APP_NAME` | Yes | - | Application name shown in docs and health output. |
| `APP_ENV` | No | `production` | Environment label. |
| `DEBUG` | No | `false` | Debug flag. |
| `DATABASE_URL` | Yes | - | PostgreSQL URL using `postgresql+asyncpg://`. |
| `JWT_SECRET_KEY` | Yes | - | JWT signing key. Also used for secret encryption when no dedicated key is set. |
| `JWT_ALGORITHM` | No | `HS256` | JWT algorithm. |
| `ACCESS_TOKEN_EXPIRY_MINUTES` | No | `30` | Access-token lifetime. |
| `SECRETS_ENCRYPTION_KEY` | Recommended | - | Stable key material for encrypting stored Gemini keys. Falls back to `JWT_SECRET_KEY`. |
| `REDIS_URL` | No | `redis://localhost:6379/0` | Redis for rate limits and Celery. |
| `QDRANT_URL` | Yes | - | Qdrant endpoint. |
| `QDRANT_API_KEY` | Yes | - | Qdrant API key. The legacy `QDRANT_APIKEY` spelling is also honored. |
| `QDRANT_COLLECTION` | No | `datapilot-ai` | Qdrant collection name. |
| `EMBEDDING_DIM` | No | `3072` | Vector size; must match the embedding model. |
| `GEMINI_API_KEY` | No | empty | Deployment-wide fallback key. Leave empty to require BYOK. |
| `FILE_UPLOAD_SIZE` | No | `20` | Maximum upload size in MB. |
| `STORAGE_DIR` | No | `storage/documents` | Local file storage directory. |
| `LOG_LEVEL` | No | `INFO` | Logging level. |

Missing required settings fail application startup with a Pydantic validation error. `GEMINI_API_KEY` is optional: without it, each organization must store its own key.

## API overview

All document and settings routes require `Authorization: Bearer <token>` unless noted.

### Authentication

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/auth/register` | Create an organization and its owner account; returns a token. |
| `POST` | `/auth/login` | Log in with organization slug, email, and password. |
| `GET` | `/auth/me` | Return the authenticated user. |
| `GET` | `/auth/admin_check` | Owner/admin-only access check. |

### Documents

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/documents/upload` | Upload one file (multipart `file`); supported: PDF, DOCX, TXT, CSV, XLSX, max 20 MB. |
| `GET` | `/documents/` | List up to 100 documents for the caller's organization. |
| `DELETE` | `/documents/{document_id}` | Delete a document, its vectors, and its stored file. |
| `POST` | `/documents/query` | Ask a question. Body: `{"id": "<thread-id>", "query": "..."}`. |

`id` in `/documents/query` is the LangGraph checkpoint/thread identifier used for conversation state, not a document ID.

### Settings (BYOK)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/settings` | Return key status: `has_personal_key`, `gemini_api_key_preview`, `deployment_key_available`, `active_key_source`. |
| `PUT` | `/settings` | Store/replace the organization Gemini key. Owner/admin only. |
| `DELETE` | `/settings` | Remove the organization key (falls back to deployment key). Owner/admin only. |
| `POST` | `/settings/test` | Validate a provided key, or the currently active key if none is provided. |

### Health

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Liveness; rate limited to 2 requests/minute per client IP. |
| `GET` | `/DBHealth` | PostgreSQL connectivity check. |

### Examples

```bash
# Login
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"organization_slug":"acme","email":"owner@example.com","password":"secret123"}' \
  | python -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')

# Upload
curl -X POST http://localhost:8000/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@report.pdf"

# Query
curl -X POST http://localhost:8000/documents/query \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"id":"thread-1","query":"What are the key risks?"}'
```

A successful query returns:

```json
{
  "status": "success",
  "answer": "The key risks are ...",
  "citation": []
}
```

## Rate limiting

Rate limiting is implemented with slowapi and a Redis backend. It is **per-route opt-in**: a route is limited only when it is decorated with `@limiter.limit(...)`. This is why the limiter appears only in a few files:

- `core/rate_limiter.py` creates the shared `Limiter` instance.
- `main.py` registers `app.state.limiter` and the `RateLimitExceeded` exception handler.
- `api/v1/documents.py` decorates the routes it wants to limit.

Routes without a decorator (most auth, settings, list, and delete routes) are not rate limited.

Current limits:

| Route | Limit |
| --- | --- |
| `GET /health` | `2/minute` |
| `POST /documents/upload` | `3/month` (adjust as needed) |
| `POST /documents/query` | `1/minute` |

Limits are keyed by client IP (`slowapi.util.get_remote_address`). Because `headers_enabled=True` is set on the limiter, decorated endpoints may return `X-RateLimit-*` headers, and excess requests return HTTP 429:

```json
{"error": "Rate limit exceeded: 1 per 1 minute"}
```

### Adding a limit to another router endpoint

Apply the limiter **below** the router decorator, and include `request` and `response` parameters:

```python
from fastapi import Request, Response
from core.rate_limiter import limiter

@router.get("/")
@limiter.limit("30/minute")
async def list_documents(
    request: Request,
    response: Response,
    current_user: current_user,
    session: database_session,
):
    ...
```

Rules:

1. The route must declare `request: Request`. Without it, slowapi raises at import time:
   `Exception: No "request" or "websocket" argument on function ...`
2. Because the limiter has `headers_enabled=True`, the route must also declare `response: Response`. Without it, requests fail at runtime.
3. Keep `@router.<method>` above `@limiter.limit(...)`. Reversing the order registers the undecorated function and the limit silently does not apply.
4. Authentication and request-validation failures (401/422) happen before the endpoint wrapper runs, so they do not consume quota.

### Applying a default limit to every route

If you want a global default instead of per-route decorators, pass `default_limits` to the limiter and add `SlowAPIMiddleware`:

```python
# core/rate_limiter.py
limiter = Limiter(
    key_func=get_remote_address,
    key_prefix="datapilot",
    storage_uri=settings.redis_url,
    headers_enabled=True,
    default_limits=["120/minute"],
)

# main.py, after the app is created
from slowapi.middleware import SlowAPIMiddleware
app.add_middleware(SlowAPIMiddleware)
```

This applies to every route, including `/ui`, static assets, and `/docs`, so per-route decorators are usually the safer choice for this project.

### Deployment notes

- With multiple API workers, every worker shares the same limits through Redis.
- Behind a proxy/load balancer, `get_remote_address` may see the proxy IP for all users. Use a `key_func` that trusts `X-Forwarded-For` only from known proxies, or key limits by authenticated user.
- If Redis is unavailable, limited routes can return errors; rate limiting is not fail-open by default.

## BYOK Gemini keys

Key resolution order:

1. The organization's encrypted key stored through `/settings`.
2. The deployment fallback `GEMINI_API_KEY`.
3. None: uploads and queries return HTTP 400 with a message to add a key.

Stored keys are encrypted with Fernet. Key material is derived from `SECRETS_ENCRYPTION_KEY` if set, otherwise from `JWT_SECRET_KEY`. Set a stable `SECRETS_ENCRYPTION_KEY` before storing keys in production; changing the encryption source makes existing stored keys unreadable (they must be re-entered).

Only `owner` and `admin` users can set or remove the organization key. Any authenticated member can read the key status and test the active key.

## Document processing notes

- Supported formats: `.pdf`, `.docx`, `.txt`, `.csv`, `.xlsx` with matching MIME type.
- Upload limit: 20 MB by default (`FILE_UPLOAD_SIZE`).
- Uploads require an available Gemini key before the file is stored.
- Statuses: `uploaded`, `queued`, `processing`, `indexed`, `failed`.
- Celery task: `workers.document_tasks.process_document` on queue `document_processing`; retries up to 3 times.
- The current upload path dispatches both a Celery task and an in-process FastAPI background indexing task. Avoid running both indexing paths twice in production, or make indexing idempotent.
- The Qdrant collection is created automatically at startup if it does not exist, with payload indexes on `metadata.organization_id` and `metadata.document_id`.

## Frontend routes

| Path | Page |
| --- | --- |
| `/ui/` | Documents dashboard |
| `/ui/chatbot` | RAG chat |
| `/ui/settings` | Gemini key settings |
| `/ui/login` | Sign in |
| `/ui/register` | Create an organization |

The dashboard and chat require an authenticated session; unauthenticated visitors are redirected to `/ui/login`. Page links must be built with `app_route(...)` so they work when the UI is mounted under `/ui`.

## Migrations

```bash
uv run alembic upgrade head
uv run alembic current
uv run alembic revision --autogenerate -m "describe change"
```

The Alembic environment reads `DATABASE_URL` from application settings and converts it to the `postgresql+asyncpg` driver. Never put a database URL or password in `alembic.ini`.

## Tests

```bash
uv run pytest
```

Test modules cover chunking, document models, extraction, health, frontend helpers, and database connectivity. Some legacy UI/database tests are environment-dependent and may fail without a running PostgreSQL/Redis instance or after UI changes; check the failure before treating it as a product regression.

## Troubleshooting

**Startup fails with a Pydantic validation error**

One or more required settings are missing (`DATABASE_URL`, `JWT_SECRET_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, `APP_NAME`). Add them to `.env` or the process environment. `GEMINI_API_KEY` is optional.

**`No "request" or "websocket" argument on function` at import**

A router endpoint is decorated with `@limiter.limit(...)` but does not declare `request: Request`. Add it. If the limiter uses `headers_enabled=True`, also add `response: Response`.

**Rate limit never triggers on an endpoint**

- Confirm the endpoint is decorated with `@limiter.limit(...)`; routes without a decorator are unlimited.
- Confirm `@router.<method>` is above `@limiter.limit(...)`.
- Remember that 401/422 responses occur before the limiter and do not count.
- Limits are per client IP, so different source IPs get separate buckets.

**`/documents/query` returns 400 about a Gemini key**

No organization key and no deployment fallback are configured. Add a key in `/ui/settings` or set `GEMINI_API_KEY`.

**Upload returns 503**

The document was stored, but Celery dispatch failed. Check Redis and that the worker is running.

**UI links 404**

Use `app_route(...)` for internal links; the UI is mounted at `/ui`, not at the host root.

**Do not use `test.py` as the application entrypoint**

`test.py` is an experimental scratch file. Run `main:app` (see Quick start). Using `test:app` with Granian will fail.

## Operational notes

- Never commit `.env` or real credentials. Replace all example values before deployment.
- Set `SECRETS_ENCRYPTION_KEY` to a stable secret before storing organization keys.
- Run the Celery worker for reliable document processing; the API process also schedules a background indexing task.
- The frontend is mounted into the API process at `/ui`, so one Granian/Uvicorn service serves both UI and API.
