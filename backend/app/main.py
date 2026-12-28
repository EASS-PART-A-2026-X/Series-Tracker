from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app import db
from app.ai_client import (
    AIClient,
    AIClientDep,
    AIServiceBadOutput,
    AIServiceUnavailable,
)
from app.auth import (
    DUMMY_PASSWORD_HASH,
    BearerTokenDep,
    CurrentUserDep,
    create_session,
    hash_password,
    revoke_session,
    verify_password,
)
from app.models import (
    AuthResponse,
    FromTextRequest,
    LoginRequest,
    RegisterRequest,
    Series,
    SeriesCreate,
    SeriesPublic,
    SeriesUpdate,
    User,
    UserPublic,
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


def get_or_404(session: Session, series_id: int, user_id: int) -> Series:
    series = session.get(Series, series_id)
    if series is None or series.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Series not found")
    return series


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/auth/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(body: RegisterRequest, session: db.SessionDep) -> AuthResponse:
    existing = session.exec(select(User).where(User.username == body.username)).first()
    if existing is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="Username is already taken"
        )
    user = User(username=body.username, password_hash=hash_password(body.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="Username is already taken"
        ) from exc
    session.refresh(user)
    assert user.id is not None
    token = create_session(session, user.id)
    return AuthResponse(
        token=token, user=UserPublic(id=user.id, username=user.username)
    )


@app.post("/auth/login", response_model=AuthResponse)
def login(body: LoginRequest, session: db.SessionDep) -> AuthResponse:
    user = session.exec(select(User).where(User.username == body.username)).first()
    if user is None:
        verify_password(body.password, DUMMY_PASSWORD_HASH)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password"
        )
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password"
        )
    assert user.id is not None
    token = create_session(session, user.id)
    return AuthResponse(
        token=token, user=UserPublic(id=user.id, username=user.username)
    )


@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    _user: CurrentUserDep,
    token: BearerTokenDep,
    session: db.SessionDep,
) -> None:
    revoke_session(session, token)


@app.get("/auth/me", response_model=UserPublic)
def me(current_user: CurrentUserDep) -> UserPublic:
    assert current_user.id is not None
    return UserPublic(id=current_user.id, username=current_user.username)


@app.get("/series", response_model=list[SeriesPublic])
def list_series(
    session: db.SessionDep,
    current_user: CurrentUserDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[Series]:
    query = (
        select(Series)
        .where(Series.user_id == current_user.id)
        .order_by(Series.id)
        .offset(offset)
        .limit(limit)
    )
    return list(session.exec(query).all())


@app.post("/series", response_model=SeriesPublic, status_code=status.HTTP_201_CREATED)
def create_series(
    body: SeriesCreate,
    session: db.SessionDep,
    current_user: CurrentUserDep,
    posters: PosterFetcherDep,
) -> Series:
    assert current_user.id is not None
    series = Series.model_validate(body, update={"user_id": current_user.id})
    if series.image_url is None:
        series.image_url = posters.fetch_poster_url(series.title)
    return save(session, series)


@app.get("/series/{series_id}", response_model=SeriesPublic)
def get_series(
    series_id: int,
    session: db.SessionDep,
    current_user: CurrentUserDep,
) -> Series:
    assert current_user.id is not None
    return get_or_404(session, series_id, current_user.id)


NON_NULLABLE_UPDATE_FIELDS = frozenset(
    {"title", "genre", "season", "episode", "status"}
)


@app.patch("/series/{series_id}", response_model=SeriesPublic)
def update_series(
    series_id: int,
    body: SeriesUpdate,
    session: db.SessionDep,
    current_user: CurrentUserDep,
) -> Series:
    assert current_user.id is not None
    series = get_or_404(session, series_id, current_user.id)
    updates = {
        key: value
        for key, value in body.model_dump(exclude_unset=True).items()
        if value is not None or key not in NON_NULLABLE_UPDATE_FIELDS
    }
    series.sqlmodel_update(updates)
    return save(session, series)


@app.delete("/series/{series_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_series(
    series_id: int,
    session: db.SessionDep,
    current_user: CurrentUserDep,
) -> None:
    assert current_user.id is not None
    session.delete(get_or_404(session, series_id, current_user.id))
    session.commit()


@app.post(
    "/series/from-text",
    response_model=SeriesPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_series_from_text(
    body: FromTextRequest,
    session: db.SessionDep,
    current_user: CurrentUserDep,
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
    assert current_user.id is not None
    series = Series.model_validate(new_series, update={"user_id": current_user.id})
    if series.image_url is None:
        series.image_url = posters.fetch_poster_url(series.title)
    return save(session, series)
