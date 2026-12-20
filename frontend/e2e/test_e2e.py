"""One real-browser flow. Start the backend (port 8000) and the frontend
(port 8501) first, then: uv run pytest e2e --base-url http://localhost:8501
"""

import uuid

from playwright.sync_api import Page, expect


def test_add_increment_then_delete_a_series(page: Page):
    title = f"Severance {uuid.uuid4().hex[:6]}"
    page.goto("/")
    expect(page.get_by_role("heading", name="Series Tracker")).to_be_visible()

    page.get_by_role("button", name="+ Add Series").click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Title").fill(title)
    dialog.get_by_label("Genre").fill("Sci-Fi")
    dialog.get_by_role("button", name="Add series").click()
    expect(page.get_by_text(f"Added {title}.")).to_be_visible()

    page.reload()
    expect(page.get_by_text(title)).to_be_visible()

    page.get_by_placeholder("Search title or notes...").fill(title)
    expect(page.get_by_text("S01 · E00")).to_be_visible()

    page.get_by_role("button", name="+1").first.click()
    expect(page.get_by_text(f"Updated {title} to S1E1.")).to_be_visible()

    page.get_by_placeholder("Search title or notes...").fill(title)
    expect(page.get_by_text("S01 · E01")).to_be_visible()

    page.get_by_role("button", name=f"Delete {title}").click()
    expect(page.get_by_text(f"Deleted {title}.")).to_be_visible()
