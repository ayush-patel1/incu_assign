"""Run against a local seeded Eventra instance with Playwright and Chromium."""

import os
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://localhost:5173")

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click(timeout=4500)

    click("Explore events")
    click("Create account")
    page.get_by_label("Email").fill(f"{uuid4()}@example.org")
    page.get_by_label("Password").fill(str(uuid4()))
    page.locator("dialog button[type=submit]").click()
    click("Book")
    click("Confirm booking")
    click("Cancel booking")
    click("Yes, cancel")
    expect(page.get_by_text("Cancelled", exact=True).first).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    click("Open menu")
    click("Discover")
    expect(page.get_by_text("Sunset Sessions").first).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    browser.close()
