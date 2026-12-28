"""Authentication, session revocation, password hashing, and multi-user isolation tests."""

from datetime import timedelta

from fastapi import status
from sqlmodel import select

from app.auth import hash_token, utcnow
from app.models import User, UserSession


def test_protected_routes_require_bearer_token(anon_client):
    endpoints = [
        ("GET", "/auth/me", None),
        ("POST", "/auth/logout", None),
        ("GET", "/series", None),
        ("POST", "/series", {"title": "Dark", "genre": "Sci-Fi"}),
        ("GET", "/series/1", None),
        ("PATCH", "/series/1", {"episode": 2}),
        ("DELETE", "/series/1", None),
        ("POST", "/series/from-text", {"text": "Watching Dark S1E1"}),
    ]
    for method, path, body in endpoints:
        r = anon_client.request(method, path, json=body)
        assert r.status_code == status.HTTP_401_UNAUTHORIZED, (method, path)
        r_bad = anon_client.request(
            method, path, json=body, headers={"Authorization": "Bearer bogus-token"}
        )
        assert r_bad.status_code == status.HTTP_401_UNAUTHORIZED, (method, path)


def test_register_hashes_password_and_starts_empty(anon_client, session):
    r = anon_client.post(
        "/auth/register", json={"username": "  Paula_K  ", "password": "MyPassword123"}
    )
    assert r.status_code == status.HTTP_201_CREATED
    body = r.json()
    assert body["user"]["username"] == "paula_k"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]
    token = body["token"]
    assert len(token) >= 32

    db_user = session.exec(select(User).where(User.username == "paula_k")).one()
    assert db_user.password_hash.startswith("scrypt$")
    assert "MyPassword123" not in db_user.password_hash

    db_session = session.exec(
        select(UserSession).where(UserSession.user_id == db_user.id)
    ).one()
    assert db_session.token_hash == hash_token(token)
    assert db_session.token_hash != token

    headers = {"Authorization": f"Bearer {token}"}
    assert anon_client.get("/auth/me", headers=headers).json() == body["user"]
    assert anon_client.get("/series", headers=headers).json() == []


def test_register_duplicate_username_is_409(anon_client):
    r1 = anon_client.post(
        "/auth/register", json={"username": "alice", "password": "password123"}
    )
    assert r1.status_code == status.HTTP_201_CREATED
    r2 = anon_client.post(
        "/auth/register", json={"username": "ALICE", "password": "otherpassword"}
    )
    assert r2.status_code == status.HTTP_409_CONFLICT
    assert r2.json() == {"detail": "Username is already taken"}


def test_register_validation_errors_are_422(anon_client):
    bad_bodies = [
        {"username": "ab", "password": "password123"},  # username too short
        {"username": "bad user!", "password": "password123"},  # invalid chars
        {"username": "alice", "password": "123"},  # password too short
        {"username": "alice", "password": "password123", "extra": "nope"},
    ]
    for body in bad_bodies:
        r = anon_client.post("/auth/register", json=body)
        assert r.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT, body


def test_login_success_and_wrong_credentials_401(anon_client):
    anon_client.post(
        "/auth/register", json={"username": "bob", "password": "correct-horse"}
    )

    ok = anon_client.post(
        "/auth/login", json={"username": "BOB", "password": "correct-horse"}
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["username"] == "bob"

    wrong_pw = anon_client.post(
        "/auth/login", json={"username": "bob", "password": "wrong-password"}
    )
    unknown = anon_client.post(
        "/auth/login", json={"username": "nobody", "password": "wrong-password"}
    )
    assert wrong_pw.status_code == status.HTTP_401_UNAUTHORIZED
    assert unknown.status_code == status.HTTP_401_UNAUTHORIZED
    assert (
        wrong_pw.json() == unknown.json() == {"detail": "Invalid username or password"}
    )


def test_logout_revokes_token_immediately(anon_client):
    reg = anon_client.post(
        "/auth/register", json={"username": "carol", "password": "password123"}
    )
    headers = {"Authorization": f"Bearer {reg.json()['token']}"}
    assert anon_client.get("/auth/me", headers=headers).status_code == 200

    out = anon_client.post("/auth/logout", headers=headers)
    assert out.status_code == status.HTTP_204_NO_CONTENT
    assert anon_client.get("/auth/me", headers=headers).status_code == 401
    assert anon_client.get("/series", headers=headers).status_code == 401


def test_expired_session_is_rejected(anon_client, session):
    reg = anon_client.post(
        "/auth/register", json={"username": "dave", "password": "password123"}
    )
    token = reg.json()["token"]
    row = session.exec(
        select(UserSession).where(UserSession.token_hash == hash_token(token))
    ).one()
    row.expires_at = utcnow() - timedelta(minutes=1)
    session.add(row)
    session.commit()

    r = anon_client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == status.HTTP_401_UNAUTHORIZED


def test_users_cannot_see_or_modify_other_users_series(anon_client):
    a_token = anon_client.post(
        "/auth/register", json={"username": "user_a", "password": "password123"}
    ).json()["token"]
    b_token = anon_client.post(
        "/auth/register", json={"username": "user_b", "password": "password123"}
    ).json()["token"]

    a_headers = {"Authorization": f"Bearer {a_token}"}
    b_headers = {"Authorization": f"Bearer {b_token}"}

    created = anon_client.post(
        "/series",
        headers=a_headers,
        json={"title": "Severance", "genre": "Sci-Fi", "season": 2, "episode": 4},
    )
    assert created.status_code == 201
    sid = created.json()["id"]

    # User A sees their series; User B has an isolated empty watchlist.
    assert [
        s["title"] for s in anon_client.get("/series", headers=a_headers).json()
    ] == ["Severance"]
    assert anon_client.get("/series", headers=b_headers).json() == []

    # User B gets 404 (never leaking existence) on direct GET/PATCH/DELETE.
    assert anon_client.get(f"/series/{sid}", headers=b_headers).status_code == 404
    assert (
        anon_client.patch(
            f"/series/{sid}", headers=b_headers, json={"episode": 99}
        ).status_code
        == 404
    )
    assert anon_client.delete(f"/series/{sid}", headers=b_headers).status_code == 404

    # User A's record remains untouched.
    assert anon_client.get(f"/series/{sid}", headers=a_headers).json()["episode"] == 4
