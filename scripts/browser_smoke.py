import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path.cwd()
browser_path = os.getenv("BROWSER_EXECUTABLE")
base_url = os.getenv("BROWSER_TEST_URL", "http://127.0.0.1:18080").rstrip("/")
assert base_url.startswith("http://127.0.0.1:"), "Use an isolated localhost demonstration server only."
(root / "docs/screenshots").mkdir(parents=True, exist_ok=True)
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=browser_path, headless=True,
                                         args=["--disable-gpu"])
    context = browser.new_context(viewport={"width": 1440, "height": 1000}, color_scheme="light")
    page = context.new_page()
    page.goto(base_url + "/", wait_until="domcontentloaded")
    page.screenshot(path=str(root / "docs/screenshots/home.png"), full_page=True, timeout=15000)
    page.goto(base_url + "/login/", wait_until="domcontentloaded")
    page.locator("input[name=email]").fill("patient@synthetic.example.test")
    page.locator("input[name=password]").fill(os.environ["DEMO_PASSWORD"])
    page.locator("form#loginForm").evaluate("(form) => form.requestSubmit()")
    page.wait_for_url("**/userhp/**")
    page.goto(base_url + "/patient-dashboard/patient@synthetic.example.test/", wait_until="domcontentloaded")
    assert page.get_by_text("Overview", exact=True).count() > 0
    page.screenshot(path=str(root / "docs/screenshots/patient-dashboard.png"), full_page=True, timeout=15000)
    page.goto(base_url + "/ai/chat/", wait_until="domcontentloaded")
    assert page.get_by_role("heading", name="Ask the clinic").is_visible()
    page.screenshot(path=str(root / "docs/screenshots/clinic-assistant.png"), full_page=True, timeout=15000)
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(250)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path=str(root / "docs/screenshots/clinic-assistant-mobile.png"), full_page=True, timeout=15000)
    page.locator("[data-theme-toggle]").click()
    assert page.locator("html").get_attribute("data-theme") == "dark"
    print("Browser smoke test and screenshots completed.")
    browser.close()
