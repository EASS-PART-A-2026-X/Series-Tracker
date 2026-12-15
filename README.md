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
