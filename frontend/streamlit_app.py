import string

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


def benefit_fields(key: str, item: api.Benefit | None = None) -> dict:
    """Draw the benefit inputs (inside a form) and return them as a request body."""
    b: dict = dict(item) if item else {}
    return {
        "title": st.text_input(
            "Title",
            b.get("title", ""),
            max_chars=200,
            required=True,
            key=f"{key}-title",
        ),
        "category": st.text_input(
            "Category",
            b.get("category", ""),
            max_chars=100,
            key=f"{key}-category",
        ),
        "min_age": st.number_input(
            "Minimum age",
            0,
            120,
            b.get("min_age", 0),
            key=f"{key}-min-age",
        ),
        "description": st.text_area(
            "Description",
            b.get("description", ""),
            max_chars=2000,
            key=f"{key}-description",
        ),
    }


if notice := st.session_state.pop("notice", None):
    st.success(notice)

try:
    with st.spinner("Loading benefits..."):
        recipes = api.list_recipes()
except api.BackendError as exc:
    st.error(str(exc))
    st.stop()

browse, add, paste = st.tabs(
    ["Benefits", "Add a benefit", "Paste a benefit"],
    key="benefit-tabs",
    on_change="rerun",
)

with browse:
    if not recipes:
        st.info("No benefits yet. Add one in the 'Add a benefit' tab.")
    for item in recipes:
        bid = item["id"]
        title = plain(item["title"])
        label = f"{title} ({item['category']}, min age: {item['min_age']})"
        with st.expander(label), st.form(f"edit-{bid}"):
            changes = benefit_fields(f"edit-{bid}", item)
            save_col, delete_col = st.columns(2)
            save = save_col.form_submit_button(
                "Save changes", key=f"save-{bid}", width="stretch"
            )
            delete = delete_col.form_submit_button(
                "Delete", key=f"delete-{bid}", width="stretch"
            )
            try:
                if save:
                    api.update_recipe(bid, changes)
                    notify(f"Saved {plain(changes['title'])}.")
                if delete:
                    api.delete_recipe(bid)
                    notify(f"Deleted {title}.")
            except api.BackendError as exc:
                st.error(str(exc))

with add, st.form("add", clear_on_submit=True):
    new_item = benefit_fields("add")
    submitted = st.form_submit_button("Add benefit", key="add-submit", width="stretch")
    if submitted and not new_item["title"].strip():
        st.warning("Give the benefit a title before saving.")
    elif submitted:
        try:
            created = api.create_recipe(new_item)
        except api.BackendError as exc:
            st.error(str(exc))
        else:
            notify(f"Added {plain(created['title'])}.")

with paste, st.form("paste"):
    text = st.text_area("Benefit text", height=200, max_chars=5000, key="paste-text")
    if st.form_submit_button("Extract with AI", key="paste-submit", width="stretch"):
        try:
            with st.spinner("Asking the AI service..."):
                created = api.create_from_text(text)
        except api.BackendError as exc:
            st.error(str(exc))
        else:
            notify(f"Added {plain(created['title'])} from your text.")
