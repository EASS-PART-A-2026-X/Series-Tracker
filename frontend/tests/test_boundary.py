"""Direct HTTP boundary tests for frontend/api.py (without Streamlit AppTest)."""

import httpx
import pytest
import respx

import api


@pytest.fixture
def backend():
    with respx.mock(base_url=api.BACKEND_URL, assert_all_called=False) as mock:
        yield mock


def test_list_series_paginates_until_short_page(backend):
    page1 = [
        {
            "id": i,
            "title": f"Show {i}",
            "genre": "Drama",
            "season": 1,
            "episode": 1,
            "status": "Watching",
            "notes": None,
        }
        for i in range(1, api.PAGE_SIZE + 1)
    ]
    page2 = [
        {
            "id": api.PAGE_SIZE + 1,
            "title": "Show 101",
            "genre": "Drama",
            "season": 1,
            "episode": 1,
            "status": "Watching",
            "notes": None,
        }
    ]
    route = backend.get("/series").mock(
        side_effect=[httpx.Response(200, json=page1), httpx.Response(200, json=page2)]
    )
    items = api.list_series()
    assert len(items) == api.PAGE_SIZE + 1
    assert items[-1]["title"] == "Show 101"
    assert len(route.calls) == 2
    assert route.calls[1].request.url.params["offset"] == str(api.PAGE_SIZE)


def test_connect_error_raises_backend_unavailable(backend):
    backend.get("/series").mock(side_effect=httpx.ConnectError("refused"))
    with pytest.raises(api.BackendUnavailable, match="Cannot reach the backend"):
        api.list_series()


def test_read_timeout_distinguishes_get_from_write(backend):
    backend.get("/series").mock(side_effect=httpx.ReadTimeout("slow"))
    with pytest.raises(api.BackendNoAnswer, match="took too long"):
        api.list_series()

    backend.post("/series").mock(side_effect=httpx.ReadTimeout("lost reply"))
    with pytest.raises(api.BackendNoAnswer, match="may have been saved"):
        api.create_series({"title": "Dark", "genre": "Sci-Fi"})


@pytest.mark.parametrize(
    ("status_code", "payload", "expected"),
    [
        (
            422,
            {"detail": [{"loc": ["body", "title"], "msg": "Field required"}]},
            "Please fix: title: Field required",
        ),
        (422, {"detail": "Invalid request"}, "Please fix: Invalid request"),
        (404, {"detail": "Series not found"}, "no longer exists"),
        (502, {"detail": "bad ai"}, "unusable"),
        (503, {"detail": "ai down"}, "AI service is unavailable"),
        (500, {"detail": "boom"}, r"The backend failed \(500\)"),
    ],
)
def test_http_errors_map_to_friendly_messages(backend, status_code, payload, expected):
    backend.post("/series").mock(return_value=httpx.Response(status_code, json=payload))
    with pytest.raises(api.BackendError, match=expected):
        api.create_series({"title": "Dark", "genre": "Sci-Fi"})


def test_non_json_reply_raises_clear_error(backend):
    backend.get("/series").mock(
        return_value=httpx.Response(200, text="<html>hi</html>")
    )
    with pytest.raises(api.BackendError, match="Check BACKEND_URL"):
        api.list_series()
