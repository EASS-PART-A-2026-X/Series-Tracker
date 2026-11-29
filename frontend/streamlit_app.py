import html
import string

import streamlit as st

import api

st.set_page_config(page_title="Benefits Box", page_icon="🎁", layout="centered")

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap');

/* Typography & layout width */
html, body, [class*="css"] {
    font-family: 'Inter', 'Heebo', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
.block-container {
    max-width: 860px !important;
    padding-top: 1.75rem !important;
    padding-bottom: 3rem !important;
}

/* Hero Header Block - strictly scoped */
.st-key-hero-banner,
div[data-testid="stVerticalBlockBorderWrapper"].st-key-hero-banner,
div[data-testid="stVerticalBlockBorderWrapper"]:has(h1):not(:has([data-baseweb="tab-list"])) {
    background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%) !important;
    border-radius: 14px !important;
    border: none !important;
    padding: 1.5rem 1.75rem !important;
    box-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.15) !important;
    margin-bottom: 1.5rem !important;
}
.st-key-hero-banner h1,
div[data-testid="stVerticalBlockBorderWrapper"].st-key-hero-banner h1,
div[data-testid="stVerticalBlockBorderWrapper"]:has(h1):not(:has([data-baseweb="tab-list"])) h1 {
    color: #FFFFFF !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
    margin: 0 0 0.25rem 0 !important;
}
.st-key-hero-banner [data-testid="stCaptionContainer"] p,
.st-key-hero-banner p,
div[data-testid="stVerticalBlockBorderWrapper"].st-key-hero-banner [data-testid="stCaptionContainer"] p,
div[data-testid="stVerticalBlockBorderWrapper"]:has(h1):not(:has([data-baseweb="tab-list"])) [data-testid="stCaptionContainer"] p {
    color: #93C5FD !important;
    font-size: 0.95rem !important;
    margin: 0 !important;
}

/* Automatic bidirectional text support (Hebrew + English) */
input, textarea, .stExpander summary, [data-testid="stExpander"] summary {
    unicode-bidi: plaintext;
    text-align: start;
}

/* Tab bar segmented control styling */
.stTabs [data-baseweb="tab-list"] {
    background-color: #E2E8F0 !important;
    padding: 4px !important;
    border-radius: 10px !important;
    gap: 4px !important;
    margin-bottom: 1.25rem !important;
    border-bottom: none !important;
    display: inline-flex !important;
}
.stTabs [data-baseweb="tab"] {
    padding: 8px 18px !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-size: 0.9rem !important;
    background-color: transparent !important;
    border: none !important;
    transition: all 0.15s ease !important;
}
.stTabs [data-baseweb="tab"] p,
.stTabs [data-baseweb="tab"] span,
.stTabs [data-baseweb="tab"] div {
    color: #334155 !important;
    font-weight: 500 !important;
}
.stTabs [data-baseweb="tab"]:hover p,
.stTabs [data-baseweb="tab"]:hover span,
.stTabs [data-baseweb="tab"]:hover div {
    color: #0F172A !important;
}
.stTabs [data-baseweb="tab"][aria-selected="true"] {
    background-color: #FFFFFF !important;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.12) !important;
}
.stTabs [data-baseweb="tab"][aria-selected="true"] p,
.stTabs [data-baseweb="tab"][aria-selected="true"] span,
.stTabs [data-baseweb="tab"][aria-selected="true"] div {
    color: #1D4ED8 !important;
    font-weight: 600 !important;
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
    height: 0 !important;
    opacity: 0 !important;
}

/* KPI summary cards */
.kpi-grid {
    display: flex;
    gap: 14px;
    margin-bottom: 1.25rem;
}
.kpi-card {
    flex: 1;
    padding: 14px 18px;
    border-radius: 10px;
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
}
.kpi-card-blue {
    border-top: 4px solid #2563EB;
}
.kpi-card-teal {
    border-top: 4px solid #0D9488;
}
.kpi-card-amber {
    border-top: 4px solid #D97706;
}
.kpi-label {
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #64748B;
    margin-bottom: 4px;
}
.kpi-value {
    font-size: 1.75rem;
    font-weight: 700;
    color: #0F172A;
    line-height: 1.1;
}

/* Elevated Expanders & Forms */
.stExpander, [data-testid="stExpander"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
    margin-bottom: 0.75rem !important;
    transition: box-shadow 0.15s ease, border-color 0.15s ease;
}
.stExpander:hover, [data-testid="stExpander"]:hover {
    border-color: #CBD5E1 !important;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08) !important;
}
.stExpander summary, [data-testid="stExpander"] summary {
    font-weight: 600 !important;
    color: #1E293B !important;
    padding: 0.75rem 1rem !important;
}
[data-testid="stForm"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    padding: 1.25rem !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
}

/* Category & Age badges */
.badge-container {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 0.85rem;
}
.badge {
    display: inline-flex;
    align-items: center;
    font-size: 0.8rem;
    padding: 3px 10px;
    border-radius: 9999px;
    line-height: 1.4;
}
.badge-age {
    background-color: #F1F5F9;
    color: #475569;
    border: 1px solid #E2E8F0;
    font-weight: 500;
}

/* Delete button styling with distinct red warning */
div[data-testid="stForm"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) button {
    border: 1px solid #FCA5A5 !important;
    color: #DC2626 !important;
    background-color: #FEF2F2 !important;
    font-weight: 500 !important;
}
div[data-testid="stForm"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) button:hover {
    border-color: #EF4444 !important;
    color: #B91C1C !important;
    background-color: #FEE2E2 !important;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

with st.container(border=True, key="hero-banner"):
    st.title("Benefits Box")
    st.caption(
        "Manage, discover, and automatically extract citizen benefits with AI assistance."
    )

CATEGORY_PALETTES = {
    "transport": {"bg": "#DBEAFE", "color": "#1E40AF", "border": "#BFDBFE"},
    "תחבורה": {"bg": "#DBEAFE", "color": "#1E40AF", "border": "#BFDBFE"},
    "housing": {"bg": "#EDE9FE", "color": "#5B21B6", "border": "#DDD6FE"},
    "דיור": {"bg": "#EDE9FE", "color": "#5B21B6", "border": "#DDD6FE"},
    "health": {"bg": "#D1FAE5", "color": "#065F46", "border": "#A7F3D0"},
    "בריאות": {"bg": "#D1FAE5", "color": "#065F46", "border": "#A7F3D0"},
    "education": {"bg": "#FEF3C7", "color": "#92400E", "border": "#FDE68A"},
    "חינוך": {"bg": "#FEF3C7", "color": "#92400E", "border": "#FDE68A"},
    "finance": {"bg": "#CCFBF1", "color": "#115E59", "border": "#99F6E4"},
    "פיננסים": {"bg": "#CCFBF1", "color": "#115E59", "border": "#99F6E4"},
    "family": {"bg": "#FFE4E6", "color": "#9F1239", "border": "#FECDD3"},
    "משפחה": {"bg": "#FFE4E6", "color": "#9F1239", "border": "#FECDD3"},
    "culture": {"bg": "#FFEDD5", "color": "#9A3412", "border": "#FED7AA"},
    "תרבות": {"bg": "#FFEDD5", "color": "#9A3412", "border": "#FED7AA"},
}

FALLBACK_PALETTES = [
    {"bg": "#E0E7FF", "color": "#3730A3", "border": "#C7D2FE"},
    {"bg": "#FCE7F3", "color": "#9D174D", "border": "#FBCFE8"},
    {"bg": "#CFFAFE", "color": "#155E75", "border": "#A5F3FC"},
    {"bg": "#F1F5F9", "color": "#334155", "border": "#CBD5E1"},
]


def category_badge_style(category: str) -> dict[str, str]:
    normalized = category.strip().lower()
    if normalized in CATEGORY_PALETTES:
        return CATEGORY_PALETTES[normalized]
    idx = sum(ord(c) for c in normalized) % len(FALLBACK_PALETTES)
    return FALLBACK_PALETTES[idx]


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
    title = st.text_input(
        "Title",
        b.get("title", ""),
        max_chars=200,
        required=True,
        placeholder="e.g. Student Transit Pass",
        key=f"{key}-title",
    )
    col1, col2 = st.columns(2)
    with col1:
        category = st.text_input(
            "Category",
            b.get("category", ""),
            max_chars=100,
            placeholder="e.g. Transport, Health, Housing",
            key=f"{key}-category",
        )
    with col2:
        min_age = st.number_input(
            "Minimum age",
            0,
            120,
            b.get("min_age", 0),
            step=1,
            help="Minimum eligible age in years (0 for all ages)",
            key=f"{key}-min-age",
        )
    description = st.text_area(
        "Description",
        b.get("description", ""),
        max_chars=2000,
        placeholder="Describe eligibility conditions, discounts, or application rules...",
        key=f"{key}-description",
    )
    return {
        "title": title,
        "category": category,
        "min_age": min_age,
        "description": description,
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
    else:
        total_benefits = len(recipes)
        distinct_categories = len(
            {
                r["category"].strip()
                for r in recipes
                if isinstance(r.get("category"), str) and r["category"].strip()
            }
        )
        min_ages = [
            r["min_age"] for r in recipes if isinstance(r.get("min_age"), (int, float))
        ]
        lowest_age = f"{int(min(min_ages))}+" if min_ages else "0+"
        kpi_html = (
            f"<div class='kpi-grid'>"
            f"<div class='kpi-card kpi-card-blue'>"
            f"<div class='kpi-label'>Total Benefits</div>"
            f"<div class='kpi-value'>{total_benefits}</div>"
            f"</div>"
            f"<div class='kpi-card kpi-card-teal'>"
            f"<div class='kpi-label'>Categories</div>"
            f"<div class='kpi-value'>{distinct_categories}</div>"
            f"</div>"
            f"<div class='kpi-card kpi-card-amber'>"
            f"<div class='kpi-label'>Lowest Min Age</div>"
            f"<div class='kpi-value'>{lowest_age}</div>"
            f"</div>"
            f"</div>"
        )
        st.markdown(kpi_html, unsafe_allow_html=True)
    for item in recipes:
        bid = item["id"]
        title = plain(item["title"])
        label = f"{title} ({item['category']}, min age: {item['min_age']})"
        with st.expander(label), st.form(f"edit-{bid}"):
            cat_name = item.get("category", "") or "General"
            cat_safe = html.escape(cat_name)
            cat_style = category_badge_style(cat_name)
            age_val = item.get("min_age", 0)
            age_safe = (
                f"Age {html.escape(str(age_val))}+" if age_val > 0 else "All ages"
            )
            st.markdown(
                f"<div class='badge-container'>"
                f"<span class='badge' style='background-color: {cat_style['bg']}; color: {cat_style['color']}; border: 1px solid {cat_style['border']}; font-weight: 600;'>{cat_safe}</span> "
                f"<span class='badge badge-age'>{age_safe}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
            changes = benefit_fields(f"edit-{bid}", item)
            save_col, delete_col = st.columns(2)
            save = save_col.form_submit_button(
                "Save changes", key=f"save-{bid}", width="stretch", type="primary"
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
    st.markdown("##### New Benefit Details")
    st.caption(
        "Enter the benefit criteria manually. It will immediately appear in the Benefits tab."
    )
    new_item = benefit_fields("add")
    submitted = st.form_submit_button(
        "Add benefit", key="add-submit", width="stretch", type="primary"
    )
    if submitted and not new_item["title"].strip():
        st.warning("Give the benefit a title before saving.")
    elif submitted:
        try:
            created = api.create_recipe(new_item)
        except api.BackendError as exc:
            st.error(str(exc))
        else:
            notify(f"Added {plain(created['title'])}.")

with paste:
    st.markdown("##### AI Benefit Extraction")
    st.caption(
        "Paste unstructured text describing a benefit, regulation, or announcement. "
        "The AI agent will extract and classify the benefit automatically."
    )
    with st.container(border=True):
        st.markdown("**Supported Categories & Example Text**")
        st.caption(
            "Allowed categories: `Transport` • `Education` • `Health` • `Housing` • `Culture` • `Finance`"
        )
        st.caption(
            "Example: *Students aged 18 and older are entitled to a 50% discount on "
            "public transportation passes throughout the city.*"
        )
    with st.form("paste"):
        text = st.text_area(
            "Benefit text",
            height=200,
            max_chars=5000,
            key="paste-text",
            placeholder="Paste regulation, news release, or policy text here...",
        )
        if st.form_submit_button(
            "Extract with AI", key="paste-submit", width="stretch", type="primary"
        ):
            try:
                with st.spinner("Asking the AI service..."):
                    created = api.create_from_text(text)
            except api.BackendError as exc:
                st.error(str(exc))
            else:
                notify(f"Added {plain(created['title'])} from your text.")
