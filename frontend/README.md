## Run the frontend

Start the backend first (for example on `http://localhost:8000`), then run Streamlit:

```bash
cd frontend
uv run streamlit run streamlit_app.py
```
## Test the frontend

Run the unit/AppTest suite from `frontend/`:

```bash
uv run pytest

Install Playwright's browser (if not already installed):
```bash
uv run playwright install --with-deps chromium
```

To run the end-to-end browser test, start the backend (port 8000) and the frontend (port 8501) first, then run from frontend/:
```bash
uv run pytest e2e --base-url http://localhost:8501 -W ignore::pytest.PytestRemovedIn10Warning
```