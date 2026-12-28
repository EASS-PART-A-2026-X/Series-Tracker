from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, status
from sqlmodel import Session, select

from app import db
from app.ai_client import (
    AIClient,
    AIClientDep,
    AIServiceBadOutput,
    AIServiceUnavailable,
)
from app.models import (
    FromTextRequest,
    Series,
    SeriesCreate,
    SeriesPublic,
    SeriesUpdate,
)
from app.poster import PosterFetcher, PosterFetcherDep
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.create_db_and_tables()
    with Session(db.engine) as session:
        seed_if_empty(session)
    app.state.ai_client = AIClient()
    app.state.poster_fetcher = PosterFetcher()
    try:
        yield
    finally:
        app.state.ai_client.close()
        app.state.poster_fetcher.close()
        db.engine.dispose()


app = FastAPI(title="Series Tracker API", lifespan=lifespan)


def save(session: Session, series: Series) -> Series:
    session.add(series)
    session.commit()
    session.refresh(series)
    return series


def get_or_404(session: Session, series_id: int) -> Series:
    series = session.get(Series, series_id)
    if series is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Series not found")
    return series


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/series", response_model=list[SeriesPublic])
def list_series(
    session: db.SessionDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[Series]:
    query = select(Series).order_by(Series.id).offset(offset).limit(limit)
    return list(session.exec(query).all())


@app.post("/series", response_model=SeriesPublic, status_code=status.HTTP_201_CREATED)
def create_series(
    body: SeriesCreate, session: db.SessionDep, posters: PosterFetcherDep
) -> Series:
    series = Series.model_validate(body)
    if series.image_url is None:
        series.image_url = posters.fetch_poster_url(series.title)
    return save(session, series)


@app.get("/series/{series_id}", response_model=SeriesPublic)
def get_series(series_id: int, session: db.SessionDep) -> Series:
    return get_or_404(session, series_id)


NON_NULLABLE_UPDATE_FIELDS = frozenset(
    {"title", "genre", "season", "episode", "status"}
)


@app.patch("/series/{series_id}", response_model=SeriesPublic)
def update_series(series_id: int, body: SeriesUpdate, session: db.SessionDep) -> Series:
    series = get_or_404(session, series_id)
    updates = {
        key: value
        for key, value in body.model_dump(exclude_unset=True).items()
        if value is not None or key not in NON_NULLABLE_UPDATE_FIELDS
    }
    series.sqlmodel_update(updates)
    return save(session, series)


@app.delete("/series/{series_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_series(series_id: int, session: db.SessionDep) -> None:
    session.delete(get_or_404(session, series_id))
    session.commit()


@app.post(
    "/series/from-text",
    response_model=SeriesPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_series_from_text(
    body: FromTextRequest,
    session: db.SessionDep,
    ai: AIClientDep,
    posters: PosterFetcherDep,
) -> Series:
    try:
        new_series = ai.extract_series(body.text)
    except AIServiceUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service unavailable",
        ) from exc
    except AIServiceBadOutput as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI service returned invalid output",
        ) from exc
    series = Series.model_validate(new_series)
    if series.image_url is None:
        series.image_url = posters.fetch_poster_url(series.title)
    return save(session, series)
