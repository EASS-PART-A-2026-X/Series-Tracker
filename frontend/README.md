# Series Tracker — Frontend Service

Streamlit web UI connected to the backend HTTP API (`BACKEND_URL`, default `http://localhost:8000`).

## Run the Frontend

Start the backend first (for example on `http://localhost:8000`), then run Streamlit:

```bash
cd frontend
uv sync --locked
uv run streamlit run streamlit_app.py
```

## Test the Frontend

Run linting and the unit/`AppTest` suite from `frontend/`:

```bash
cd frontend
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

### End-to-End Browser Test (Playwright)

Install Playwright's browser (if not already installed):

```bash
cd frontend
uv run playwright install --with-deps chromium
```

Start the stack (`docker compose up --build --wait` from the repo root, or backend on port `8000` and frontend on port `8501`), then run:

```bash
cd frontend
uv run pytest e2e --base-url http://localhost:8501 -W ignore::pytest.PytestRemovedIn10Warning
```
