"""Backend contract models must match the ai-service OpenAPI schema."""

import json
from pathlib import Path

from app.ai_client import SeriesExtraction
from app.models import FromTextRequest

PUBLISHED = json.loads((Path(__file__).parent / "ai_openapi.json").read_text())
SCHEMAS = PUBLISHED["components"]["schemas"]


def fields(schema: dict) -> dict:
    """Field names, types and limits (ignoring titles, descriptions, and null defaults)."""
    return {
        name: {
            k: v
            for k, v in rules.items()
            if k not in ("title", "description") and not (k == "default" and v is None)
        }
        for name, rules in schema["properties"].items()
    }


def test_backend_and_ai_service_agree():
    ours = fields(SeriesExtraction.model_json_schema())
    theirs = fields(SCHEMAS["SeriesExtraction"])
    assert {name: theirs.get(name) for name in ours} == ours

    our_text = fields(FromTextRequest.model_json_schema())["text"]
    assert fields(SCHEMAS["ExtractRequest"])["text"] == our_text
