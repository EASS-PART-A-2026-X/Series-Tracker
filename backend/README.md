# Series Tracker — Backend Service

FastAPI + SQLModel REST API that owns the SQLite watchlist database, validates series records, calls `ai-service` for free-text extraction (`POST /series/from-text`), and optionally fetches show posters from TVMaze.

## Setup and Run

### Local Development

```bash
cd backend
uv sync --locked
uv run fastapi dev
```

The API runs on `http://localhost:8000` with interactive OpenAPI docs at `http://localhost:8000/docs`.

### Testing & Linting

```bash
cd backend
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

### Docker

```bash
cd backend
docker build -t series-tracker-backend .
docker run -d --name backend -p 127.0.0.1:8000:8000 -v backend-data:/app/data series-tracker-backend
```

## Configuration

- `DATABASE_URL`: SQLite connection string (defaults to `sqlite:///./data/app.db` locally; `sqlite:////app/data/app.db` in Compose).
- `AI_SERVICE_URL`: Base URL of `ai-service` (defaults to `http://localhost:8001` locally; `http://ai-service:8001` in Compose).
- `TVMAZE_LOOKUP`: Set to `0` / `false` to disable automatic TVMaze poster lookups on create (default: enabled).
