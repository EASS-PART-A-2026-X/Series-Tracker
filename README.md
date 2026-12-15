# Series Tracker — TV Series Watch Tracker

**Series Tracker** is a full-stack web application for tracking TV series and anime watch progress. Instead of keeping scattered notes about which season or episode you stopped on, the system centralizes your watchlist with structured metadata—title, genre, season, episode, watch status, and personal notes—and supports AI-assisted entry extraction from free text.

## Vision & Domain Model

1. **Structured Series Repository:** Stores and manages your TV series watchlist (`GET /series`, `POST /series`, `PATCH /series/{id}`, `DELETE /series/{id}`), tracking `title`, `genre`, `season`, `episode`, `status`, and `notes`.
2. **AI-Assisted Entry Extraction:** Converts unstructured text (such as personal reminders, messages, or watchlist notes) via `POST /series/from-text` and the AI service's `POST /extract` endpoint into validated, structured series records ready to be stored and queried.

## System Architecture

The application is built with strict service boundaries separating presentation, business logic/persistence, and AI extraction:

```text
Browser ──► Frontend (Streamlit :8501) ──HTTP──► Backend (FastAPI :8000) ──HTTP──► AI Service (FastAPI :8001)
                                                        │
                                                        ▼
                                                 SQLite Database
```

## Run it

Start all three services from a clean clone using Docker Compose (no `.env` file or API keys required—`AI_MODEL` defaults to `test`):

```bash
docker compose up --build
```

Or start in the background and wait until all three services pass their healthchecks:

```bash
docker compose up --build --wait
```

Then open [http://localhost:8501](http://localhost:8501) in your browser.

### Service Ports & Network Isolation

| Service | Host Port | Container Port | Notes |
|---|---|---|---|
| `frontend` | `127.0.0.1:8501` | `8501` | Streamlit web UI (override host port via `FRONTEND_PORT`) |
| `backend` | `127.0.0.1:8000` | `8000` | FastAPI REST API and `/docs` (override host port via `BACKEND_PORT`) |
| `ai-service` | *Not published* | `8001` | Internal-only on the Compose network (`http://ai-service:8001`); unreachable from `localhost:8001` |

### Stopping & Persistence

Stop and remove containers and the network while **preserving** your watchlist data in the `backend-data` volume (`/app/data/app.db`):

```bash
docker compose down
```

> **Warning:** Running `docker compose down -v` deletes named volumes (`backend-data`), wiping the SQLite database. On the next `docker compose up`, the database will be recreated and re-seeded from scratch.

### Using a Real AI Model

By default, `ai-service` runs with `AI_MODEL=test` (Pydantic AI's `TestModel`: no network calls, no keys, no cost). To use a real model:

1. Copy the template to `.env` (which is git-ignored; never commit `.env`):

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` to set `AI_MODEL=<provider>:<model>` and the matching provider API key (for example `OPENAI_API_KEY=...` or `ANTHROPIC_API_KEY=...`), or configure a local Ollama instance (`AI_MODEL=ollama:<model>` and `OLLAMA_BASE_URL=http://host.docker.internal:11434/v1`).

3. Restart the stack so `ai-service` picks up the new settings:

   ```bash
   docker compose up --build
   ```

## Failure Handling & Retry Policy

Each failure class on `POST /series/from-text` → `POST /extract` is retried by **at most one layer**. `frontend/` never retries `POST /series/from-text` automatically so a lost reply after a commit cannot store a duplicate series.

| Failure | `ai-service` / Transport | `backend` Status | User-Facing UI Message | One Layer That Retries |
|---|---|---|---|---|
| Connection refused / DNS failure | `httpx.ConnectError` / `ConnectTimeout` | `503` | `AI service is unavailable, try again in a minute.` | `backend` (up to 3 attempts, 0.5 s / 1 s backoff; free) |
| Read timeout on `/extract` | `httpx.ReadTimeout` (30 s per attempt) | `503` | `AI service is unavailable, try again in a minute.` | `backend` (up to 3 attempts, 0.5 s / 1 s backoff; paid) |
| Busy or timed-out AI service | HTTP `503` or `504` (`asyncio.timeout(25.0)`) | `503` | `AI service is unavailable, try again in a minute.` | `backend` (up to 3 attempts, 0.5 s / 1 s backoff; paid) |
| Budget / usage limit exceeded | HTTP `429` (`UsageLimitExceeded`) | `503` | `AI service is unavailable, try again in a minute.` | None (fail fast after 1 attempt) |
| Invalid / malformed model output | HTTP `502` (`UnexpectedModelBehavior`) | `502` | `AI returned something unusable. Try rewording the series text.` | `ai-service` agent (`retries=2`), never `backend` |
| Provider error or unreachable | HTTP `500` (`ModelHTTPError` / `ModelAPIError`) | `503` | `AI service is unavailable, try again in a minute.` | Provider SDK only, never `backend` |
| Broken contract / unexpected `4xx` | Other `4xx` or invalid JSON shape on `200` | `502` | `AI returned something unusable. Try rewording the series text.` | None (fail fast after 1 attempt) |

## AI Evaluations

Evaluation cases live in [ai-service/evals/cases.yaml](ai-service/evals/cases.yaml) (9 cases across `ordinary`, `missing-field`, `ambiguous`, and `injection` slices) and are scored by [ai-service/evals/run_evals.py](ai-service/evals/run_evals.py):

```bash
cd ai-service
uv run python -m evals.run_evals
```

| Date | `AI_MODEL` | Cases | Assertions Passed | `NotesPrecision` | Requests / Case | Notes |
|---|---|---|---|---|---|---|
| 2026-12-15 | unset (`regex-baseline`) | 9 | 42/45 (93.3%) | 0.667 | 1.00 | Offline deterministic regex baseline (`FunctionModel`, 94.3 est. tokens/case) |
