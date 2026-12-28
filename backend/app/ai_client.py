"""Backend -> ai-service client: explicit timeouts and bounded retries at one layer."""

import os
from collections.abc import Iterator
from typing import Annotated

import httpx
from fastapi import Depends, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from app.models import SeriesCreate, WatchStatus

AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://localhost:8001")
TIMEOUT = httpx.Timeout(connect=2.0, read=30.0, write=5.0, pool=2.0)

# Retry at ONE layer: the agent already retries the model inside the ai-service.
# Only "busy" (503), "timed out" (504), timeouts, and connection errors are retried.
TRANSIENT_STATUS = {503, 504}


def _is_transient(exc: BaseException) -> bool:
    if isinstance(exc, (httpx.TimeoutException, httpx.ConnectError)):
        return True
    return (
        isinstance(exc, httpx.HTTPStatusError)
        and exc.response.status_code in TRANSIENT_STATUS
    )


class SeriesExtraction(BaseModel):
    """The ai-service contract: what POST /extract must return."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    genre: str = Field(min_length=1, max_length=100)
    season: int = Field(default=1, ge=0, le=500)
    episode: int = Field(default=0, ge=0, le=5000)
    status: WatchStatus = Field(default="Watching")
    notes: str | None = Field(default=None, max_length=2000)


class AIServiceUnavailable(Exception):
    """ai-service unreachable, timing out, or failing with a 5xx."""


class AIServiceBadOutput(Exception):
    """ai-service answered, but not with something we can use."""


class AIClient:
    def __init__(
        self,
        base_url: str = AI_SERVICE_URL,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url, timeout=TIMEOUT, transport=transport
        )

    def close(self) -> None:
        self._http.close()

    @retry(
        retry=retry_if_exception(_is_transient),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, max=4),
        reraise=True,
    )
    def _post_extract(self, text: str) -> httpx.Response:
        response = self._http.post("/extract", json={"text": text})
        response.raise_for_status()
        return response

    def extract_series(self, text: str) -> SeriesCreate:
        try:
            response = self._post_extract(text)
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            # 502: output still invalid after the agent's retries; 4xx (not 429): our bug.
            if code == 502 or (code < 500 and code != 429):
                raise AIServiceBadOutput(f"ai-service returned {code}") from exc
            # 429 (AI budget exceeded), 500, or 503/504 after bounded retries.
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


def get_ai_client(request: Request) -> Iterator[AIClient]:
    shared = getattr(request.app.state, "ai_client", None)
    if shared is not None:
        yield shared
        return
    client = AIClient()
    try:
        yield client
    finally:
        client.close()


AIClientDep = Annotated[AIClient, Depends(get_ai_client)]
