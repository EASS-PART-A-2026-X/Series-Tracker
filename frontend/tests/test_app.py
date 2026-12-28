"""AppTest runs streamlit_app.py in-process; respx fakes every backend call."""

import json

import httpx
import pytest
import respx
from streamlit.testing.v1 import AppTest

from api import BACKEND_URL as BASE

APP = "../streamlit_app.py"
TEST_TOKEN = "test-session-token"
TEST_USER = {"id": 1, "username": "paula"}


@pytest.fixture
def backend():
    with respx.mock(base_url=BASE, assert_all_called=False) as mock:
        yield mock


def make_authed_app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["auth_token"] = TEST_TOKEN
    at.session_state["auth_user"] = TEST_USER
    return at


def start_app(backend, items: list[dict]) -> AppTest:
    backend.get("/series").mock(return_value=httpx.Response(200, json=items))
    return make_authed_app().run()


def test_unauthenticated_shows_split_login_screen(backend):
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    button_keys = [b.key for b in at.button]
    button_labels = [b.label for b in at.button]
    assert "login-submit" in button_keys
    assert "forgot-password-btn" not in button_keys
    assert "Forgot password?" not in button_labels
    assert "switch-to-signup" in button_keys
    assert "open-add-modal" not in button_keys
    all_md = "\n".join(m.value for m in at.markdown)
    assert "auth-hero-panel" in all_md
    assert "auth-hero-img" in all_md
    assert "data:image/jpeg;base64," in all_md
    assert "Forgot password" not in all_md
    assert "At least 6 characters" not in all_md


def test_register_short_password_warns_and_shows_hint(backend):
    reg = backend.post("/auth/register").mock(return_value=httpx.Response(201))
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="switch-to-signup").click().run()
    all_md = "\n".join(m.value for m in at.markdown)
    assert "At least 6 characters" in all_md

    at.text_input(key="register-username").input("alice")
    at.text_input(key="register-password").input("12345")
    at.text_input(key="register-confirm").input("12345")
    at.button(key="register-submit").click().run()
    assert not at.exception
    assert len(reg.calls) == 0
    assert "at least 6 characters" in at.warning[0].value.lower()


def test_login_and_sign_out_flow(backend):
    login_route = backend.post("/auth/login").mock(
        return_value=httpx.Response(
            200, json={"token": "user-tok", "user": {"id": 1, "username": "paula"}}
        )
    )
    backend.get("/series").mock(return_value=httpx.Response(200, json=[]))
    logout_route = backend.post("/auth/logout").mock(return_value=httpx.Response(204))

    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="login-username").input("paula")
    at.text_input(key="login-password").input("secret-pass-99")
    at.button(key="login-submit").click().run()
    assert not at.exception
    assert json.loads(login_route.calls.last.request.content) == {
        "username": "paula",
        "password": "secret-pass-99",
    }
    assert at.session_state["auth_token"] == "user-tok"
    assert "Your list is empty" in "\n".join(m.value for m in at.markdown)
    assert len(at.info) == 0

    at.button(key="logout-btn").click().run()
    assert not at.exception
    assert len(logout_route.calls) == 1
    assert "auth_token" not in at.session_state
    all_md = "\n".join(m.value for m in at.markdown).lower()
    assert "signed out" in all_md


def test_register_mismatch_warns_without_calling_backend(backend):
    reg = backend.post("/auth/register").mock(return_value=httpx.Response(201))
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="switch-to-signup").click().run()
    at.text_input(key="register-username").input("alice")
    at.text_input(key="register-password").input("password123")
    at.text_input(key="register-confirm").input("different123")
    at.button(key="register-submit").click().run()
    assert not at.exception
    assert len(reg.calls) == 0
    assert "do not match" in at.warning[0].value


def test_register_success_enters_private_empty_watchlist(backend):
    reg = backend.post("/auth/register").mock(
        return_value=httpx.Response(
            201, json={"token": "alice-tok", "user": {"id": 2, "username": "alice"}}
        )
    )
    backend.get("/series").mock(return_value=httpx.Response(200, json=[]))
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="switch-to-signup").click().run()
    at.text_input(key="register-username").input("alice")
    at.text_input(key="register-password").input("password123")
    at.text_input(key="register-confirm").input("password123")
    at.button(key="register-submit").click().run()
    assert not at.exception
    assert len(reg.calls) == 1
    assert at.session_state["auth_token"] == "alice-tok"
    assert "Your list is empty" in "\n".join(m.value for m in at.markdown)
    assert len(at.info) == 0


def test_expired_session_401_redirects_to_login(backend):
    backend.get("/series").mock(
        return_value=httpx.Response(401, json={"detail": "Not authenticated"})
    )
    at = make_authed_app().run()
    assert not at.exception
    assert "auth_token" not in at.session_state
    all_md = "\n".join(m.value for m in at.markdown).lower()
    assert "session expired" in all_md
    assert "login-submit" in [b.key for b in at.button]


def test_empty_state(backend):
    at = start_app(backend, [])
    assert not at.exception
    all_md = "\n".join(m.value for m in at.markdown)
    assert "empty-state-card" in all_md
    assert "Your list is empty" in all_md
    assert "Add your first show to start tracking your progress." in all_md
    assert len(at.info) == 0


def test_backend_down_shows_next_step_not_traceback(backend):
    backend.get("/series").mock(side_effect=httpx.ConnectError("refused"))
    at = make_authed_app().run()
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
    assert post.calls.last.request.headers["Authorization"] == f"Bearer {TEST_TOKEN}"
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
        "image_url": "https://example.com/severance.jpg",
    }
    updated = {**existing, "episode": 5}
    patch = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json=updated)
    )
    at = start_app(backend, [existing])
    at.button(key="edit-btn-1").click().run()
    assert "edit-1-image-url" not in [t.key for t in at.text_input]
    at.number_input(key="edit-1-episode").set_value(5)
    at.button(key="save-1").click().run()
    assert not at.exception
    sent = json.loads(patch.calls.last.request.content)
    assert sent["episode"] == 5
    assert "image_url" not in sent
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
    assert "My Series" in all_md
    assert "Track Your TV Series Watch Progress." in all_md
    assert "@paula" in all_md
    assert "3 Total" in all_md
    assert "2 Watching" in all_md
    assert "1 Completed" in all_md
    assert "· 1 Series" not in all_md
    assert "· 2 Series" not in all_md
    assert "S01 &middot; E18" in all_md
    assert "S02 &middot; E08" in all_md
    assert "https://example.com/frieren.jpg" in all_md
    assert "poster-fallback-mark" in all_md
    assert list(at.selectbox(key="genre-filter").options) == [
        "Genre: All",
        "Genre: Anime",
        "Genre: Sci-Fi",
    ]
    assert len(at.segmented_control) == 0

    button_keys = [b.key for b in at.button]
    assert "open-ai-modal" in button_keys
    assert "inc-ep-1" in button_keys
    assert "inc-ep-2" in button_keys
    assert "inc-ep-3" not in button_keys
    assert "edit-btn-3" in button_keys
    assert "card-done-pill" in all_md


def test_global_sort_and_genre_filter(backend):
    items = [
        {
            "id": 1,
            "title": "Modern Family",
            "genre": "Comedy",
            "season": 11,
            "episode": 18,
            "status": "Completed",
            "notes": "",
        },
        {
            "id": 2,
            "title": "Arcane",
            "genre": "Fantasy",
            "season": 2,
            "episode": 9,
            "status": "Watching",
            "notes": "",
        },
        {
            "id": 3,
            "title": "Brooklyn Nine-Nine",
            "genre": "Comedy",
            "season": 5,
            "episode": 14,
            "status": "Watching",
            "notes": "",
        },
    ]
    at = start_app(backend, items)
    assert not at.exception
    assert len(at.segmented_control) == 0
    all_md = "\n".join(m.value for m in at.markdown)
    assert "Completed all episodes" in all_md
    assert "Last watched\\: Season 5\\, Episode 14" in all_md

    # Global A-Z sort mixes items across different genres continuously.
    at.selectbox(key="sort-order").select("Sort: Title (A–Z)").run()
    assert not at.exception
    md_az = "\n".join(m.value for m in at.markdown)
    assert (
        md_az.index("Arcane")
        < md_az.index("Brooklyn Nine")
        < md_az.index("Modern Family")
    )

    # Global progress sort puts highest season/episode first regardless of genre.
    at.selectbox(key="sort-order").select("Sort: Episode Progress").run()
    assert not at.exception
    md_ep = "\n".join(m.value for m in at.markdown)
    assert (
        md_ep.index("Modern Family")
        < md_ep.index("Brooklyn Nine")
        < md_ep.index("Arcane")
    )

    # Genre dropdown filters cleanly and combines with status pills.
    at.selectbox(key="genre-filter").select("Comedy").run()
    assert not at.exception
    keys = [b.key for b in at.button]
    assert "edit-btn-1" in keys
    assert "inc-ep-3" in keys
    assert "inc-ep-2" not in keys

    at.pills(key="status-filter").select("Watching").run()
    assert not at.exception
    keys = [b.key for b in at.button]
    assert "inc-ep-3" in keys
    assert "edit-btn-1" not in keys
    assert "inc-ep-2" not in keys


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
        "Waiting",
        "Completed",
        "Plan to Watch",
    ]

    at.pills(key="status-filter").select("Completed").run()
    keys = [b.key for b in at.button]
    assert "edit-btn-3" in keys
    assert "inc-ep-3" not in keys
    assert "inc-ep-1" not in keys
    assert "start-ep-2" not in keys

    at.pills(key="status-filter").select("All").run()
    at.text_input(key="search-query").input("puzzle").run()
    keys = [b.key for b in at.button]
    assert "edit-btn-3" in keys
    assert "inc-ep-1" not in keys
    assert "start-ep-2" not in keys

    at.text_input(key="search-query").input("no-match-xyz").run()
    all_md = "\n".join(m.value for m in at.markdown)
    assert "No matching series" in all_md
    assert "Try a different search or filter." in all_md
    assert len(at.info) == 0


def test_waiting_status_actions_and_completed_card_guards(backend):
    watching_item = {
        "id": 1,
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 10,
        "status": "Watching",
        "notes": "Apple TV+",
    }
    waiting_item = {**watching_item, "status": "Waiting"}
    resumed_item = {**watching_item, "status": "Watching", "season": 3, "episode": 1}
    completed_item = {
        "id": 2,
        "title": "Dark",
        "genre": "Sci-Fi",
        "season": 3,
        "episode": 8,
        "status": "Completed",
        "notes": "Best finale ever",
    }

    # 1. Move to Waiting from Watching hover action bar
    patch = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json=waiting_item)
    )
    at = start_app(backend, [watching_item, completed_item])
    assert not at.exception
    all_md = "\n".join(m.value for m in at.markdown)
    # Completed card always shows Completed all episodes and no +1 button
    assert "Completed all episodes" in all_md
    assert "title='Best finale ever'" in all_md
    assert "card-done-pill" in all_md
    assert "inc-ep-2" not in [b.key for b in at.button]

    at.button(key="wait-btn-1").click().run()
    assert not at.exception
    assert json.loads(patch.calls.last.request.content) == {"status": "Waiting"}
    assert at.success[0].value == "Moved Severance to Waiting."

    # 2. Waiting card shows Waiting for next season + New Season + Complete
    patch_resume = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json=resumed_item)
    )
    at = start_app(backend, [waiting_item])
    assert not at.exception
    all_md = "\n".join(m.value for m in at.markdown)
    assert "Waiting for next season" in all_md
    assert "S02 &middot; E10" in all_md
    assert "new-season-1" in [b.key for b in at.button]
    assert "complete-btn-1" in [b.key for b in at.button]
    assert "inc-ep-1" not in [b.key for b in at.button]

    at.button(key="new-season-1").click().run()
    assert not at.exception
    assert json.loads(patch_resume.calls.last.request.content) == {
        "status": "Watching",
        "season": 3,
        "episode": 1,
    }
    assert at.success[0].value == "Started Season 3 of Severance (S3E1)."

    # 3. Complete quick action on Waiting card
    patch_done = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json={**waiting_item, "status": "Completed"})
    )
    at = start_app(backend, [waiting_item])
    at.button(key="complete-btn-1").click().run()
    assert not at.exception
    assert json.loads(patch_done.calls.last.request.content) == {"status": "Completed"}
    assert at.success[0].value == "Marked Severance as Completed."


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


def test_plan_to_watch_hides_progress_and_start_transitions_to_watching(backend):
    planned = {
        "id": 1,
        "title": "Emily in Paris",
        "genre": "Comedy",
        "season": 4,
        "episode": 7,
        "status": "Plan to Watch",
        "notes": "",
    }
    started = {**planned, "status": "Watching", "season": 1, "episode": 1}
    patch = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json=started)
    )
    at = start_app(backend, [planned])
    assert not at.exception
    all_md = "\n".join(m.value for m in at.markdown)
    assert "Not started yet" in all_md
    assert "S04 &middot; E07" not in all_md
    assert "Last watched" not in all_md
    button_keys = [b.key for b in at.button]
    assert "start-ep-1" in button_keys
    assert "inc-ep-1" not in button_keys
    assert at.button(key="start-ep-1").label == "Start"

    at.button(key="start-ep-1").click().run()
    assert not at.exception
    assert json.loads(patch.calls.last.request.content) == {
        "status": "Watching",
        "season": 1,
        "episode": 1,
    }
    assert at.success[0].value == "Started watching Emily in Paris (S1E1)."


def test_dialogs_hide_progress_for_plan_to_watch_and_preserve_saved_values(backend):
    post = backend.post("/series").mock(
        return_value=httpx.Response(
            201,
            json={
                "id": 10,
                "title": "Andor",
                "genre": "Sci-Fi",
                "season": 1,
                "episode": 0,
                "status": "Plan to Watch",
                "notes": "",
                "image_url": None,
            },
        )
    )
    at = start_app(backend, [])
    at.button(key="open-add-modal").click().run()
    at.selectbox(key="add-status").select("Plan to Watch").run()
    assert not at.exception
    assert "add-season" not in [n.key for n in at.number_input]
    assert "add-episode" not in [n.key for n in at.number_input]
    at.text_input(key="add-title").input("Andor")
    at.text_input(key="add-genre").input("Sci-Fi")
    at.button(key="add-submit").click().run()
    assert not at.exception
    assert json.loads(post.calls.last.request.content) == {
        "title": "Andor",
        "genre": "Sci-Fi",
        "season": 1,
        "episode": 0,
        "status": "Plan to Watch",
        "notes": "",
    }

    existing = {
        "id": 1,
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 3,
        "episode": 6,
        "status": "Watching",
        "notes": "Paused mid-season",
        "image_url": None,
    }
    patch = backend.patch("/series/1").mock(
        return_value=httpx.Response(200, json={**existing, "status": "Plan to Watch"})
    )
    at = start_app(backend, [existing])
    at.button(key="edit-btn-1").click().run()
    at.selectbox(key="edit-1-status").select("Plan to Watch").run()
    assert not at.exception
    assert "edit-1-season" not in [n.key for n in at.number_input]
    assert "edit-1-episode" not in [n.key for n in at.number_input]
    at.button(key="save-1").click().run()
    assert not at.exception
    sent = json.loads(patch.calls.last.request.content)
    assert sent["status"] == "Plan to Watch"
    assert sent["season"] == 3
    assert sent["episode"] == 6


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

    at = make_authed_app().run()
    at.button(key="edit-btn-1").click().run()
    assert at.number_input(key="edit-1-episode").value == 4

    at.button(key="inc-ep-1").click().run()
    at.button(key="edit-btn-1").click().run()
    assert not at.exception
    assert len(get_route.calls) >= 4
    assert at.number_input(key="edit-1-episode").value == 5
