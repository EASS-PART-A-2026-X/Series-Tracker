"""Backend -> ai-service client: explicit timeouts and typed errors."""
import os
from collections.abc import Iterator
from typing import Annotated
import httpx
from fastapi import Depends
from pydantic import BaseModel, Field, ValidationError
from app.models import SeriesCreate

AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://localhost:8001")
TIMEOUT = httpx.Timeout(connect=2.0, read=30.0, write=5.0, pool=2.0)


class SeriesExtraction(BaseModel):
    """The ai-service contract: what POST /extract must return."""
    title: str = Field(min_length=1, max_length=200)
    genre: str = Field(min_length=1, max_length=100)
    season: int = Field(default=1, ge=0, le=500)
    episode: int = Field(default=0, ge=0, le=5000)
    status: str = Field(default="Watching", min_length=1, max_length=50)
    notes: str | None = Field(default=None, max_length=2000)


class AIServiceUnavailable(Exception):
    """ai-service unreachable, timing out, or failing with a 5xx."""


class AIServiceBadOutput(Exception):
    """ai-service answered, but not with something we can use."""


class AIClient:
    def __init__(self, base_url: str = AI_SERVICE_URL, transport: httpx.BaseTransport | None = None) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=TIMEOUT, transport=transport)

    def close(self) -> None:
        self._http.close()

    def extract_series(self, text: str) -> SeriesCreate:
        try:
            response = self._http.post("/extract", json={"text": text})
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            if code < 500:
                raise AIServiceBadOutput(f"ai-service returned {code}") from exc
            raise AIServiceUnavailable(f"ai-service returned {code}") from exc
        except httpx.HTTPError as exc:
            raise AIServiceUnavailable(f"ai-service unreachable: {exc!r}") from exc

        try:
            extraction = SeriesExtraction.model_validate_json(response.content)
            return SeriesCreate(
                title=extraction.title,
                genre=extraction.genre,
                season=extraction.season,
                episode=extraction.episode,
                status=extraction.status,
                notes=extraction.notes,
            )
        except ValidationError as exc:
            raise AIServiceBadOutput("ai-service response broke the contract") from exc


def get_ai_client() -> Iterator[AIClient]:
    client = AIClient()
    try:
        yield client
    finally:
        client.close()


AIClientDep = Annotated[AIClient, Depends(get_ai_client)]
