import asyncio
import json
import logging

from pydantic_ai import (
    ModelAPIError,
    ModelHTTPError,
    ModelMessage,
    ModelResponse,
    TextPart,
    ToolCallPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app import main
from app.agent import (
    ALLOWED_GENRES,
    ALLOWED_STATUSES,
    Deps,
    extract_agent,
    parse_season_episode,
)

GOOD = {
    "title": "Severance",
    "genre": "Sci-Fi",
    "season": 2,
    "episode": 4,
    "status": "Watching",
    "notes": "Stopped at minute 20 on Apple TV+; airs every Friday.",
}


def scripted_model(outputs: list[dict]) -> FunctionModel:
    replies = iter(outputs)

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        if len(messages) == 1:
            return ModelResponse(
                parts=[
                    ToolCallPart("allowed_genres", {}),
                    ToolCallPart("allowed_statuses", {}),
                ]
            )
        output_tool = info.output_tools[0].name
        return ModelResponse(
            parts=[ToolCallPart(output_tool, json.dumps(next(replies)))]
        )

    return FunctionModel(respond)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_extract_happy_path(client):
    with extract_agent.override(model=TestModel(custom_output_args=GOOD)):
        r = client.post(
            "/extract",
            json={
                "text": "Watching Severance S2E4 on Apple TV+, stopped at minute 20, airs every Friday."
            },
        )
    assert r.status_code == 200
    assert r.json() == GOOD


def test_extract_plan_to_watch(client):
    planned = {
        **GOOD,
        "status": "Plan to Watch",
        "notes": "Saved on Crunchyroll; new episodes air Sundays.",
    }
    with extract_agent.override(model=scripted_model([planned])):
        r = client.post(
            "/extract",
            json={
                "text": "Plan to Watch Severance on Crunchyroll, new episodes air Sundays."
            },
        )
    assert r.status_code == 200
    assert r.json()["status"] == "Plan to Watch"
    assert "Sundays" in r.json()["notes"]


def test_request_validation_is_422(client):
    bodies = ({"text": ""}, {"text": "   "}, {"text": "x" * 5001}, {"txt": "series"})
    for body in bodies:
        assert client.post("/extract", json=body).status_code == 422, body


def test_unknown_genre_makes_the_model_retry(client):
    invalid = {**GOOD, "genre": "UnknownGenre"}
    with extract_agent.override(model=scripted_model([invalid, GOOD])):
        r = client.post(
            "/extract", json={"text": "Watching Severance season 2 episode 4."}
        )
    assert r.status_code == 200
    assert r.json()["genre"] == "Sci-Fi"


def test_unknown_status_makes_the_model_retry(client):
    invalid = {**GOOD, "status": "On Hold"}
    with extract_agent.override(model=scripted_model([invalid, GOOD])):
        r = client.post(
            "/extract", json={"text": "Watching Severance season 2 episode 4."}
        )
    assert r.status_code == 200
    assert r.json()["status"] == "Watching"


def test_default_runtime_testmodel_succeeds_without_override(client):
    r = client.post(
        "/extract",
        json={"text": "Watching Dark season 1 episode 3 on Netflix, airs Fridays."},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["title"]
    assert data["genre"] in ALLOWED_GENRES
    assert data["status"] in ALLOWED_STATUSES
    assert data["season"] >= 0
    assert data["episode"] >= 0


def test_extract_waiting_status(client):
    waiting = {
        **GOOD,
        "season": 2,
        "episode": 10,
        "status": "Waiting",
        "notes": "Finished latest season on Apple TV+, waiting for Season 3.",
    }
    with extract_agent.override(model=scripted_model([waiting])):
        r = client.post(
            "/extract",
            json={
                "text": "Done with the latest season of Severance S2E10 on Apple TV+, waiting for the next season."
            },
        )
    assert r.status_code == 200
    assert r.json()["status"] == "Waiting"
    assert r.json()["season"] == 2
    assert r.json()["episode"] == 10


def test_default_testmodel_output_is_schema_valid():
    result = extract_agent.run_sync("anything", deps=Deps())
    assert result.output.season >= 0
    assert result.output.episode >= 0
    assert result.output.title
    assert result.output.genre in ALLOWED_GENRES
    assert result.output.status in ALLOWED_STATUSES
    assert ALLOWED_STATUSES == frozenset(
        {"Plan to Watch", "Watching", "Waiting", "Completed"}
    )
    assert "On Hold" not in ALLOWED_STATUSES


def test_instructions_mention_airing_and_stopping_notes():
    text = " ".join(
        getattr(item, "value", str(item)) for item in extract_agent._instructions
    ).lower()
    assert "notes" in text
    assert "plan to watch" in text
    assert "waiting" in text
    assert "stopping" in text or "minute" in text


def test_usage_limit_is_429(client):
    def loops_forever(messages, info):
        return ModelResponse(parts=[ToolCallPart("allowed_genres", {})])

    with extract_agent.override(model=FunctionModel(loops_forever)):
        r = client.post("/extract", json={"text": "Severance"})
    assert r.status_code == 429
    assert r.json() == {"detail": "AI budget exceeded"}


def test_malformed_output_is_502_after_retries(client):
    junk = {"title": "", "genre": "", "season": -1, "episode": -5}
    with extract_agent.override(model=scripted_model([junk] * 5)):
        r = client.post("/extract", json={"text": "Severance"})
    assert r.status_code == 502
    assert r.json() == {"detail": "AI returned invalid output"}


def test_plain_text_instead_of_structured_output_is_502(client):
    def chatty(messages, info):
        return ModelResponse(parts=[TextPart("Sure! Here is a great series...")])

    with extract_agent.override(model=FunctionModel(chatty)):
        r = client.post("/extract", json={"text": "Severance"})
    assert r.status_code == 502
    assert r.json() == {"detail": "AI returned invalid output"}


def test_slow_model_is_504(client, monkeypatch):
    async def slow(messages, info):
        await asyncio.sleep(1)
        return ModelResponse(parts=[TextPart("too late")])

    monkeypatch.setattr(main, "MODEL_TIMEOUT_SECONDS", 0.05)
    with extract_agent.override(model=FunctionModel(slow)):
        r = client.post("/extract", json={"text": "Severance"})
    assert r.status_code == 504
    assert r.json() == {"detail": "AI model timed out"}


def test_provider_failure_is_500_not_retried(client):
    def rate_limited(messages, info):
        raise ModelHTTPError(status_code=429, model_name="test")

    with extract_agent.override(model=FunctionModel(rate_limited)):
        r = client.post("/extract", json={"text": "Severance"})
    assert r.status_code == 500
    assert r.json() == {"detail": "AI provider failed"}


def test_provider_auth_error_is_500_misconfigured(client):
    def bad_key(messages, info):
        raise ModelHTTPError(status_code=401, model_name="test")

    with extract_agent.override(model=FunctionModel(bad_key)):
        r = client.post("/extract", json={"text": "Severance"})
    assert r.status_code == 500
    assert r.json() == {"detail": "AI model misconfigured"}


def test_provider_unreachable_is_500(client):
    def unreachable(messages, info):
        raise ModelAPIError(model_name="test", message="connection error")

    with extract_agent.override(model=FunctionModel(unreachable)):
        r = client.post("/extract", json={"text": "Severance"})
    assert r.status_code == 500
    assert r.json() == {"detail": "AI provider failed"}


def test_usage_is_logged_without_the_text(client, caplog):
    caplog.set_level(logging.INFO, logger="ai-service")
    with extract_agent.override(model=TestModel(custom_output_args=GOOD)):
        r = client.post("/extract", json={"text": "my secret private watchlist note"})
    assert r.status_code == 200
    assert "requests=" in caplog.text
    assert "secret private" not in caplog.text


def test_parse_season_episode_plain_tool():
    assert parse_season_episode("Severance S2E4") == {"season": 2, "episode": 4}
    assert parse_season_episode("Season 3 Episode 12") == {"season": 3, "episode": 12}
    assert parse_season_episode("ep 7") == {"season": None, "episode": 7}
    assert parse_season_episode("season 5") == {"season": 5, "episode": None}
    assert parse_season_episode("just watching") == {"season": None, "episode": None}
