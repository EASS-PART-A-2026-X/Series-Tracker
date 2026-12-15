import json

from pydantic_ai import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app.agent import ALLOWED_GENRES, ALLOWED_STATUSES, Deps, extract_agent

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


def test_extract_waiting_for_new_episodes(client):
    waiting = {
        **GOOD,
        "status": "Waiting for New Episodes",
        "notes": "Caught up on Crunchyroll; new episodes air Sundays.",
    }
    with extract_agent.override(model=scripted_model([waiting])):
        r = client.post(
            "/extract",
            json={
                "text": "Caught up on Severance on Crunchyroll, new episodes air Sundays."
            },
        )
    assert r.status_code == 200
    assert r.json()["status"] == "Waiting for New Episodes"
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
    invalid = {**GOOD, "status": "Bingeing"}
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


def test_default_testmodel_output_is_schema_valid():
    result = extract_agent.run_sync("anything", deps=Deps())
    assert result.output.season >= 0
    assert result.output.episode >= 0
    assert result.output.title
    assert result.output.genre in ALLOWED_GENRES
    assert result.output.status in ALLOWED_STATUSES
    assert "Waiting for New Episodes" in ALLOWED_STATUSES


def test_instructions_mention_airing_and_stopping_notes():
    text = " ".join(
        getattr(item, "value", str(item)) for item in extract_agent._instructions
    ).lower()
    assert "notes" in text
    assert "waiting for new episodes" in text
    assert "stopping" in text or "minute" in text
