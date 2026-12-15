"""One real-browser flow. Start the backend (port 8000) and the frontend
(port 8501) first, then: uv run pytest e2e --base-url http://localhost:8501
"""

import uuid

from playwright.sync_api import Page, expect


def test_add_increment_then_delete_a_series(page: Page):
    title = f"Severance {uuid.uuid4().hex[:6]}"
    page.goto("/")
    expect(page.get_by_role("heading", name="Series Tracker")).to_be_visible()

    page.get_by_role("tab", name="Add a series").click()
    add = page.get_by_role("tabpanel", name="Add a series")
    add.get_by_label("Title").fill(title)
    add.get_by_label("Genre").fill("Sci-Fi")
    page.get_by_role("button", name="Add series").click()
    expect(page.get_by_text(f"Added {title}.")).to_be_visible()

    page.reload()
    label = f"{title} (Sci-Fi, S1E0 · Watching)"
    series = page.get_by_role("tabpanel", name="Series")
    expect(series.get_by_text(label)).to_be_visible()

    series.get_by_role("button", name="+1 Ep").first.click()
    expect(page.get_by_text(f"Updated {title} to S1E1.")).to_be_visible()
    updated_label = f"{title} (Sci-Fi, S1E1 · Watching)"
    expect(series.get_by_text(updated_label)).to_be_visible()

    row = series.get_by_role("group").filter(has_text=updated_label)
    row.get_by_text(updated_label).click()
    row.get_by_role("button", name="Delete").click()
    expect(page.get_by_text(f"Deleted {title}.")).to_be_visible()
    expect(series.get_by_text(updated_label)).to_have_count(0)
