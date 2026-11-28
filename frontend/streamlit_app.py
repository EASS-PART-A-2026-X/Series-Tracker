"""Frontend for Benefits App using Streamlit."""

import string

import httpx
import streamlit as st

import api

st.set_page_config(page_title="Benefits Box")
st.title("Benefits Box")

MARKDOWN_ESCAPES = str.maketrans({c: "\\" + c for c in string.punctuation})


def plain(text: str) -> str:
    """Escape Markdown so user or model text is shown, not interpreted."""
    return text.translate(MARKDOWN_ESCAPES)


def notify(message: str) -> None:
    """Remember a success message, then rerun so lists show fresh data."""
    st.session_state["notice"] = message
    st.rerun()


def show_error(exc: httpx.HTTPStatusError) -> None:
    """Turn the backend's 422 details into words a user can act on."""
    if exc.response.status_code == 422:
        problems = [
            f"{err['loc'][-1]}: {err['msg']}" for err in exc.response.json()["detail"]
        ]
        st.error("Please fix: " + "; ".join(problems))
    else:
        st.error(f"The backend returned {exc.response.status_code}.")


def recipe_fields(key: str, item: dict | None = None) -> dict:
    """Draw the input fields for benefits and return them as a request body."""
    r = item or {}
    return {
        "title": st.text_input(
            "Title", r.get("title", ""), max_chars=200, key=f"{key}-title"
        ),
        "category": st.text_input(
            "Category", r.get("category", "כללי"), max_chars=50, key=f"{key}-category"
        ),
        "min_age": st.number_input(
            "Min Age", 0, 120, r.get("min_age", 0), key=f"{key}-min_age"
        ),
        "description": st.text_area(
            "Description",
            r.get("description", ""),
            max_chars=1000,
            key=f"{key}-description",
        ),
    }


if notice := st.session_state.pop("notice", None):
    st.success(notice)

items = api.list_recipes()

browse, add = st.tabs(["Benefits", "Add a benefit"])

with browse:
    for item in items:
        iid = item["id"]
        title = plain(item["title"])
        label = f"{title} ({item['category']}, min age: {item['min_age']})"
        with st.expander(label), st.form(f"edit-{iid}"):
            changes = recipe_fields(f"edit-{iid}", item)
            save_col, delete_col = st.columns(2)
            save = save_col.form_submit_button(
                "Save changes", key=f"save-{iid}", width="stretch"
            )
            delete = delete_col.form_submit_button(
                "Delete", key=f"delete-{iid}", width="stretch"
            )
            try:
                if save:
                    api.update_recipe(iid, changes)
                    notify(f"Saved {plain(changes['title'])}.")
                if delete:
                    api.delete_recipe(iid)
                    notify(f"Deleted {title}.")
            except httpx.HTTPStatusError as exc:
                show_error(exc)

with add, st.form("add", clear_on_submit=True):
    new_item = recipe_fields("add")
    if st.form_submit_button("Add benefit", key="add-submit", width="stretch"):
        if not new_item["title"].strip():
            st.error("Title is required.")
        else:
            try:
                created = api.create_recipe(new_item)
            except httpx.HTTPStatusError as exc:
                show_error(exc)
            else:
                notify(f"Added {plain(created['title'])}.")
