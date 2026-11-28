"""One real-browser flow. Start the backend (port 8000) and the frontend
(port 8501) first, then: uv run pytest e2e --base-url http://localhost:8501
"""

import uuid

from playwright.sync_api import Page, expect


def test_add_then_delete_a_benefit(page: Page):
    title = f"Student Pass {uuid.uuid4().hex[:6]}"
    page.goto("/")
    expect(page.get_by_role("heading", name="Benefits Box")).to_be_visible()

    page.get_by_role("tab", name="Add a benefit").click()
    add = page.get_by_role("tabpanel", name="Add a benefit")
    add.get_by_label("Title").fill(title)
    add.get_by_label("Category").fill("Transport")
    page.get_by_role("button", name="Add benefit").click()
    expect(page.get_by_text(f"Added {title}.")).to_be_visible()

    page.reload()
    label = f"{title} (Transport, min age: 0)"
    benefits = page.get_by_role("tabpanel", name="Benefits")
    expect(benefits.get_by_text(label)).to_be_visible()

    row = benefits.get_by_role("group").filter(has_text=label)
    row.get_by_text(label).click()
    row.get_by_role("button", name="Delete").click()
    expect(page.get_by_text(f"Deleted {title}.")).to_be_visible()
    expect(benefits.get_by_text(label)).to_have_count(0)
