"""AppTest runs streamlit_app.py in-process; respx fakes every backend call."""

import json

import httpx
import pytest
import respx
from streamlit.testing.v1 import AppTest

from api import BACKEND_URL as BASE

APP = "../streamlit_app.py"


@pytest.fixture
def backend():
    with respx.mock(base_url=BASE, assert_all_called=False) as mock:
        yield mock


def start_app(backend, items: list[dict]) -> AppTest:
    backend.get("/series").mock(return_value=httpx.Response(200, json=items))
    return AppTest.from_file(APP, default_timeout=30).run()


def test_empty_state(backend):
    at = start_app(backend, [])
    assert "No series yet" in at.info[0].value


def test_backend_down_shows_next_step_not_traceback(backend):
    backend.get("/series").mock(side_effect=httpx.ConnectError("refused"))
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert "Cannot reach the backend" in at.error[0].value
    assert "docker compose up" in at.error[0].value
    assert "reload the page" in at.error[0].value
    assert len(at.tabs) == 0


def test_validation_errors_are_shown_in_words(backend):
    msg = "String should have at least 1 character"
    detail = [{"loc": ["body", "genre"], "msg": msg}]
    reply = httpx.Response(422, json={"detail": detail})
    backend.post("/series").mock(return_value=reply)
    at = start_app(backend, [])
    at.text_input(key="add-title").input("Severance")
    at.button(key="add-submit").click().run()
    assert not at.exception
    assert at.error[0].value == f"Please fix: genre: {msg}"


def test_lost_reply_after_a_write_says_outcome_unknown(backend):
    backend.post("/series").mock(side_effect=httpx.ReadTimeout("no reply"))
    at = start_app(backend, [])
    at.text_input(key="add-title").input("Severance")
    at.button(key="add-submit").click().run()
    assert not at.exception
    assert "may have been saved" in at.error[0].value


def test_add_sends_exact_json(backend):
    body = {
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 1,
        "episode": 0,
        "status": "Watching",
        "notes": "",
    }
    post = backend.post("/series").mock(
        return_value=httpx.Response(201, json={"id": 4, **body})
    )
    at = start_app(backend, [])
    at.text_input(key="add-title").input("Severance")
    at.text_input(key="add-genre").input("Sci-Fi")
    at.button(key="add-submit").click().run()
    assert json.loads(post.calls.last.request.content) == body
    assert at.success[0].value == "Added Severance."


def test_edit_sends_patch_and_updates_notice(backend):
    existing = {
        "id": 1,
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 4,
        "status": "Watching",
        "notes": "Stopped after episode 4.",
    }
    updated = {**existing, "episode": 5}
    patch = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json=updated)
    )
    at = start_app(backend, [existing])
    at.number_input(key="edit-1-episode").set_value(5)
    at.button(key="save-1").click().run()
    assert json.loads(patch.calls.last.request.content)["episode"] == 5
    assert at.success[0].value == "Saved Severance."


def test_active_watchlist_and_completed_archive(backend):
    items = [
        {
            "id": 1,
            "title": "Severance",
            "genre": "Sci-Fi",
            "season": 2,
            "episode": 4,
            "status": "Watching",
            "notes": "Apple TV+",
        },
        {
            "id": 2,
            "title": "Solo Leveling",
            "genre": "Anime",
            "season": 2,
            "episode": 8,
            "status": "Waiting for New Episodes",
            "notes": "Airs Saturdays",
        },
        {
            "id": 3,
            "title": "Chernobyl",
            "genre": "Drama",
            "season": 1,
            "episode": 5,
            "status": "Completed",
            "notes": "Miniseries",
        },
    ]
    at = start_app(backend, items)
    assert not at.exception
    expander_labels = [e.label for e in at.expander]
    assert any("Severance" in lbl for lbl in expander_labels)
    assert any("Solo Leveling" in lbl for lbl in expander_labels)
    assert "Completed Archive (1)" in expander_labels
    assert not any("Chernobyl" in lbl for lbl in expander_labels)

    button_keys = [b.key for b in at.button]
    assert "inc-ep-1" in button_keys
    assert "inc-ep-2" in button_keys
    assert "inc-ep-3" not in button_keys


def test_only_completed_shows_empty_active_notice(backend):
    items = [
        {
            "id": 3,
            "title": "Chernobyl",
            "genre": "Drama",
            "season": 1,
            "episode": 5,
            "status": "Completed",
            "notes": "Miniseries",
        }
    ]
    at = start_app(backend, items)
    assert not at.exception
    assert "No active series right now" in at.info[0].value
    assert [e.label for e in at.expander] == ["Completed Archive (1)"]


def test_quick_increment_episode_button(backend):
    existing = {
        "id": 1,
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 4,
        "status": "Watching",
        "notes": "Stopped after episode 4.",
    }
    updated = {**existing, "episode": 5}
    patch = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json=updated)
    )
    at = start_app(backend, [existing])
    at.button(key="inc-ep-1").click().run()
    assert not at.exception
    assert json.loads(patch.calls.last.request.content) == {"episode": 5}
    assert at.success[0].value == "Updated Severance to S2E5."


PASTE = "Watching Severance season 2 episode 4 on Apple TV+, airs Fridays."
AI_ERRORS = {
    503: "AI service is unavailable, try again in a minute.",
    502: "AI returned something unusable. Try rewording the series text.",
}


def test_paste_success(backend):
    saved = {
        "id": 4,
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 4,
        "status": "Watching",
        "notes": "Watching on Apple TV+; airs Fridays.",
    }
    post = backend.post("/series/from-text").mock(
        return_value=httpx.Response(201, json=saved)
    )
    at = start_app(backend, [])
    at.session_state["series-tabs"] = "Paste a series"
    at.run()
    at.text_area(key="paste-text").input(PASTE)
    at.button(key="paste-submit").click().run()
    assert json.loads(post.calls.last.request.content) == {"text": PASTE}
    assert at.success[0].value == "Added Severance from your text."


@pytest.mark.parametrize("status", [503, 502])
def test_paste_shows_ai_errors(backend, status):
    reply = httpx.Response(status, json={"detail": "fixed text from the backend"})
    backend.post("/series/from-text").mock(return_value=reply)
    at = start_app(backend, [])
    at.session_state["series-tabs"] = "Paste a series"
    at.run()
    at.text_area(key="paste-text").input(PASTE)
    at.button(key="paste-submit").click().run()
    assert not at.exception
    assert at.error[0].value == AI_ERRORS[status]
    assert at.session_state["series-tabs"] == "Paste a series"
    assert at.text_area(key="paste-text").value == PASTE
