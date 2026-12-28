"""Optional TVMaze poster lookup with a short timeout and silent None fallback."""

import os
from collections.abc import Iterator
from typing import Annotated

import httpx
from fastapi import Depends, Request

from app.models import _validate_image_url

TVMAZE_BASE_URL = "https://api.tvmaze.com"
POSTER_TIMEOUT = httpx.Timeout(2.5, connect=1.5)
DISABLED_VALUES = frozenset({"0", "false", "no", "off"})


def _lookup_enabled() -> bool:
    return os.getenv("TVMAZE_LOOKUP", "1").strip().lower() not in DISABLED_VALUES


class PosterFetcher:
    def __init__(
        self,
        base_url: str = TVMAZE_BASE_URL,
        transport: httpx.BaseTransport | None = None,
        enabled: bool | None = None,
    ) -> None:
        self._enabled = _lookup_enabled() if enabled is None else enabled
        self._http = httpx.Client(
            base_url=base_url, timeout=POSTER_TIMEOUT, transport=transport
        )

    def close(self) -> None:
        self._http.close()

    def fetch_poster_url(self, title: str) -> str | None:
        query = title.strip()
        if not self._enabled or not query:
            return None
        try:
            response = self._http.get("/singlesearch/shows", params={"q": query})
            if response.status_code != 200:
                return None
            payload = response.json()
        except httpx.HTTPError, ValueError:
            return None

        if not isinstance(payload, dict):
            return None
        image = payload.get("image")
        if not isinstance(image, dict):
            return None
        candidate = image.get("original") or image.get("medium")
        if not isinstance(candidate, str):
            return None
        try:
            return _validate_image_url(candidate)
        except ValueError:
            return None


def get_poster_fetcher(request: Request) -> Iterator[PosterFetcher]:
    shared = getattr(request.app.state, "poster_fetcher", None)
    if shared is not None:
        yield shared
        return
    fetcher = PosterFetcher()
    try:
        yield fetcher
    finally:
        fetcher.close()


PosterFetcherDep = Annotated[PosterFetcher, Depends(get_poster_fetcher)]
