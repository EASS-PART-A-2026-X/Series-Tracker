"""POST /series/from-text with ai-service faked by httpx.MockTransport."""

import json

import httpx
import pytest

from app.ai_client import TIMEOUT, AIClient, get_ai_client
from app.main import app

GOOD = {
    "title": "Severance",
    "genre": "Sci-Fi",
    "season": 2,
    "episode": 4,
    "status": "Watching",
    "notes": "Stopped after episode 4 in season 2.",
}

DETAIL = {502: "AI service returned invalid output", 503: "AI service unavailable"}


@pytest.fixture(autouse=True)
def no_backoff(monkeypatch):
    # tenacity sleeps between attempts; make retries instant in tests.
    monkeypatch.setattr(AIClient._post_extract.retry, "sleep", lambda seconds: None)


@pytest.fixture
def fake_ai(client):
    """fake_ai(handler) routes backend ai-service calls to handler(request)."""
    calls: list[httpx.Request] = []

    def install(handler):
        def recording(request: httpx.Request) -> httpx.Response:
            calls.append(request)
            return handler(request)

        ai = AIClient("http://ai-service", transport=httpx.MockTransport(recording))
        app.dependency_overrides[get_ai_client] = lambda: ai
        return calls

    return install


def post_text(client, text="Watching Severance season 2 episode 4."):
    return client.post("/series/from-text", json={"text": text})


def test_ai_down_is_503_after_three_attempts(client, fake_ai):
    def refuse(request):
        raise httpx.ConnectError("connection refused", request=request)

    calls = fake_ai(refuse)
    r = post_text(client)
    assert r.status_code == 503
    assert r.json() == {"detail": "AI service unavailable"}
    assert len(calls) == 3
    assert client.get("/series").json() == []


def test_broken_contract_is_502(client, fake_ai):
    fake_ai(lambda request: httpx.Response(200, json={"unexpected": "payload"}))
    r = post_text(client)
    assert r.status_code == 502
    assert r.json() == {"detail": "AI service returned invalid output"}


@pytest.mark.parametrize(
    ("ai_status", "expected"),
    [
        pytest.param(429, 503, id="budget-429"),
        pytest.param(502, 502, id="invalid-output-502"),
        pytest.param(500, 503, id="crash-500"),
        pytest.param(422, 502, id="our-bug-422"),
    ],
)
def test_not_retried(client, fake_ai, ai_status, expected):
    calls = fake_ai(lambda request: httpx.Response(ai_status))
    r = post_text(client)
    assert r.status_code == expected
    assert r.json() == {"detail": DETAIL[expected]}
    assert len(calls) == 1


def test_timeouts_are_explicit():
    phases = (TIMEOUT.connect, TIMEOUT.read, TIMEOUT.write, TIMEOUT.pool)
    assert phases == (2.0, 30.0, 5.0, 2.0)
    ai = AIClient()
    assert ai._http.timeout == TIMEOUT
    ai.close()


def test_success_stores_the_series(client, fake_ai):
    calls = fake_ai(lambda request: httpx.Response(200, json=GOOD))
    r = post_text(client)
    assert r.status_code == 201
    saved = r.json()
    assert saved["title"] == "Severance"
    assert saved["genre"] == "Sci-Fi"
    assert saved["season"] == 2
    assert saved["episode"] == 4
    assert saved["status"] == "Watching"
    assert client.get(f"/series/{saved['id']}").json() == saved
    [sent] = calls
    assert (sent.method, sent.url.path) == ("POST", "/extract")
    assert json.loads(sent.content) == {
        "text": "Watching Severance season 2 episode 4."
    }


def test_ai_timeout_is_503_after_three_attempts(client, fake_ai):
    def slow(request):
        raise httpx.ReadTimeout("model took too long", request=request)

    calls = fake_ai(slow)
    r = post_text(client)
    assert r.status_code == 503
    assert r.json() == {"detail": "AI service unavailable"}
    assert len(calls) == 3
    assert client.get("/series").json() == []


def test_503_and_504_are_retried_then_succeed(client, fake_ai):
    replies = iter([httpx.Response(503), httpx.Response(504)])
    calls = fake_ai(lambda request: next(replies, httpx.Response(200, json=GOOD)))
    assert post_text(client).status_code == 201
    assert len(calls) == 3


def test_timeout_is_retried_then_succeeds(client, fake_ai):
    def slow_once(request):
        if len(calls) == 1:
            raise httpx.ReadTimeout("model took too long", request=request)
        return httpx.Response(200, json=GOOD)

    calls = fake_ai(slow_once)
    assert post_text(client).status_code == 201
    assert len(calls) == 2


@pytest.mark.parametrize(
    "text",
    [pytest.param("", id="empty"), pytest.param("  \n\t ", id="whitespace-only")],
)
def test_invalid_text_makes_no_ai_call(client, fake_ai, text):
    calls = fake_ai(lambda request: httpx.Response(200, json=GOOD))
    assert post_text(client, text).status_code == 422
    assert calls == []
