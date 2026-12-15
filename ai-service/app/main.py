from typing import Annotated

from fastapi import Depends, FastAPI

from app.agent import Deps, extract_agent
from app.schemas import ExtractRequest, SeriesExtraction

app = FastAPI(title="Series Tracker AI service")


def get_deps() -> Deps:
    return Deps()


DepsDep = Annotated[Deps, Depends(get_deps)]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/extract")
async def extract(body: ExtractRequest, deps: DepsDep) -> SeriesExtraction:
    result = await extract_agent.run(body.text, deps=deps)
    return result.output
