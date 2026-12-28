"""One real-browser flow covering registration, persistence across login, CRUD, and logout.

Start the stack (docker compose up --build --wait) first, then:
    uv run pytest e2e --base-url http://localhost:8501
"""

import uuid

from playwright.sync_api import Page, expect


def test_register_add_increment_delete_and_sign_out(page: Page):
    suffix = uuid.uuid4().hex[:6]
    username = f"e2e_{suffix}"
    password = "e2e-password-123"
    title = f"Severance {suffix}"

    page.goto("/")
    expect(page.get_by_role("heading", name="Login")).to_be_visible(timeout=15_000)

    # Switch to Sign up and register a brand-new user with an isolated empty watchlist.
    page.get_by_role("button", name="Sign up").click()
    expect(page.get_by_role("heading", name="Sign up")).to_be_visible(timeout=10_000)
    page.get_by_label("Username").fill(username)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_label("Confirm password").fill(password)
    page.get_by_label("Confirm password").press("Tab")
    page.get_by_role("button", name="Sign up").click()

    expect(page.get_by_role("heading", name="My Series")).to_be_visible(timeout=15_000)
    expect(page.get_by_text("Your list is empty")).to_be_visible(timeout=10_000)

    # Add a series via the modal.
    page.get_by_role("button", name="+ Add Series").click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible(timeout=10_000)
    dialog.get_by_label("Title").fill(title)
    dialog.get_by_label("Genre").fill("Sci-Fi")
    dialog.get_by_label("Genre").press("Tab")
    dialog.get_by_role("button", name="Add series").click()
    expect(page.get_by_text(f"Added {title}.")).to_be_visible(timeout=15_000)

    # Reload starts a fresh Streamlit session: sign back in and confirm persistence.
    page.reload()
    expect(page.get_by_role("heading", name="Login")).to_be_visible(timeout=15_000)
    page.get_by_label("Username").fill(username)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_label("Password", exact=True).press("Tab")
    page.get_by_role("button", name="Login").click()

    expect(page.get_by_text(title)).to_be_visible(timeout=15_000)
    expect(page.get_by_text("S01 · E00")).to_be_visible()

    # Search via the top-navbar search input + Enter.
    search_box = page.get_by_placeholder("Search title")
    search_box.fill(title)
    search_box.press("Enter")
    expect(page.get_by_text(title)).to_be_visible(timeout=10_000)

    # Increment episode, then hover the poster to delete via the quick-actions bar.
    page.get_by_role("button", name="+1").click()
    expect(page.get_by_text(f"Updated {title} to S1E1.")).to_be_visible(timeout=10_000)
    expect(page.get_by_text("S01 · E01")).to_be_visible()

    page.locator(".poster-cover").first.hover()
    expect(page.get_by_role("button", name="Move to Waiting")).to_be_visible(
        timeout=10_000
    )
    page.get_by_role("button", name="Delete").click()
    expect(page.get_by_text(f"Deleted {title}.")).to_be_visible(timeout=10_000)

    # Open the user avatar popover and sign out cleanly to the auth screen.
    page.locator(
        '.st-key-user-avatar-popover [data-testid="stPopoverButton"]:visible'
    ).click()
    expect(page.get_by_text(f"@{username}", exact=True)).to_be_visible(timeout=10_000)
    page.get_by_role("button", name="Sign out").click()
    expect(page.get_by_text("You have been signed out.")).to_be_visible(timeout=10_000)
