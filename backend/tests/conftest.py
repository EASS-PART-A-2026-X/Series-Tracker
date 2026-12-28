from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.auth import create_session, hash_password
from app.db import get_session
from app.main import app
from app.models import User


@pytest.fixture(autouse=True)
def disable_live_tvmaze(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep pytest 100% offline: never make real TVMaze requests in tests."""
    monkeypatch.setenv("TVMAZE_LOOKUP", "0")


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.fixture
def anon_client(session: Session) -> Iterator[TestClient]:
    """Unauthenticated TestClient against the isolated in-memory database."""
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    """Authenticated TestClient backed by a real user and Bearer session token."""
    user = User(username="testuser", password_hash=hash_password("secret123"))
    session.add(user)
    session.commit()
    session.refresh(user)
    assert user.id is not None
    token = create_session(session, user.id)

    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app, headers={"Authorization": f"Bearer {token}"})
    app.dependency_overrides.clear()
