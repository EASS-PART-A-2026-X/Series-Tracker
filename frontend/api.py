"""Every HTTP call to the backend lives here. The UI never sees httpx."""

import os
from typing import Any, TypedDict

import httpx

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
TIMEOUT = httpx.Timeout(10.0, connect=2.0)
AI_TIMEOUT = httpx.Timeout(100.0, connect=2.0)
NOT_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.UnsupportedProtocol)


class Benefit(TypedDict):
    """One benefit as the backend returns it."""

    id: int
    title: str
    category: str
    min_age: int
    description: str


class BackendError(Exception):
    """Something went wrong; str(error) is a message you can show to a user."""


class BackendUnavailable(BackendError):
    """Nothing reached the backend (refused, DNS, connect timeout): safe to retry."""


class BackendNoAnswer(BackendError):
    """The request was sent but no full reply came back in time: outcome unknown."""


def _friendly(response: httpx.Response) -> str:
    match response.status_code:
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
            return "That benefit no longer exists. Reload the page."
        case 503:
            return "AI service is unavailable, try again in a minute."
        case 502:
            return "AI returned something unusable. Try rewording the benefit text."
        case code:
            return f"The backend failed ({code}). Check its logs."


def _request(method: str, path: str, **kwargs) -> httpx.Response:
    kwargs.setdefault("timeout", TIMEOUT)
    try:
        response = httpx.request(method, f"{BACKEND_URL}{path}", **kwargs)
    except NOT_SENT as exc:
        raise BackendUnavailable(
            f"Cannot reach the backend at {BACKEND_URL}. "
            "Start it (uv run fastapi dev in backend/) and reload the page."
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
    if response.is_error:
        raise BackendError(_friendly(response))
    return response


def _json(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError as exc:
        raise BackendError(
            f"The service at {BACKEND_URL} did not answer like the Benefits Box API. "
            "Check BACKEND_URL."
        ) from exc


def list_recipes() -> list[Benefit]:
    return _json(_request("GET", "/benefits", params={"limit": 100}))


def create_recipe(recipe: dict) -> Benefit:
    return _json(_request("POST", "/benefits", json=recipe))


def update_recipe(recipe_id: int, changes: dict) -> Benefit:
    return _json(_request("PATCH", f"/benefits/{recipe_id}", json=changes))


def delete_recipe(recipe_id: int) -> None:
    _request("DELETE", f"/benefits/{recipe_id}")


def create_from_text(text: str) -> Benefit:
    return _json(
        _request("POST", "/benefits/from-text", json={"text": text}, timeout=AI_TIMEOUT)
    )


# Domain-specific aliases
list_benefits = list_recipes
create_benefit = create_recipe
update_benefit = update_recipe
delete_benefit = delete_recipe
