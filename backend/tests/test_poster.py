"""Offline tests for TVMaze poster auto-fetch (httpx.MockTransport only)."""

import httpx
import pytest

from app.ai_client import AIClient, get_ai_client
from app.main import app
from app.poster import POSTER_TIMEOUT, PosterFetcher, get_poster_fetcher
from app.seed import SEED

ORIGINAL_URL = (
    "https://static.tvmaze.com/uploads/images/original_untouched/599/1499142.jpg"
)
MEDIUM_URL = "https://static.tvmaze.com/uploads/images/medium_portrait/599/1499142.jpg"


@pytest.fixture
def fake_tvmaze(client):
    """Route backend PosterFetcher calls to an in-memory MockTransport handler."""
    calls: list[httpx.Request] = []

    def install(handler):
        def recording(request: httpx.Request) -> httpx.Response:
            calls.append(request)
            return handler(request)

        fetcher = PosterFetcher(transport=httpx.MockTransport(recording), enabled=True)
        app.dependency_overrides[get_poster_fetcher] = lambda: fetcher
        return calls

    return install


def test_seed_uses_verified_tvmaze_poster_urls():
    assert len(SEED) == 9
    for row in SEED:
        assert row["image_url"].startswith("https://static.tvmaze.com/")


def test_poster_timeout_is_short():
    assert POSTER_TIMEOUT.connect <= 2.0
    assert POSTER_TIMEOUT.read <= 3.0


def test_post_series_autofetches_tvmaze_original_when_image_url_missing(
    client, fake_tvmaze
):
    calls = fake_tvmaze(
        lambda req: httpx.Response(
            200,
            json={
                "name": "Fallout",
                "image": {"original": ORIGINAL_URL, "medium": MEDIUM_URL},
            },
        )
    )
    r = client.post(
        "/series",
        json={"title": "Fallout", "genre": "Sci-Fi", "season": 2, "episode": 5},
    )
    assert r.status_code == 201
    assert r.json()["image_url"] == ORIGINAL_URL
    assert len(calls) == 1
    assert calls[0].url.path == "/singlesearch/shows"
    assert calls[0].url.params["q"] == "Fallout"


def test_post_series_falls_back_to_medium_poster(client, fake_tvmaze):
    fake_tvmaze(
        lambda req: httpx.Response(
            200, json={"name": "Fallout", "image": {"medium": MEDIUM_URL}}
        )
    )
    r = client.post("/series", json={"title": "Fallout", "genre": "Sci-Fi"})
    assert r.status_code == 201
    assert r.json()["image_url"] == MEDIUM_URL


def test_post_series_with_explicit_image_url_skips_tvmaze(client, fake_tvmaze):
    calls = fake_tvmaze(
        lambda req: httpx.Response(200, json={"image": {"original": ORIGINAL_URL}})
    )
    custom = "https://example.com/custom-poster.jpg"
    r = client.post(
        "/series",
        json={"title": "Fallout", "genre": "Sci-Fi", "image_url": custom},
    )
    assert r.status_code == 201
    assert r.json()["image_url"] == custom
    assert calls == []


@pytest.mark.parametrize(
    "handler",
    [
        pytest.param(
            lambda req: (_ for _ in ()).throw(
                httpx.ReadTimeout("timed out", request=req)
            ),
            id="timeout",
        ),
        pytest.param(
            lambda req: (_ for _ in ()).throw(
                httpx.ConnectError("offline", request=req)
            ),
            id="connect-error",
        ),
        pytest.param(lambda req: httpx.Response(404), id="not-found"),
        pytest.param(lambda req: httpx.Response(503), id="server-error"),
        pytest.param(
            lambda req: httpx.Response(200, content=b"not-json"), id="bad-json"
        ),
        pytest.param(
            lambda req: httpx.Response(
                200, json={"image": {"original": "javascript:alert(1)"}}
            ),
            id="unsafe-scheme",
        ),
    ],
)
def test_tvmaze_errors_fall_back_silently_to_none(client, fake_tvmaze, handler):
    fake_tvmaze(handler)
    r = client.post("/series", json={"title": "Unknown Show", "genre": "Drama"})
    assert r.status_code == 201
    assert r.json()["image_url"] is None


def test_from_text_autofetches_tvmaze_poster(client, fake_tvmaze):
    ai_payload = {
        "title": "Fallout",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 5,
        "status": "Watching",
        "notes": "New Vegas arc.",
    }
    ai = AIClient(
        "http://ai-service",
        transport=httpx.MockTransport(lambda req: httpx.Response(200, json=ai_payload)),
    )
    app.dependency_overrides[get_ai_client] = lambda: ai
    calls = fake_tvmaze(
        lambda req: httpx.Response(200, json={"image": {"original": ORIGINAL_URL}})
    )

    r = client.post("/series/from-text", json={"text": "Watching Fallout S2E5"})
    assert r.status_code == 201
    assert r.json()["image_url"] == ORIGINAL_URL
    assert len(calls) == 1
