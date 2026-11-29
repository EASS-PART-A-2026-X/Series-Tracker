import json

from pydantic_ai import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel

from app.agent import Deps, extract_agent, months_to_years

GOOD = {
    "title": "Student Transit Pass",
    "category": "Transport",
    "min_age": 18,
    "description": "Discounted public transit pass for eligible students.",
}


def scripted_model(outputs: list[dict]) -> FunctionModel:
    replies = iter(outputs)

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart("allowed_categories", {})])
        output_tool = info.output_tools[0].name
        return ModelResponse(
            parts=[ToolCallPart(output_tool, json.dumps(next(replies)))]
        )

    return FunctionModel(respond)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_extract_happy_path(client):
    with extract_agent.override(model=TestModel(custom_output_args=GOOD)):
        r = client.post("/extract", json={"text": "Student transit discount"})
    assert r.status_code == 200
    assert r.json() == GOOD


def test_request_validation_is_422(client):
    bodies = ({"text": ""}, {"text": "   "}, {"text": "x" * 5001}, {"txt": "benefit"})
    for body in bodies:
        assert client.post("/extract", json=body).status_code == 422, body


def test_unknown_category_makes_the_model_retry(client):
    invalid = {**GOOD, "category": "InvalidCategory"}
    with extract_agent.override(model=scripted_model([invalid, GOOD])):
        r = client.post("/extract", json={"text": "Student transit discount"})
    assert r.status_code == 200
    assert r.json()["category"] == "Transport"


def test_default_testmodel_output_is_schema_valid():
    with extract_agent.override(model=TestModel(custom_output_args=GOOD)):
        result = extract_agent.run_sync("anything", deps=Deps())
    assert result.output.min_age >= 0
    assert result.output.title


def test_tools_are_plain_functions():
    assert months_to_years(24) == 2
