from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.models import SeriesCreate
from app.seed import DEMO_PASSWORD, DEMO_USERNAME, SEED, seed_if_empty


def test_data_survives_restart(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'app.db'}"

    monkeypatch.setattr(db, "engine", db.make_engine(url))  # "process" 1
    with TestClient(app) as client:  # `with` runs lifespan startup + shutdown
        login = client.post(
            "/auth/login",
            json={"username": DEMO_USERNAME, "password": DEMO_PASSWORD},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['token']}"}

        assert len(client.get("/series", headers=headers).json()) == len(SEED)
        created = client.post(
            "/series",
            headers=headers,
            json={
                "title": "Dark",
                "genre": "Sci-Fi",
                "season": 1,
                "episode": 2,
                "status": "Watching",
            },
        )
        assert created.status_code == 201

    monkeypatch.setattr(db, "engine", db.make_engine(url))  # "process" 2
    with TestClient(app) as client:
        # Both the persisted session token and the series row survive restart.
        titles = [s["title"] for s in client.get("/series", headers=headers).json()]
    assert titles == [row["title"] for row in SEED] + ["Dark"]  # no double seed


def test_seed_is_idempotent(session):
    for row in SEED:  # same rules as a POST body
        SeriesCreate.model_validate(row)
    assert seed_if_empty(session) == len(SEED)
    assert seed_if_empty(session) == 0


def test_file_sqlite_enables_wal_and_busy_timeout(tmp_path):
    eng = db.make_engine(f"sqlite:///{tmp_path / 'wal.db'}")
    try:
        with eng.connect() as conn:
            mode = conn.exec_driver_sql("PRAGMA journal_mode").scalar_one()
            timeout = conn.exec_driver_sql("PRAGMA busy_timeout").scalar_one()
            fk = conn.exec_driver_sql("PRAGMA foreign_keys").scalar_one()
        assert str(mode).lower() == "wal"
        assert int(timeout) == 5000
        assert int(fk) == 1
    finally:
        eng.dispose()
