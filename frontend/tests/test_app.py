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
    backend.get("/benefits").mock(return_value=httpx.Response(200, json=items))
    return AppTest.from_file(APP, default_timeout=30).run()


def test_empty_state(backend):
    at = start_app(backend, [])
    assert "No benefits yet" in at.info[0].value


def test_backend_down_shows_next_step_not_traceback(backend):
    backend.get("/benefits").mock(side_effect=httpx.ConnectError("refused"))
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert "Cannot reach the backend" in at.error[0].value
    assert "reload the page" in at.error[0].value
    assert len(at.tabs) == 0


def test_validation_errors_are_shown_in_words(backend):
    msg = "String should have at least 1 character"
    detail = [{"loc": ["body", "title"], "msg": msg}]
    reply = httpx.Response(422, json={"detail": detail})
    backend.post("/benefits").mock(return_value=reply)
    at = start_app(backend, [])
    at.text_input(key="add-title").input("Student discount")
    at.button(key="add-submit").click().run()
    assert not at.exception
    assert at.error[0].value == f"Please fix: title: {msg}"


def test_lost_reply_after_a_write_says_outcome_unknown(backend):
    backend.post("/benefits").mock(side_effect=httpx.ReadTimeout("no reply"))
    at = start_app(backend, [])
    at.text_input(key="add-title").input("Student discount")
    at.button(key="add-submit").click().run()
    assert not at.exception
    assert "may have been saved" in at.error[0].value


def test_add_sends_exact_json(backend):
    body = {
        "title": "Free transit",
        "category": "Transport",
        "min_age": 0,
        "description": "",
    }
    post = backend.post("/benefits").mock(
        return_value=httpx.Response(201, json={"id": 4, **body})
    )
    at = start_app(backend, [])
    at.text_input(key="add-title").input("Free transit")
    at.text_input(key="add-category").input("Transport")
    at.button(key="add-submit").click().run()
    assert json.loads(post.calls.last.request.content) == body
    assert at.success[0].value == "Added Free transit."


PASTE = "Student transit discount for 18+."
AI_ERRORS = {
    503: "AI service is unavailable, try again in a minute.",
    502: "AI returned something unusable. Try rewording the benefit text.",
}


def test_paste_success(backend):
    saved = {
        "id": 4,
        "title": "Student Transit Pass",
        "category": "Transport",
        "min_age": 18,
        "description": "Discounted public transit pass for eligible students.",
    }
    post = backend.post("/benefits/from-text").mock(
        return_value=httpx.Response(201, json=saved)
    )
    at = start_app(backend, [])
    at.session_state["benefit-tabs"] = "Paste a benefit"
    at.run()
    at.text_area(key="paste-text").input(PASTE)
    at.button(key="paste-submit").click().run()
    assert json.loads(post.calls.last.request.content) == {"text": PASTE}
    assert at.success[0].value == "Added Student Transit Pass from your text."


@pytest.mark.parametrize("status", [503, 502])
def test_paste_shows_ai_errors(backend, status):
    reply = httpx.Response(status, json={"detail": "fixed text from the backend"})
    backend.post("/benefits/from-text").mock(return_value=reply)
    at = start_app(backend, [])
    at.session_state["benefit-tabs"] = "Paste a benefit"
    at.run()
    at.text_area(key="paste-text").input(PASTE)
    at.button(key="paste-submit").click().run()
    assert not at.exception
    assert at.error[0].value == AI_ERRORS[status]
    assert at.session_state["benefit-tabs"] == "Paste a benefit"
    assert at.text_area(key="paste-text").value == PASTE
