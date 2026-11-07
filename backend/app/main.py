from fastapi import FastAPI

app = FastAPI(title="Recipe Box API")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}