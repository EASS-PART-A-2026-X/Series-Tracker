from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.models import BenefitCreate
from app.seed import SEED, seed_if_empty


def test_data_survives_restart(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'app.db'}"

    monkeypatch.setattr(db, "engine", db.make_engine(url))  # "process" 1
    with TestClient(app) as client:  # `with` runs lifespan startup + shutdown
        assert len(client.get("/benefits").json()) == len(SEED)  # seeded
        client.post("/benefits", json={"title": "מענק מיוחד", "min_age": 21})

    monkeypatch.setattr(db, "engine", db.make_engine(url))  # "process" 2
    with TestClient(app) as client:
        titles = [b["title"] for b in client.get("/benefits").json()]
    assert titles == [row["title"] for row in SEED] + ["מענק מיוחד"]  # no double seed


def test_seed_is_idempotent(session):
    for row in SEED:  # same rules as a POST body
        BenefitCreate.model_validate(row)
    assert seed_if_empty(session) == len(SEED)
    assert seed_if_empty(session) == 0
