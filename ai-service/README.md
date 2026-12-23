# Series Tracker — AI Extraction Service

Independent FastAPI + Pydantic AI service exposing `GET /health` and `POST /extract` on internal port `8001` (not published to the host in `compose.yaml`).

## Setup and Run

```bash
cd ai-service
uv sync --locked
AI_MODEL=test uv run fastapi dev --port 8001
```

## Testing, Linting & Evals

```bash
cd ai-service
uv run ruff check .
uv run ruff format --check .
AI_MODEL=test uv run pytest
PYDANTIC_AI_NO_BANNER=1 uv run python -m evals.run_evals
```

## Regenerating the OpenAPI Contract Snapshot

If the `POST /extract` request or response schema changes, regenerate the snapshot consumed by `backend/tests/test_contract.py`:

```bash
cd ai-service
uv run python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=2))" > ../backend/tests/ai_openapi.json
```

## Configuration

- `AI_MODEL`: Model identifier (defaults to `test` — Pydantic AI's offline deterministic `TestModel`). For a real model set e.g. `openai:<model>`, `anthropic:<model>`, or `ollama:<model>`.
- `AI_COST_LIMIT_USD`: Optional per-request USD cap passed into Pydantic AI `UsageLimits`.
- `OLLAMA_BASE_URL`: Required when using a local Ollama model from Docker (e.g. `http://host.docker.internal:11434/v1`).
