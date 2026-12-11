"""Run against a local seeded Eventra instance with Playwright and Chromium."""

import os
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:5173")

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click(timeout=4500)

    def snap(name):
        if os.getenv("SCREENSHOTS"):
            page.evaluate("document.fonts.ready")
            page.screenshot(path=f"docs/{name}.jpg", quality=85, full_page=True)

    page.get_by_role("button", name="Explore events").wait_for(timeout=12000)
    page.wait_for_function(
        "document.querySelector('video').currentTime > 0.1", timeout=6000
    )
    snap("hero")
    page.set_viewport_size({"width": 390, "height": 844})
    snap("mobile")
    page.set_viewport_size({"width": 1440, "height": 900})
    click("Explore events")
    click("Create account")
    email, password = f"{uuid4()}@example.org", str(uuid4())
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.locator("dialog button[type=submit]").click()
    page.get_by_text("Sunset Sessions").first.wait_for()
    snap("catalog")
    click("Book")
    snap("checkout")
    click("Confirm booking")
    page.get_by_role("button", name="Cancel booking").first.wait_for()
    snap("bookings")
    click("Cancel booking")
    click("Yes, cancel")
    expect(page.get_by_text("Cancelled", exact=True).first).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    click("Open menu")
    click("Discover")
    expect(page.get_by_text("Sunset Sessions").first).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if os.getenv("DB_PATH"):
        import subprocess, sys

        subprocess.run(
            [sys.executable, "manage.py", "--admin", email], cwd="backend", check=True
        )
        click("Open menu")
        click("Sign out")
        page.set_viewport_size({"width": 1440, "height": 900})
        click("Sign in")
        page.get_by_label("Email").fill(email)
        page.get_by_label("Password").fill(password)
        page.locator("dialog button[type=submit]").click()
        click("Manage")
        click("Add event")
        for label, value in [
            ("Name", "Test show"),
            ("Code", str(uuid4())[:10]),
            ("Venue", "Raipur"),
            ("Category", "Music"),
            ("Start", "2099-06-20T15:00"),
            ("Price", "99"),
            ("Available seats", "0"),
        ]:
            page.locator("dialog").get_by_label(label).fill(value)
        click("Save event")
        expect(page.get_by_text("Test show", exact=True)).to_be_visible()
        page.get_by_label("Event", exact=True).fill("Test show")
        expect(page.locator("input[name=name]")).to_have_value("Test show")
        click("Search")
        expect(page.locator("article")).to_have_count(1)
        click("Add seats")
        page.get_by_label("Extra seats").fill("3")
        click("Confirm seats")
        expect(page.get_by_text("Music · 3 left")).to_be_visible()
        click("Edit")
        page.locator("dialog").get_by_label("Name").fill("Test show edited")
        click("Save event")
        expect(page.get_by_text("Test show edited")).to_be_visible()
        click("Delete")
        click("Yes, delete")
        expect(page.locator("article")).to_have_count(0)
    print("Browser checks passed")
    browser.close()
