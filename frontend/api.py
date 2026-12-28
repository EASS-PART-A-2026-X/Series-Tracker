"""Every HTTP call to the backend lives here. The UI never sees httpx."""

import os
from typing import Any, NotRequired, TypedDict

import httpx

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
TIMEOUT = httpx.Timeout(10.0, connect=2.0)
AI_TIMEOUT = httpx.Timeout(100.0, connect=2.0)
NOT_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.UnsupportedProtocol)
PAGE_SIZE = 100
MAX_PAGES = 20

_HTTP_CLIENT = httpx.Client()


class User(TypedDict):
    """Signed-in user returned by /auth/* endpoints."""

    id: int
    username: str


class AuthResult(TypedDict):
    """Response body from POST /auth/register and POST /auth/login."""

    token: str
    user: User


class Series(TypedDict):
    """One series as the backend returns it."""

    id: int
    title: str
    genre: str
    season: int
    episode: int
    status: str
    notes: str | None
    image_url: NotRequired[str | None]


class BackendError(Exception):
    """Something went wrong; str(error) is a message you can show to a user."""


class UnauthorizedError(BackendError):
    """Credentials rejected or session token expired/revoked (HTTP 401)."""


class BackendUnavailable(BackendError):
    """Nothing reached the backend (refused, DNS, connect timeout): safe to retry."""


class BackendNoAnswer(BackendError):
    """The request was sent but no full reply came back in time: outcome unknown."""


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _detail_text(response: httpx.Response) -> str | None:
    try:
        detail = response.json().get("detail")
    except ValueError, KeyError, AttributeError:
        return None
    return detail if isinstance(detail, str) and detail.strip() else None


def _friendly(response: httpx.Response) -> str:
    match response.status_code:
        case 401:
            return (
                _detail_text(response) or "Your session expired. Please sign in again."
            )
        case 409:
            return _detail_text(response) or "That username is already taken."
        case 422:
            try:
                detail = response.json().get("detail", "")
            except ValueError, KeyError, AttributeError:
                detail = response.text
            if isinstance(detail, list):
                problems = [
                    f"{err['loc'][-1]}: {err['msg']}"
                    if isinstance(err, dict) and "loc" in err and "msg" in err
                    else str(err)
                    for err in detail
                ]
                return "Please fix: " + "; ".join(problems)
            return f"Please fix: {detail}"
        case 404:
            return "That series no longer exists. Reload the page."
        case 503:
            return "AI service is unavailable, try again in a minute."
        case 502:
            return "AI returned something unusable. Try rewording the series text."
        case code:
            return f"The backend failed ({code}). Check its logs."


def _request(method: str, path: str, **kwargs) -> httpx.Response:
    kwargs.setdefault("timeout", TIMEOUT)
    try:
        response = _HTTP_CLIENT.request(method, f"{BACKEND_URL}{path}", **kwargs)
    except NOT_SENT as exc:
        raise BackendUnavailable(
            f"Cannot reach the backend at {BACKEND_URL}. "
            "Start it (docker compose up) and reload the page."
        ) from exc
    except httpx.TransportError as exc:
        if method == "GET":
            raise BackendNoAnswer(
                "The backend took too long to answer. Reload the page to try again."
            ) from exc
        raise BackendNoAnswer(
            "The backend did not answer in time. Your change may have been saved. "
            "Reload the page and check before trying again."
        ) from exc
    if response.status_code == 401:
        raise UnauthorizedError(_friendly(response))
    if response.is_error:
        raise BackendError(_friendly(response))
    return response


def _json(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError as exc:
        raise BackendError(
            f"The service at {BACKEND_URL} did not answer like the Series Tracker API. "
            "Check BACKEND_URL."
        ) from exc


def register(username: str, password: str) -> AuthResult:
    return _json(
        _request(
            "POST",
            "/auth/register",
            json={"username": username, "password": password},
        )
    )


def login(username: str, password: str) -> AuthResult:
    return _json(
        _request(
            "POST",
            "/auth/login",
            json={"username": username, "password": password},
        )
    )


def logout(token: str) -> None:
    _request("POST", "/auth/logout", headers=_auth_headers(token))


def list_series(token: str) -> list[Series]:
    """Fetch all series pages for the signed-in user up to a bounded safety cap."""
    items: list[Series] = []
    headers = _auth_headers(token)
    for page_idx in range(MAX_PAGES):
        offset = page_idx * PAGE_SIZE
        params = (
            {"limit": PAGE_SIZE}
            if offset == 0
            else {"limit": PAGE_SIZE, "offset": offset}
        )
        batch = _json(_request("GET", "/series", params=params, headers=headers))
        if not isinstance(batch, list):
            raise BackendError(
                f"The service at {BACKEND_URL} did not answer like the Series Tracker API. "
                "Check BACKEND_URL."
            )
        items.extend(batch)
        if len(batch) < PAGE_SIZE:
            break
    return items


def create_series(series: dict, token: str) -> Series:
    return _json(_request("POST", "/series", json=series, headers=_auth_headers(token)))


def update_series(series_id: int, changes: dict, token: str) -> Series:
    return _json(
        _request(
            "PATCH",
            f"/series/{series_id}",
            json=changes,
            headers=_auth_headers(token),
        )
    )


def delete_series(series_id: int, token: str) -> None:
    _request("DELETE", f"/series/{series_id}", headers=_auth_headers(token))


def create_from_text(text: str, token: str) -> Series:
    return _json(
        _request(
            "POST",
            "/series/from-text",
            json={"text": text},
            headers=_auth_headers(token),
            timeout=AI_TIMEOUT,
        )
    )
