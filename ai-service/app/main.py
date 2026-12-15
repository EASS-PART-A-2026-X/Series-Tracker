import asyncio
import logging
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic_ai import (
    ModelAPIError,
    ModelHTTPError,
    UnexpectedModelBehavior,
    UsageLimitExceeded,
)

from app.agent import LIMITS, Deps, extract_agent
from app.schemas import ExtractRequest, SeriesExtraction

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai-service")

# Wall-clock cap per request; keep it below the backend's 30 s read timeout.
MODEL_TIMEOUT_SECONDS = 25.0

app = FastAPI(title="Series Tracker AI service")


def get_deps() -> Deps:
    return Deps()


DepsDep = Annotated[Deps, Depends(get_deps)]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/extract")
async def extract(body: ExtractRequest, deps: DepsDep) -> SeriesExtraction:
    try:
        async with asyncio.timeout(MODEL_TIMEOUT_SECONDS):
            result = await extract_agent.run(body.text, deps=deps, usage_limits=LIMITS)
    except UsageLimitExceeded as exc:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, detail="AI budget exceeded"
        ) from exc
    except UnexpectedModelBehavior as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, detail="AI returned invalid output"
        ) from exc
    except ModelHTTPError as exc:
        logger.warning("model provider error: status_code=%d", exc.status_code)
        if exc.status_code in (401, 403):
            detail = "AI model misconfigured"
        else:
            detail = "AI provider failed"
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail
        ) from exc
    except ModelAPIError as exc:
        logger.warning("model provider unreachable: %s", exc.model_name)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, detail="AI provider failed"
        ) from exc
    except TimeoutError as exc:
        raise HTTPException(
            status.HTTP_504_GATEWAY_TIMEOUT, detail="AI model timed out"
        ) from exc

    usage = result.usage
    logger.info(
        "extract ok: requests=%d tool_calls=%d tokens=%d",
        usage.requests,
        usage.tool_calls,
        usage.total_tokens,
    )
    return result.output
