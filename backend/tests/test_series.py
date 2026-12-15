from fastapi import status

VALID_SERIES = {
    "title": "Severance",
    "genre": "Sci-Fi",
    "season": 2,
    "episode": 4,
    "status": "Watching",
    "notes": "עצרתי אחרי פרק 4 בעונה 2",
}


def test_create_returns_201_with_defaults(client):
    r = client.post("/series", json=VALID_SERIES)
    assert r.status_code == status.HTTP_201_CREATED
    body = r.json()
    assert body["id"] >= 1
    assert body["title"] == "Severance"
    assert body["season"] == 2
    assert body["episode"] == 4


def test_unknown_field_is_rejected(client):
    r = client.post("/series", json={**VALID_SERIES, "fake_field": "oops"})
    assert r.status_code == 422
    assert r.json()["detail"][0]["type"] == "extra_forbidden"


def test_missing_series_is_404(client):
    for method in ("GET", "PATCH", "DELETE"):
        body = {} if method == "PATCH" else None
        r = client.request(method, "/series/999", json=body)
        assert r.status_code == 404
        assert r.json() == {"detail": "Series not found"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_get_returns_what_was_created(client):
    created = client.post("/series", json=VALID_SERIES).json()
    assert client.get(f"/series/{created['id']}").json() == created


def test_invalid_bodies_are_422(client):
    bad_bodies = [
        {"title": "", "genre": "Drama"},  # title too short
        {"title": "Severance", "genre": "Sci-Fi", "episode": -1},  # episode < 0
        {"title": "Severance", "genre": "Sci-Fi", "season": -2},  # season < 0
        {"genre": "Drama"},  # title missing entirely
    ]
    for body in bad_bodies:
        r = client.post("/series", json=body)
        assert r.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_patch_changes_only_sent_fields(client):
    sid = client.post("/series", json=VALID_SERIES).json()["id"]
    r = client.patch(f"/series/{sid}", json={"episode": 5})
    assert r.status_code == 200
    assert r.json()["episode"] == 5
    assert r.json()["title"] == "Severance"  # unchanged
    assert r.json()["season"] == 2  # unchanged


def test_delete_then_404(client):
    sid = client.post("/series", json=VALID_SERIES).json()["id"]
    assert client.delete(f"/series/{sid}").status_code == status.HTTP_204_NO_CONTENT
    assert client.get(f"/series/{sid}").status_code == 404


def test_each_test_starts_empty(client):
    assert client.get("/series").json() == []
