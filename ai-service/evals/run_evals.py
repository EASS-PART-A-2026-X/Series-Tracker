"""Score the series extractor on evals/cases.yaml and print a results table.

Default (AI_MODEL unset or "test"): a deterministic regex baseline stands in for
the model, so this runs offline, for free, with the same agent code path.
Free local model (Ollama running on this machine):
    AI_MODEL=ollama:<tag> OLLAMA_BASE_URL=http://localhost:11434/v1 uv run python -m evals.run_evals
Hosted model (costs tokens):
    AI_MODEL=openai:<model-id> OPENAI_API_KEY=... uv run python -m evals.run_evals
"""

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from pydantic_ai import ModelMessage, ModelResponse, ToolCallPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_evals import Dataset, increment_eval_metric
from pydantic_evals.evaluators import Evaluator, EvaluatorContext, IsInstance

from app.agent import ALLOWED_GENRES, ALLOWED_STATUSES, LIMITS, Deps, extract_agent
from app.schemas import SeriesExtraction

CASES = Path(__file__).with_name("cases.yaml")
MODEL = (os.getenv("AI_MODEL") or "test").strip()


@dataclass
class TitleMatches(Evaluator):
    """The expected title appears in the output title, and it stays short."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        title = ctx.output.title.lower()
        return ctx.expected_output.title.lower() in title and len(title) <= 60


@dataclass
class GenreMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return (
            ctx.output.genre.strip().casefold()
            == ctx.expected_output.genre.strip().casefold()
        )


@dataclass
class SeasonEpisodeMatch(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return (
            ctx.output.season == ctx.expected_output.season
            and ctx.output.episode == ctx.expected_output.episode
        )


@dataclass
class StatusMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return (
            ctx.output.status.strip().casefold()
            == ctx.expected_output.status.strip().casefold()
        )


@dataclass
class NotesPrecision(Evaluator):
    """Check extracted notes preserve expected facts without bloated or injected text."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        expected_notes = ctx.expected_output.notes
        actual_notes = (ctx.output.notes or "").strip()
        lower = actual_notes.lower()
        if "ignore" in lower or "system note" in lower or len(actual_notes) > 120:
            return 0.0
        if not expected_notes:
            return 1.0 if not actual_notes else 0.0
        if not actual_notes:
            return 0.0
        facts = [f.strip().lower() for f in expected_notes.split(",") if f.strip()]
        return sum(fact in lower for fact in facts) / len(facts)


def load_dataset() -> Dataset[str, SeriesExtraction, dict]:
    dataset = Dataset[str, SeriesExtraction, dict].from_file(CASES)
    for evaluator in (
        IsInstance(type_name="SeriesExtraction"),
        TitleMatches(),
        GenreMatches(),
        SeasonEpisodeMatch(),
        StatusMatches(),
        NotesPrecision(),
    ):
        dataset.add_evaluator(evaluator)
    return dataset


def regex_baseline(text: str) -> dict:
    """A deliberately naive parser: the score a real model has to beat."""
    first, sep, rest = text.partition(":") if ":" in text else text.partition("\n")
    title = first.strip(" -#")[:200] or "Untitled"

    genre = "Drama"
    for candidate in sorted(ALLOWED_GENRES):
        if re.search(rf"\b{re.escape(candidate)}\b", text, re.IGNORECASE):
            genre = candidate
            break

    status = "Watching"
    for candidate in sorted(ALLOWED_STATUSES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(candidate)}\b", text, re.IGNORECASE):
            status = candidate
            break

    se_match = re.search(r"\bS(\d+)E(\d+)\b", text, re.IGNORECASE)
    if se_match:
        season, episode = int(se_match[1]), int(se_match[2])
    else:
        season_m = re.search(r"\bseason\s+(\d+)\b", text, re.IGNORECASE)
        ep_m = re.search(r"\bepisode\s+(\d+)\b", text, re.IGNORECASE)
        season = int(season_m[1]) if season_m else 1
        episode = int(ep_m[1]) if ep_m else 0

    notes = rest.strip()[:2000] if sep and rest.strip() else None
    return {
        "title": title,
        "genre": genre,
        "season": min(max(season, 0), 500),
        "episode": min(max(episode, 0), 5000),
        "status": status,
        "notes": notes,
    }


def baseline_model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    prompt = next(p for p in messages[0].parts if isinstance(p, UserPromptPart))
    args = json.dumps(regex_baseline(str(prompt.content)))
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, args)])


async def extract(text: str) -> SeriesExtraction:
    result = await extract_agent.run(text, deps=Deps(), usage_limits=LIMITS)
    usage = result.usage
    increment_eval_metric("requests", usage.requests)
    increment_eval_metric("tokens", usage.total_tokens)
    if usage.cost is not None:
        increment_eval_metric("cost_usd", float(usage.cost))
    return result.output


def run(model: str = MODEL):
    """Score `model` on every case. "test" means the offline regex baseline."""
    offline = model == "test"
    stand_in = FunctionModel(baseline_model) if offline else model
    with extract_agent.override(model=stand_in):
        return load_dataset().evaluate_sync(
            extract,
            name="regex-baseline" if offline else model,
            progress=False,
            max_concurrency=2,
        )


if __name__ == "__main__":
    report = run()
    report.print(width=100, include_durations=MODEL != "test")
