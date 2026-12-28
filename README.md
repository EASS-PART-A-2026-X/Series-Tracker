# Series Tracker — TV Series Watch Tracker

**Series Tracker** is a full-stack web application for tracking TV series and anime watch progress. Instead of keeping scattered notes about which season or episode you stopped on, the system centralizes your watchlist with structured metadata—title, genre, season, episode, watch status (`Plan to Watch`, `Watching`, `Waiting`, or `Completed`), personal notes, and official poster art—and supports AI-assisted entry extraction from free text.

## Vision & Domain Model

**Purpose:** Replace scattered notes about which TV season or episode you stopped on with a single persistent watchlist that supports both quick manual tracking and AI-assisted entry extraction from free text.

**Operational Principle:** The browser UI (`frontend`) never touches SQLite or the LLM directly; it sends HTTP requests to `backend`, which validates every write with Pydantic, owns SQLite persistence, and calls the internal `ai-service` only to propose structured series drafts.

**User Stories:**

- As a viewer, I can register a private account, sign in/out, or explore immediately with the built-in demo account (`demo` / `demo1234`), with each user's watchlist strictly isolated.
- As a viewer, I can create, browse, filter by watch status, search by title/notes, edit, increment episodes (`+1`), and delete series with data persisting across restarts.
- As a viewer, I can paste free-form text (messages, reminders, or airing notes) to add a validated structured series record via AI extraction.
- As a viewer, if `ai-service` is down, slow, or returns unusable output, ordinary watchlist CRUD keeps working and the UI explains the error clearly.

**Core Capabilities & Field Limits:**

1. **Multi-User Authentication & Isolated Watchlists:** Supports `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, and `GET /auth/me` using salted stdlib `scrypt` password hashing (minimum 6-character passwords) and revocable SHA-256-hashed Bearer session tokens stored in SQLite (no external auth server or `.env` secret required). Every `/series` route is scoped to `current_user.id` (`401` when unauthenticated; `404` when requesting another user's series ID). New **Sign up** accounts start with an empty watchlist; first startup runs `backend/app/seed.py` automatically to seed the built-in `demo` account with 9 curated starter series.
2. **Structured Series Repository:** Stores and manages your TV series watchlist (`GET /series`, `POST /series`, `PATCH /series/{id}`, `DELETE /series/{id}`), enforcing strict validation (`extra="forbid"`): `title` (1–200 chars), `genre` (1–100 chars), `season` (0–500), `episode` (0–5000), `status` (`"Plan to Watch"`, `"Watching"`, `"Waiting"`, or `"Completed"`), optional `notes` (≤ 2000 chars), optional `image_url` (`http://` or `https://`, ≤ 2048 chars), and pagination `limit` (1–100, `offset` ≥ 0). When a series is created without an `image_url`, the backend attempts a short-timeout TVMaze lookup (`https://api.tvmaze.com/singlesearch/shows`, disable via `TVMAZE_LOOKUP=0`) and falls back silently to `None`.
3. **Blush-Pink Frosted-Glass Watchlist UI:** A split-screen **Login** / **Sign up** view (minimum 6-character password with native show/hide toggle) leading into a blush-pink frosted-glass Streamlit dashboard featuring a top navigation bar with live **`Search title`**, **`Quick Add with AI`**, and an account avatar popover (`@username`, stats, `Sign out`), status filter pills (`All`, `Watching`, `Waiting`, `Completed`, `Plan to Watch`), genre and sort controls, a unified responsive poster card grid with official TVMaze artwork (and automatic gradient fallback), hover/touch quick-actions (`Move to Waiting`, `Edit`, `Delete`), status-aware action controls (`Start`, `+1`, `New Season`, `Done`), and modal dialogs for **Add Series**, **Quick Add with AI**, and **Edit Series**.
4. **Curated Starter Catalog (`demo` / `demo1234`):** First startup automatically seeds 9 popular starter series for the `demo` account across 3 genres (3 per genre) with verified `https://static.tvmaze.com/...` posters:
   - **Comedy:** *Brooklyn Nine-Nine*, *Modern Family*, *Emily in Paris*
   - **Fantasy & Teen:** *Wednesday*, *Stranger Things*, *Bridgerton*
   - **Anime:** *Spy x Family*, *Dandadan*, *Demon Slayer*
5. **AI-Assisted Entry Extraction:** Converts unstructured text (`1–5000` chars) via `POST /series/from-text` and the AI service's `POST /extract` endpoint into validated, structured series records ready to be stored and queried.

## System Architecture

The application is built with strict service boundaries separating presentation, business logic/persistence, and AI extraction:

```text
Browser ──► Frontend (Streamlit :8501) ──HTTP──► Backend (FastAPI :8000) ──HTTP──► AI Service (FastAPI :8001)
                                                        │
                                                        ▼
                                                 SQLite Database
```

### AI Service HTTP Contract (`POST /extract`)

`backend` talks to `ai-service` over the internal Compose network (`http://ai-service:8001/extract`) and verifies compatibility against the checked-in OpenAPI snapshot [backend/tests/ai_openapi.json](backend/tests/ai_openapi.json) in `backend/tests/test_contract.py`.

| Endpoint / Outcome | Payload / Status | Meaning |
|---|---|---|
| Request (`POST /extract`) | `{"text": "<1..5000 non-blank chars>"}` (`extra="forbid"`) | Free-form watchlist text to extract |
| `200 OK` | `{"title", "genre", "season", "episode", "status", "notes"}` | Validated `SeriesExtraction` JSON matching `backend/app/ai_client.py` |
| `422 Unprocessable Content` | FastAPI validation error | Empty, whitespace-only, > 5000-char, or unknown request fields |
| `429 Too Many Requests` | `{"detail": "AI budget exceeded"}` | Pydantic AI `UsageLimits` exceeded (never retried by `backend`) |
| `502 Bad Gateway` | `{"detail": "AI returned invalid output"}` | Model failed schema/output validation after agent retries |
| `504 Gateway Timeout` | `{"detail": "AI model timed out"}` | Extraction exceeded the 25 s server wall-clock cap |
| `500 Internal Server Error` | `{"detail": "AI provider failed" \| "AI model misconfigured"}` | Upstream model provider/auth failure |

Regenerate the contract snapshot whenever `ai-service` schemas change:

```bash
cd ai-service
uv run python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=2))" > ../backend/tests/ai_openapi.json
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

Then open [http://localhost:8501](http://localhost:8501) in your browser and either **Login** with the seeded demo account (`demo` / `demo1234`, automatically created on first startup by `backend/app/seed.py` with 9 starter series) or click **Sign up** (minimum 6-character password) to register a new private watchlist starting from an empty list.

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

Run the real-browser Playwright end-to-end test (`frontend/e2e/test_e2e.py`) while the Compose stack is running on `http://localhost:8501`:

```bash
cd frontend
uv run playwright install --with-deps chromium
uv run pytest e2e --base-url http://localhost:8501 -W ignore::pytest.PytestRemovedIn10Warning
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
| 2026-12-23 | unset (`regex-baseline`) | 9 | 42/45 (93.3%) | 0.667 | 1.00 | Offline deterministic regex baseline (`FunctionModel`, 92.1 est. tokens/case) |
| 2026-12-28 | `ollama:qwen2.5:1.5b` | 9 (5 completed, 4 failed schema retries) | 21/25 on completed (84.0%) | 0.667 | 1.20 | Free local CPU run via Ollama (`884.6` avg tokens/case, `11.3s` avg). 4 cases (`prompt_injection_dark`, `prose_the_bear`, `no_season_episode_frieren`, `ambiguous_range_andor`) hit `UnexpectedModelBehavior` after `retries=2` (mapped to HTTP `502` rather than saving corrupt rows). |

## Security Review

| Asset | Entry Point | Control & Evidence (`file:line`) |
|---|---|---|
| API keys & secrets | Git commits, Docker build contexts, CI logs | `.env` is git-ignored (`.gitignore:1`) and excluded from every image (`backend/.dockerignore:5`, `ai-service/.dockerignore:5`, `frontend/.dockerignore:5`). CI enforces `permissions: contents: read` (`.github/workflows/ci.yml:9-10`), `persist-credentials: false` (`.github/workflows/ci.yml:27`), and `AI_MODEL: test` (`.github/workflows/ci.yml:38`) with no secrets. `ai-service` logs only status codes, model names, or usage counters—never user text (`ai-service/app/main.py:51,60,70-75`). |
| Model spend & latency | `POST /series/from-text` / Paste UI | `UsageLimits(request_limit=5, tool_calls_limit=5, total_tokens_limit=20_000, cost_limit=...)` (`ai-service/app/agent.py:63-68`) and `asyncio.timeout(25.0)` (`ai-service/app/main.py:20,40`) cap each extraction. `ai-service` exposes only read-only tools (`ai-service/app/agent.py:108-137`). `backend` never retries HTTP `429` or `502` (`backend/app/ai_client.py:24-33,70-92`). |
| Container & host privilege | Compromised container or host port | All images run as non-root `appuser` uid `10001` (`backend/Dockerfile:23-25`, `ai-service/Dockerfile:23-25`, `frontend/Dockerfile:23-25`). `compose.yaml` drops all Linux capabilities (`cap_drop: [ALL]`) and sets `no-new-privileges:true` on all 3 services (`compose.yaml:7-8,32-33,60-61`), binds `backend` and `frontend` only to `127.0.0.1` (`compose.yaml:31,59`), and publishes no host port for `ai-service` (`compose.yaml:4-6`). |
| User accounts & sessions | `/auth/*`, `/series/*`, concurrent browser tabs | Passwords are hashed with salted memory-hard stdlib `scrypt` (`backend/app/auth.py:29-61`, constant-time `hmac.compare_digest` + dummy-hash timing guard). Bearer session tokens are opaque `secrets.token_urlsafe(32)` values stored only as `SHA-256` hashes in SQLite with 7-day expiry and immediate revocation on `POST /auth/logout` (`backend/app/auth.py:67-129`). Every `/series` query filters by `current_user.id` and returns `404` on cross-user IDs (`backend/app/main.py:62-66,146-152`). Streamlit stores the token strictly in per-tab `st.session_state`, never in shared module globals (`frontend/streamlit_app.py:45-64`). |
| Database & UI rendering | Crafted HTTP bodies, SQL, or prompt-injected model output | `RegisterRequest`, `LoginRequest`, `SeriesCreate`, `SeriesUpdate`, and `FromTextRequest` reject unknown fields (`extra="forbid"`), restrict `status` to `Plan to Watch` / `Watching` / `Waiting` / `Completed`, validate `image_url` to `http://` or `https://` only, and enforce string lengths/numeric bounds (`backend/app/models.py:51-151`); `list_series` caps `limit <= 100` (`backend/app/main.py:144`). Queries use SQLModel bound parameters (`backend/app/main.py:146-153`). Frontend escapes model/user text with `plain()` and `safe_html()` (`frontend/helpers.py:87-95`) and validates cover URLs with `safe_image_url()` (`frontend/helpers.py:98-108`). |

### Dependency Audit Decision (`uv audit`)

The CI `audit` job (`uv audit --locked --preview-features audit-command`) reports **0 vulnerabilities** in `backend` and `ai-service`, and **1 open advisory** in `frontend`:

| Package | Advisory | Service | Decision & Rationale |
|---|---|---|---|
| `pillow 13.0.0` | `GHSA-rr9w-vmjp-9cg9` (`CVE-2026-137940`, `ImageMath` integer division/modulo exception) | `frontend` (transitive dependency of `streamlit`) | **Accepted temporarily (`--ignore-until-fixed`):** No fixed `pillow` version is published yet, and Series Tracker never invokes `PIL.ImageMath` or processes user-uploaded image binaries (posters are rendered client-side via validated `http(s)` URLs). CI runs `uv audit --ignore-until-fixed GHSA-rr9w-vmjp-9cg9`, which automatically re-alerts as soon as a fixed version is released. |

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

| Student & GitHub Handle | Official Repository | License URL | Star Count & Check Date | PR URL | Contribution Summary | Merge Evidence (Main Branch) |
|---|---|---|---|---|---|---|
| Paula Krasikov (`@paulakrasik`) | [astral-sh/ruff](https://github.com/astral-sh/ruff) | [MIT](https://github.com/astral-sh/ruff/blob/main/LICENSE) | 52,132 (checked 2026-12-22, taken later; PR opened 2026-12-18) | [astral-sh/ruff#32050](https://github.com/astral-sh/ruff/pull/32050) | Updated `PLW1508` (`invalid_envvar_default.rs`) doc example (fixes #27039) so `os.getenv` default and comparison both use strings (`"8080"`); 27 CI checks passed. | Merged into `main` on 2026-12-21 by maintainer `ntBre` — commit [`2b708b3`](https://github.com/astral-sh/ruff/commit/2b708b3cec0e05957628a17c8fbfbd6526355a31) |
| Paula Krasikov (`@paulakrasik`) | [matplotlib/matplotlib](https://github.com/matplotlib/matplotlib) | [PSF-2.0 / Matplotlib License](https://github.com/matplotlib/matplotlib/blob/main/LICENSE/LICENSE) | 23,613 (checked 2026-12-22, taken later; PR opened 2026-12-18) | [matplotlib/matplotlib#32811](https://github.com/matplotlib/matplotlib/pull/32811) | Replaced timed-out `solve_dpend.c` link in `galleries/examples/animation/double_pendulum.py` (addresses #30306) with verified HTTP 200 GitHub URL and added `dpend` to `ci/codespell-ignore-words.txt`; 34 CI checks passed. | Merged into `main` on 2026-12-21 by maintainer `QuLogic` (reviewed by `tacaswell`) — commit [`d0edd6f`](https://github.com/matplotlib/matplotlib/commit/d0edd6fd859e1bba2815a53180ae7a894cfc3171) |
| Paula Krasikov (`@paulakrasik`) | [pandas-dev/pandas](https://github.com/pandas-dev/pandas) | [BSD-3-Clause](https://github.com/pandas-dev/pandas/blob/main/LICENSE) | 50,936 (checked 2026-12-22, taken later; PR opened 2026-12-21) | [pandas-dev/pandas#73167](https://github.com/pandas-dev/pandas/pull/73167) | Fixed 7 broken external links in `doc/source/community/blog/extension-arrays.md` and `pandas-1.0.md` (addresses #70086) using verified live URLs and Wayback Machine snapshots; 6 CI checks passed. | Merged into `main` on 2026-12-21 by maintainer `jbrockmendel` — commit [`d52ffb7`](https://github.com/pandas-dev/pandas/commit/d52ffb7acacde65204643e55e7c4f04ad5750dee) |
