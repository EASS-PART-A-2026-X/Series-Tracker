from fastapi import status

VALID_BENEFIT = {
    "title": "הנחה בארנונה",
    "category": "דיור",
    "min_age": 18,
    "description": "הנחה לסטודנטים",
}


def test_create_returns_201_with_defaults(client):
    r = client.post("/benefits", json=VALID_BENEFIT)
    assert r.status_code == status.HTTP_201_CREATED
    body = r.json()
    assert body["id"] >= 1
    assert body["title"] == "הנחה בארנונה"


def test_unknown_field_is_rejected(client):
    r = client.post("/benefits", json={**VALID_BENEFIT, "fake_field": "oops"})
    assert r.status_code == 422
    assert r.json()["detail"][0]["type"] == "extra_forbidden"


def test_missing_benefit_is_404(client):
    for method in ("GET", "PATCH", "DELETE"):
        body = {} if method == "PATCH" else None
        r = client.request(method, "/benefits/999", json=body)
        assert r.status_code == 404
        assert r.json() == {"detail": "Benefit not found"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_get_returns_what_was_created(client):
    created = client.post("/benefits", json=VALID_BENEFIT).json()
    assert client.get(f"/benefits/{created['id']}").json() == created


def test_invalid_bodies_are_422(client):
    bad_bodies = [
        {"title": "", "category": "דיור"},  # title too short
        {"title": "קצבה", "min_age": -1},  # age < 0
        {"title": "קצבה", "min_age": 121},  # age > 120
        {"category": "דיור"},  # title missing entirely
    ]
    for body in bad_bodies:
        r = client.post("/benefits", json=body)
        assert r.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_patch_changes_only_sent_fields(client):
    rid = client.post("/benefits", json=VALID_BENEFIT).json()["id"]
    r = client.patch(f"/benefits/{rid}", json={"min_age": 67})
    assert r.status_code == 200
    assert r.json()["min_age"] == 67
    assert r.json()["title"] == "הנחה בארנונה"  # unchanged


def test_delete_then_404(client):
    rid = client.post("/benefits", json=VALID_BENEFIT).json()["id"]
    assert client.delete(f"/benefits/{rid}").status_code == status.HTTP_204_NO_CONTENT
    assert client.get(f"/benefits/{rid}").status_code == 404


def test_each_test_starts_empty(client):
    assert client.get("/benefits").json() == []
