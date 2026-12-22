# Series Tracker — TV Series Watch Tracker

**Series Tracker** is a full-stack web application for tracking TV series and anime watch progress. Instead of keeping scattered notes about which season or episode you stopped on, the system centralizes your watchlist with structured metadata—title, genre, season, episode, watch status (`Plan to Watch`, `Watching`, or `Completed`), personal notes, and official poster art—and supports AI-assisted entry extraction from free text.

## Vision & Domain Model

1. **Structured Series Repository:** Stores and manages your TV series watchlist (`GET /series`, `POST /series`, `PATCH /series/{id}`, `DELETE /series/{id}`), tracking `title`, `genre`, `season`, `episode`, `status` (strictly `"Plan to Watch"`, `"Watching"`, or `"Completed"`), `notes`, and optional `image_url` (`http://` or `https://` validated). When a series is created without an `image_url`, the backend attempts a short-timeout TVMaze lookup (`https://api.tvmaze.com/singlesearch/shows`) and falls back silently to `None`.
2. **Polished Light-Mode Watchlist UI:** An airy Airbnb-inspired light-mode Streamlit interface (`#F7F7F7` canvas, crisp `#FFFFFF` poster cards, `#FF385C` coral-rose accents) featuring a header with inline stats (`Total · Watching · Completed`), status filter pills (`All`, `Watching`, `Completed`, `Plan to Watch`), live title/notes search, Netflix-style 3-column genre rows with official TVMaze poster cards (and automatic gradient fallback), high-contrast status badges, one-click `+1` episode tracking, and modal dialogs for **Add Series**, **Quick Add with AI**, and **Edit Series**.
3. **Curated Starter Catalog:** First startup automatically seeds 9 popular starter series across 3 genres (3 per genre) with verified `https://static.tvmaze.com/...` posters:
   - **Comedy:** *Brooklyn Nine-Nine*, *Modern Family*, *Emily in Paris*
   - **Fantasy & Teen:** *Wednesday*, *Stranger Things*, *Bridgerton*
   - **Anime:** *Spy x Family*, *Dandadan*, *Demon Slayer*
4. **AI-Assisted Entry Extraction:** Converts unstructured text (such as personal reminders, messages, or watchlist notes) via `POST /series/from-text` and the AI service's `POST /extract` endpoint into validated, structured series records ready to be stored and queried.

## System Architecture

The application is built with strict service boundaries separating presentation, business logic/persistence, and AI extraction:

```text
Browser ──► Frontend (Streamlit :8501) ──HTTP──► Backend (FastAPI :8000) ──HTTP──► AI Service (FastAPI :8001)
                                                        │
                                                        ▼
                                                 SQLite Database
```

## Setup

- **Prerequisites:** Docker Engine + Docker Compose v2 (`docker compose version`), and optionally [`uv`](https://docs.astral.sh/uv/) (`0.13.1`+) + Python `3.14` for running local unit tests outside containers.
- **Zero-key offline default:** A clean clone requires **no `.env` file and no API keys**. `compose.yaml` mounts `.env` with `required: false` and defaults `AI_MODEL=${AI_MODEL:-test}`, which runs Pydantic AI's deterministic `TestModel` inside `ai-service`.
- **Optional environment file:** Copy [.env.example](.env.example) to `.env` (git-ignored; never commit `.env`) when customizing host ports (`BACKEND_PORT`, `FRONTEND_PORT`) or configuring a real AI provider.

## Run

Start all three services from the repository root:

```bash
docker compose up --build
```

Or start in the background and wait until every service passes its healthcheck:

```bash
docker compose up --build --wait --wait-timeout 180
```

Then open [http://localhost:8501](http://localhost:8501) in your browser.

### Service Ports & Network Isolation

| Service | Host Port | Container Port | Notes |
|---|---|---|---|
| `frontend` | `127.0.0.1:8501` | `8501` | Streamlit web UI (override host port via `FRONTEND_PORT`) |
| `backend` | `127.0.0.1:8000` | `8000` | FastAPI REST API and `/docs` (override host port via `BACKEND_PORT`) |
| `ai-service` | *Not published* | `8001` | Internal-only on the Compose network (`http://ai-service:8001`); unreachable from `localhost:8001` |

### Stopping, Persistence & Backup

Persistent SQLite data is stored in the `backend-data` named volume mounted at `/app/data` (`/app/data/app.db`).

- **Stop while preserving data:**

  ```bash
  docker compose down
  ```

- **Optional database backup** (while `backend` is running or stopped):

  ```bash
  docker compose cp backend:/app/data/app.db backup.db
  ```

> **Warning:** Running `docker compose down -v` deletes named volumes (`backend-data`), wiping the SQLite database. On the next `docker compose up`, the database will be recreated and re-seeded with the 9 starter series.

## Test

Run linting, formatting, and unit tests per service:

```bash
cd backend && uv sync --locked && uv run ruff check . && uv run ruff format --check . && uv run pytest
cd ai-service && uv sync --locked && uv run ruff check . && uv run ruff format --check . && uv run pytest
cd frontend && uv sync --locked && uv run ruff check . && uv run ruff format --check . && uv run pytest
```

Rehearse a full clean-clone build, smoke check (`GET /health`, `GET /_stcore/health`, `POST /series/from-text`), and test suite from the repository root (requires a clean working tree):

```bash
chmod +x scripts/clean-checkout.sh
scripts/clean-checkout.sh
```

## Failure Drills

Each failure class on `POST /series/from-text` → `POST /extract` is retried by **at most one layer**. `frontend/` never retries `POST /series/from-text` automatically so a lost reply after a commit cannot store a duplicate series.

| Failure / Drill | How to Trigger | `ai-service` / Transport | `backend` Status | User-Facing UI Message | One Layer That Retries |
|---|---|---|---|---|---|
| Connection refused / DNS failure | `docker compose stop ai-service` | `httpx.ConnectError` / `ConnectTimeout` | `503` | `AI service is unavailable, try again in a minute.` | `backend` (up to 3 attempts, 0.5 s / 1 s backoff; free) |
| Read timeout on `/extract` | Slow/stalled `ai-service` (> 30 s) | `httpx.ReadTimeout` (30 s per attempt) | `503` | `AI service is unavailable, try again in a minute.` | `backend` (up to 3 attempts, 0.5 s / 1 s backoff; paid) |
| Busy or timed-out AI service | Model exceeds 25 s cap | HTTP `503` or `504` (`asyncio.timeout(25.0)`) | `503` | `AI service is unavailable, try again in a minute.` | `backend` (up to 3 attempts, 0.5 s / 1 s backoff; paid) |
| Budget / usage limit exceeded | Agent exceeds `request_limit=5` / token limit | HTTP `429` (`UsageLimitExceeded`) | `503` | `AI service is unavailable, try again in a minute.` | None (fail fast after 1 attempt) |
| Invalid / malformed model output | Model fails schema/validator after retries | HTTP `502` (`UnexpectedModelBehavior`) | `502` | `AI returned something unusable. Try rewording the series text.` | `ai-service` agent (`retries=2`), never `backend` |
| Provider error or unreachable | Invalid key or provider down | HTTP `500` (`ModelHTTPError` / `ModelAPIError`) | `503` | `AI service is unavailable, try again in a minute.` | Provider SDK only, never `backend` |
| Broken contract / unexpected `4xx` | Schema mismatch or `422` | Other `4xx` or invalid JSON shape on `200` | `502` | `AI returned something unusable. Try rewording the series text.` | None (fail fast after 1 attempt) |
| Backend unreachable | `docker compose stop backend` | — | — | `Cannot reach the backend at http://backend:8000. Start it (docker compose up) and reload the page.` | None (`frontend` stops cleanly) |

## Real-Model Run & AI Evaluations

By default, `ai-service` runs with `AI_MODEL=test` (zero cost, offline). To switch to a real model:

1. Copy `.env.example` to `.env`:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` to set:
   - **Hosted model:** `AI_MODEL=openai:<model-id>` (or `anthropic:<model-id>`) plus the provider API key (`OPENAI_API_KEY=...` / `ANTHROPIC_API_KEY=...`).
   - **Local Ollama model:** `AI_MODEL=ollama:<model>` and `OLLAMA_BASE_URL=http://host.docker.internal:11434/v1`.
   - **Optional per-run cost cap:** `AI_COST_LIMIT_USD=0.05` (passed into `UsageLimits.cost_limit` when set).

3. Restart the stack: `docker compose up --build`.

### Evaluation Dataset & Baseline Results

Evaluation cases live in [ai-service/evals/cases.yaml](ai-service/evals/cases.yaml) (9 cases across `ordinary`, `missing-field`, `ambiguous`, and `injection` slices) and are scored by [ai-service/evals/run_evals.py](ai-service/evals/run_evals.py):

```bash
cd ai-service
uv run python -m evals.run_evals
```

| Date | `AI_MODEL` | Cases | Assertions Passed | `NotesPrecision` | Requests / Case | Notes |
|---|---|---|---|---|---|---|
| 2026-12-15 | unset (`regex-baseline`) | 9 | 42/45 (93.3%) | 0.667 | 1.00 | Offline deterministic regex baseline (`FunctionModel`, 94.3 est. tokens/case) |

## Security Review

| Asset | Entry Point | Control & Evidence (`file:line`) |
|---|---|---|
| API keys & secrets | Git commits, Docker build contexts, CI logs | `.env` is git-ignored (`.gitignore:1`) and excluded from every image (`backend/.dockerignore:5`, `ai-service/.dockerignore:5`, `frontend/.dockerignore:5`). CI enforces `permissions: contents: read` (`.github/workflows/ci.yml:9-10`), `persist-credentials: false` (`.github/workflows/ci.yml:27`), and `AI_MODEL: test` (`.github/workflows/ci.yml:38`) with no secrets. `ai-service` logs only status codes, model names, or usage counters—never user text (`ai-service/app/main.py:51,60,70-75`). |
| Model spend & latency | `POST /series/from-text` / Paste UI | `UsageLimits(request_limit=5, tool_calls_limit=5, total_tokens_limit=20_000, cost_limit=...)` (`ai-service/app/agent.py:47-52`) and `asyncio.timeout(25.0)` (`ai-service/app/main.py:20,40`) cap each extraction. `ai-service` exposes only read-only tools (`ai-service/app/agent.py:92-100`). `backend` never retries HTTP `429` or `502` (`backend/app/ai_client.py:24-33,73-86`). |
| Container & host privilege | Compromised container or host port | All images run as non-root `appuser` uid `10001` (`backend/Dockerfile:23-25`, `ai-service/Dockerfile:23-25`, `frontend/Dockerfile:23-25`). `compose.yaml` drops all Linux capabilities (`cap_drop: [ALL]`) and sets `no-new-privileges:true` on all 3 services (`compose.yaml:7-8,32-33,59-60`), binds `backend` and `frontend` only to `127.0.0.1` (`compose.yaml:31,58`), and publishes no host port for `ai-service` (`compose.yaml:4-6`). |
| Database & UI rendering | Crafted HTTP bodies, SQL, or prompt-injected model output | `SeriesCreate`, `SeriesUpdate`, and `FromTextRequest` reject unknown fields (`extra="forbid"`), restrict `status` to `Plan to Watch` / `Watching` / `Completed`, validate `image_url` to `http://` or `https://` only, and enforce string lengths/numeric bounds (`backend/app/models.py:7-81`); `list_series` caps `limit <= 100` (`backend/app/main.py:55`). Queries use SQLModel bound parameters (`backend/app/main.py:57`). Frontend escapes model/user text with `plain()` and `html.escape()` (`frontend/streamlit_app.py:555-564`) and validates cover URLs with `safe_image_url()` (`frontend/streamlit_app.py:566-576`). |

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| `uv sync --locked` fails in CI or Docker build | `pyproject.toml` was edited without updating `uv.lock` | Run `uv lock` inside that service directory and commit `uv.lock`. |
| `port is already allocated` on `8000` or `8501` | Local dev server is still running or another app owns the port | Stop the local server, or set `BACKEND_PORT` / `FRONTEND_PORT` in `.env`. |
| Paste returns `503` while all containers show `(healthy)` | `AI_SERVICE_URL` points to `localhost` instead of `ai-service`, or `ai-service` stopped after startup | Verify `AI_SERVICE_URL=http://ai-service:8001` in `compose.yaml` and inspect `docker compose logs ai-service`. |
| Watchlist resets to the 9 starter series | `docker compose down -v` removed the `backend-data` volume | Use `docker compose down` (without `-v`) to preserve `/app/data/app.db`. |
| `scripts/clean-checkout.sh` exits with `uncommitted changes` | Modified or untracked files exist in the working tree | Commit changes first so the clean clone includes them, then rerun the script. |

## AI-Use Note

* **Tools & Assistants Used:** Google Antigravity (IDE agent) and Gemini (for architectural planning, troubleshooting, and documentation review).
* **How AI Was Used:** Assisted with refactoring the codebase structure from the initial template to the Series Tracker domain, drafting Pydantic schemas, retries, and usage-limit logic, and structuring the GitHub Actions CI workflow, container hardening rules, and runbook sections.
* **Human Review & Verification:** Every generated diff was reviewed manually prior to committing. All functionality and security boundaries were verified locally and in CI using `pytest`, `ruff check` / `ruff format`, `python -m evals.run_evals`, `docker compose up --build --wait`, `scripts/clean-checkout.sh`, `zizmor`, and `uv audit`.

## Open-Source Evidence

| PR | Repository | Stars (dated) | License | Opened | Status / Merged | Verification / Notes |
|---|---|---|---|---|---|---|
| [#32050](https://github.com/astral-sh/ruff/pull/32050) — Improve `PLW1508` rule example | [astral-sh/ruff](https://github.com/astral-sh/ruff) | 52,129 (2026-12-22) | MIT | 2026-12-18 | Merged (2026-12-21) | Updated `invalid_envvar_default.rs` doc example (fixes #27039) so `os.getenv` default and comparison both use strings (`"8080"`); 27 CI checks passed; approved and merged by maintainer `ntBre`. |
| [#32811](https://github.com/matplotlib/matplotlib/pull/32811) — Fix broken gallery link in `double_pendulum.py` | [matplotlib/matplotlib](https://github.com/matplotlib/matplotlib) | 23,613 (2026-12-22) | PSF-2.0 (Matplotlib License) | 2026-12-18 | Merged (2026-12-21) | Replaced timed-out `solve_dpend.c` URL in `galleries/examples/animation/double_pendulum.py` (addresses #30306) with verified HTTP 200 GitHub URL and added `dpend` to `ci/codespell-ignore-words.txt`; 34 CI checks passed; reviewed by `tacaswell`, approved and merged by maintainer `QuLogic`. |
| [#73167](https://github.com/pandas-dev/pandas/pull/73167) — Fix broken links in blog posts | [pandas-dev/pandas](https://github.com/pandas-dev/pandas) | 50,933 (2026-12-22) | BSD-3-Clause | 2026-12-21 | Merged (2026-12-21) | Updated 7 broken external links in `doc/source/community/blog/extension-arrays.md` and `pandas-1.0.md` (addresses #70086) after verifying live replacement URLs and Wayback Machine snapshots; 6 CI checks passed; approved and merged by maintainer `jbrockmendel`. |
