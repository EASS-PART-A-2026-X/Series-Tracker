## AI Documentation
I used Gemini as a development assistant during this assignment to streamline the WSL environment setup, generate boilerplate configuration for FastAPI, and troubleshoot specific browser-redirection issues during the GitHub CLI authentication process.


## API Predictions and Testing (Lecture 2 Lab)

**1. Create a benefit (Happy path)**
* Request: `POST /benefits` with `{"title": "הנחה בארנונה לסטודנטים", "category": "דיור", "min_age": 18}`
* Predicted: 201
* Actual: 201 Created (Stage 5)

**2. Read the benefit (Happy path)**
* Request: `GET /benefits/1`
* Predicted: 200
* Actual: 200 OK (Stage 5)

**3. Missing benefit (Broken)**
* Request: `GET /benefits/999`
* Predicted: 404
* Actual: 404 Not Found (Stage 4 - handler). Detail: "Benefit not found".

**4. Negative age (Broken)**
* Request: `POST /benefits` with `{"title": "קצבה", "min_age": -5}`
* Predicted: 422
* Actual: 422 Unprocessable Content (Stage 3). Failed validation: `greater_than_equal` at `loc: ["body", "min_age"]`.

**5. Unknown field (Broken)**
* Request: `POST /benefits` with `{"title": "בדיקה", "fake_field": "oops"}`
* Predicted: 422
* Actual: 422 Unprocessable Content (Stage 3). Failed validation: `extra_forbidden` at `loc: ["body", "fake_field"]`.

**6. Empty category string (Broken)**
* Request: `PATCH /benefits/1` with `{"category": ""}`
* Predicted: 422
* Actual: 422 Unprocessable Content (Stage 3). Failed validation: `string_too_short` at `loc: ["body", "category"]`.

## Setup and Run

### Local Development
To run the server locally for development:
```bash
cd backend
uv run fastapi dev

### Testing
cd backend
uv run pytest
uv run ruff check .
uv run ruff format .

### Docker
cd backend
docker build -t benefits-backend .
docker run -d --name backend -p 127.0.0.1:8000:8000 -v backend-data:/app/data benefits-backend

### Configuration
* DATABASE_URL: The SQLite database connection string.
