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


def test_create_without_image_url_defaults_to_none(client):
    r = client.post("/series", json=VALID_SERIES)
    assert r.status_code == status.HTTP_201_CREATED
    assert r.json()["image_url"] is None


def test_create_with_valid_image_urls(client):
    for url in (
        "https://images.unsplash.com/photo-1513694203232-719a280e022f?w=800",
        "http://example.com/poster.png",
    ):
        r = client.post("/series", json={**VALID_SERIES, "image_url": url})
        assert r.status_code == status.HTTP_201_CREATED
        assert r.json()["image_url"] == url


def test_create_blank_image_url_normalizes_to_none(client):
    r = client.post("/series", json={**VALID_SERIES, "image_url": "   "})
    assert r.status_code == status.HTTP_201_CREATED
    assert r.json()["image_url"] is None


def test_invalid_image_url_is_rejected(client):
    bad_urls = [
        "javascript:alert(1)",
        "data:image/svg+xml,<svg/>",
        "ftp://example.com/poster.jpg",
        "file:///etc/passwd",
        "not-a-url",
        "https://",
        "https://example.com/poster with spaces.jpg",
    ]
    sid = client.post("/series", json=VALID_SERIES).json()["id"]
    for bad in bad_urls:
        r_post = client.post("/series", json={**VALID_SERIES, "image_url": bad})
        assert r_post.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        r_patch = client.patch(f"/series/{sid}", json={"image_url": bad})
        assert r_patch.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_patch_sets_and_clears_image_url_and_forbids_extra(client):
    sid = client.post("/series", json=VALID_SERIES).json()["id"]
    url = "https://example.com/cover.jpg"
    r = client.patch(f"/series/{sid}", json={"image_url": url})
    assert r.status_code == 200
    assert r.json()["image_url"] == url

    r_clear = client.patch(f"/series/{sid}", json={"image_url": None})
    assert r_clear.status_code == 200
    assert r_clear.json()["image_url"] is None

    r_extra = client.patch(f"/series/{sid}", json={"unknown": "nope"})
    assert r_extra.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert r_extra.json()["detail"][0]["type"] == "extra_forbidden"


def test_only_four_core_statuses_are_allowed(client):
    for valid in ("Plan to Watch", "Watching", "Waiting", "Completed"):
        r = client.post("/series", json={**VALID_SERIES, "status": valid})
        assert r.status_code == status.HTTP_201_CREATED
        assert r.json()["status"] == valid

    # Verify PATCH transitions to and from Waiting (including New Season bump).
    sid = client.post("/series", json=VALID_SERIES).json()["id"]
    r_wait = client.patch(f"/series/{sid}", json={"status": "Waiting"})
    assert r_wait.status_code == 200
    assert r_wait.json()["status"] == "Waiting"
    assert r_wait.json()["season"] == 2
    assert r_wait.json()["episode"] == 4

    r_resume = client.patch(
        f"/series/{sid}", json={"status": "Watching", "season": 3, "episode": 1}
    )
    assert r_resume.status_code == 200
    assert r_resume.json()["status"] == "Watching"
    assert r_resume.json()["season"] == 3
    assert r_resume.json()["episode"] == 1

    # Verify Waiting items appear in list results cleanly.
    client.patch(f"/series/{sid}", json={"status": "Waiting"})
    listed = client.get("/series").json()
    assert any(item["id"] == sid and item["status"] == "Waiting" for item in listed)

    for invalid in ("On Hold", "Dropped", "Waiting for New Episodes", "Paused"):
        r_post = client.post("/series", json={**VALID_SERIES, "status": invalid})
        assert r_post.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        r_patch = client.patch(f"/series/{sid}", json={"status": invalid})
        assert r_patch.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_list_pagination_and_query_bounds(client):
    titles = ["Alpha", "Beta", "Gamma"]
    for title in titles:
        r = client.post("/series", json={**VALID_SERIES, "title": title})
        assert r.status_code == status.HTTP_201_CREATED

    page = client.get("/series", params={"offset": 1, "limit": 1})
    assert page.status_code == 200
    assert [item["title"] for item in page.json()] == ["Beta"]

    tail = client.get("/series", params={"offset": 2, "limit": 5})
    assert tail.status_code == 200
    assert [item["title"] for item in tail.json()] == ["Gamma"]

    empty = client.get("/series", params={"offset": 10})
    assert empty.status_code == 200
    assert empty.json() == []

    for bad_params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        r = client.get("/series", params=bad_params)
        assert r.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT, bad_params


def test_upper_bounds_and_whitespace_fields_are_422(client):
    bad_bodies = [
        {**VALID_SERIES, "title": "   "},
        {**VALID_SERIES, "genre": "   "},
        {**VALID_SERIES, "title": "x" * 201},
        {**VALID_SERIES, "genre": "x" * 101},
        {**VALID_SERIES, "season": 501},
        {**VALID_SERIES, "episode": 5001},
        {**VALID_SERIES, "notes": "x" * 2001},
    ]
    for body in bad_bodies:
        r = client.post("/series", json=body)
        assert r.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT, body


def test_patch_preserves_non_nullable_fields_and_allows_clearing_notes(client):
    sid = client.post("/series", json=VALID_SERIES).json()["id"]
    r = client.patch(
        f"/series/{sid}",
        json={
            "title": None,
            "genre": None,
            "season": None,
            "episode": None,
            "status": None,
            "notes": None,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["title"] == VALID_SERIES["title"]
    assert body["genre"] == VALID_SERIES["genre"]
    assert body["season"] == VALID_SERIES["season"]
    assert body["episode"] == VALID_SERIES["episode"]
    assert body["status"] == VALID_SERIES["status"]
    assert body["notes"] is None
