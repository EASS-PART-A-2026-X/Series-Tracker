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
    assert not at.exception
    assert "No series yet" in at.info[0].value


def test_backend_down_shows_next_step_not_traceback(backend):
    backend.get("/series").mock(side_effect=httpx.ConnectError("refused"))
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert "Cannot reach the backend" in at.error[0].value
    assert "docker compose up" in at.error[0].value
    assert "reload the page" in at.error[0].value
    assert len(at.pills) == 0
    assert len(at.button) == 0


def test_validation_errors_are_shown_in_words(backend):
    msg = "String should have at least 1 character"
    detail = [{"loc": ["body", "genre"], "msg": msg}]
    reply = httpx.Response(422, json={"detail": detail})
    backend.post("/series").mock(return_value=reply)
    at = start_app(backend, [])
    at.button(key="open-add-modal").click().run()
    at.text_input(key="add-title").input("Severance")
    at.button(key="add-submit").click().run()
    assert not at.exception
    assert at.error[0].value == f"Please fix: genre: {msg}"


def test_lost_reply_after_a_write_says_outcome_unknown(backend):
    backend.post("/series").mock(side_effect=httpx.ReadTimeout("no reply"))
    at = start_app(backend, [])
    at.button(key="open-add-modal").click().run()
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
        return_value=httpx.Response(201, json={"id": 4, **body, "image_url": None})
    )
    at = start_app(backend, [])
    at.button(key="open-add-modal").click().run()
    at.text_input(key="add-title").input("Severance")
    at.text_input(key="add-genre").input("Sci-Fi")
    at.button(key="add-submit").click().run()
    assert not at.exception
    assert json.loads(post.calls.last.request.content) == body
    assert at.success[0].value == "Added Severance."


def test_add_with_image_url_sends_image_url(backend):
    url = "https://example.com/severance.jpg"
    body = {
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 8,
        "status": "Watching",
        "notes": "Great episode",
        "image_url": url,
    }
    post = backend.post("/series").mock(
        return_value=httpx.Response(201, json={"id": 5, **body})
    )
    at = start_app(backend, [])
    at.button(key="open-add-modal").click().run()
    at.text_input(key="add-title").input("Severance")
    at.text_input(key="add-genre").input("Sci-Fi")
    at.number_input(key="add-season").set_value(2)
    at.number_input(key="add-episode").set_value(8)
    at.text_input(key="add-image-url").input(url)
    at.text_area(key="add-notes").input("Great episode")
    at.button(key="add-submit").click().run()
    assert not at.exception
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
        "image_url": None,
    }
    updated = {**existing, "episode": 5}
    patch = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json=updated)
    )
    at = start_app(backend, [existing])
    at.button(key="edit-btn-1").click().run()
    at.number_input(key="edit-1-episode").set_value(5)
    at.button(key="save-1").click().run()
    assert not at.exception
    assert json.loads(patch.calls.last.request.content)["episode"] == 5
    assert at.success[0].value == "Saved Severance."


def test_delete_from_card(backend):
    existing = {
        "id": 1,
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 4,
        "status": "Watching",
        "notes": "Apple TV+",
        "image_url": None,
    }
    delete = backend.delete("/series/1").mock(return_value=httpx.Response(204))
    at = start_app(backend, [existing])
    at.button(key="delete-btn-1").click().run()
    assert not at.exception
    assert len(delete.calls) == 1
    assert at.success[0].value == "Deleted Severance."


def test_header_stats_genre_rows_and_poster_fallback(backend):
    items = [
        {
            "id": 1,
            "title": "Frieren: Beyond Journey's End",
            "genre": "Anime",
            "season": 1,
            "episode": 18,
            "status": "Watching",
            "notes": "First-class mage exam arc is paced so well.",
            "image_url": "https://example.com/frieren.jpg",
        },
        {
            "id": 2,
            "title": "Severance",
            "genre": "Sci-Fi",
            "season": 2,
            "episode": 8,
            "status": "Watching",
            "notes": "Lumon floor theories getting wild.",
            "image_url": None,
        },
        {
            "id": 3,
            "title": "Dark",
            "genre": "Sci-Fi",
            "season": 3,
            "episode": 8,
            "status": "Completed",
            "notes": "Tightest time-travel puzzle box.",
        },
    ]
    at = start_app(backend, items)
    assert not at.exception
    all_md = "\n".join(m.value for m in at.markdown)
    assert "Track your TV series watch progress." in all_md
    assert "3 Total" in all_md
    assert "2 Watching" in all_md
    assert "1 Completed" in all_md
    assert "Anime" in all_md and "· 1 series" in all_md
    assert "Sci\\-Fi" in all_md and "· 2 series" in all_md
    assert "S01 &middot; E18" in all_md
    assert "S02 &middot; E08" in all_md
    assert "https://example.com/frieren.jpg" in all_md
    assert "poster-fallback-mark" in all_md

    button_keys = [b.key for b in at.button]
    assert "inc-ep-1" in button_keys
    assert "inc-ep-2" in button_keys
    assert "inc-ep-3" in button_keys


def test_status_filter_pills_and_search(backend):
    items = [
        {
            "id": 1,
            "title": "Severance",
            "genre": "Sci-Fi",
            "season": 2,
            "episode": 8,
            "status": "Watching",
            "notes": "Lumon floor theories",
        },
        {
            "id": 2,
            "title": "The Bear",
            "genre": "Drama",
            "season": 3,
            "episode": 4,
            "status": "Plan to Watch",
            "notes": "Saving season 3 for the weekend",
        },
        {
            "id": 3,
            "title": "Dark",
            "genre": "Sci-Fi",
            "season": 3,
            "episode": 8,
            "status": "Completed",
            "notes": "Time-travel puzzle box",
        },
    ]
    at = start_app(backend, items)
    assert not at.exception
    assert "On Hold" not in at.pills(key="status-filter").options
    assert list(at.pills(key="status-filter").options) == [
        "All",
        "Watching",
        "Completed",
        "Plan to Watch",
    ]

    at.pills(key="status-filter").select("Completed").run()
    keys = [b.key for b in at.button]
    assert "inc-ep-3" in keys
    assert "inc-ep-1" not in keys
    assert "inc-ep-2" not in keys

    at.pills(key="status-filter").select("All").run()
    at.text_input(key="search-query").input("puzzle").run()
    keys = [b.key for b in at.button]
    assert "inc-ep-3" in keys
    assert "inc-ep-1" not in keys
    assert "inc-ep-2" not in keys

    at.text_input(key="search-query").input("no-match-xyz").run()
    assert "No series match" in at.info[0].value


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


def test_xss_payloads_are_escaped_and_bad_image_url_blocked(backend):
    items = [
        {
            "id": 1,
            "title": "<script>alert('t')</script>",
            "genre": "<img src=x onerror=alert(1)>",
            "season": 1,
            "episode": 1,
            "status": "<script>alert('s')</script>",
            "notes": "<b onmouseover=alert(1)>note</b>",
            "image_url": "javascript:alert(1)",
        }
    ]
    at = start_app(backend, items)
    assert not at.exception
    all_md = "\n".join(m.value for m in at.markdown)
    assert "<script>" not in all_md
    assert "onerror=alert" not in all_md
    assert "javascript:alert" not in all_md
    assert "&lt;\\script\\&gt;" in all_md or "&lt;" in all_md
    assert "poster-fallback-mark" in all_md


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
    at.button(key="open-ai-modal").click().run()
    at.text_area(key="paste-text").input(PASTE)
    at.button(key="paste-submit").click().run()
    assert not at.exception
    assert len(post.calls) == 1
    assert json.loads(post.calls.last.request.content) == {"text": PASTE}
    assert at.success[0].value == "Added Severance from your text."


@pytest.mark.parametrize("status", [503, 502])
def test_paste_shows_ai_errors(backend, status):
    reply = httpx.Response(status, json={"detail": "fixed text from the backend"})
    post = backend.post("/series/from-text").mock(return_value=reply)
    at = start_app(backend, [])
    at.button(key="open-ai-modal").click().run()
    at.text_area(key="paste-text").input(PASTE)
    at.button(key="paste-submit").click().run()
    assert not at.exception
    assert len(post.calls) == 1
    assert at.error[0].value == AI_ERRORS[status]
    assert at.text_area(key="paste-text").value == PASTE


def test_paste_blank_text_warns_without_calling_backend(backend):
    post = backend.post("/series/from-text").mock(return_value=httpx.Response(201))
    at = start_app(backend, [])
    at.button(key="open-ai-modal").click().run()
    at.text_area(key="paste-text").input("   ")
    at.button(key="paste-submit").click().run()
    assert not at.exception
    assert len(post.calls) == 0
    assert "Paste some series text" in at.warning[0].value


def test_poster_alt_text_is_not_backslash_escaped(backend):
    item = {
        "id": 1,
        "title": "Brooklyn Nine-Nine",
        "genre": "Comedy",
        "season": 5,
        "episode": 14,
        "status": "Watching",
        "notes": "Heist!",
        "image_url": "https://example.com/b99.jpg",
    }
    at = start_app(backend, [item])
    assert not at.exception
    all_md = "\n".join(m.value for m in at.markdown)
    assert "alt='Brooklyn Nine-Nine'" in all_md
    assert "Nine\\-Nine'" not in all_md


def test_edit_modal_loads_fresh_episode_after_increment(backend):
    initial = {
        "id": 1,
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 4,
        "status": "Watching",
        "notes": "Apple TV+",
        "image_url": None,
    }
    incremented = {**initial, "episode": 5}
    get_route = backend.get("/series").mock(
        side_effect=[
            httpx.Response(200, json=[initial]),
            httpx.Response(200, json=[initial]),
            httpx.Response(200, json=[initial]),
            httpx.Response(200, json=[incremented]),
            httpx.Response(200, json=[incremented]),
        ]
    )
    backend.patch("/series/1").mock(return_value=httpx.Response(200, json=incremented))

    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="edit-btn-1").click().run()
    assert at.number_input(key="edit-1-episode").value == 4

    at.button(key="inc-ep-1").click().run()
    at.button(key="edit-btn-1").click().run()
    assert not at.exception
    assert len(get_route.calls) >= 4
    assert at.number_input(key="edit-1-episode").value == 5
