"""Offline functional browser smoke tests, independent of any model or deployment."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from prompt_to_app.orchestrator import build

PROMPTS = {
    "calculator": "Build a calculator",
    "notes": "Build a notes application",
    "expense-tracker": "Build an expense tracker",
    "study-planner": "Build a study planner",
}

with TemporaryDirectory() as tmp, sync_playwright() as p:
    root = Path(tmp)
    browser = p.chromium.launch()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=tmp))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for name, prompt in PROMPTS.items():
            plan, _, errors, _, repairs = build(prompt, root / name, base_url="http://127.0.0.1:1", max_repairs=0)
            assert plan.name == name and not errors and repairs == 0, (name, errors)
            page = browser.new_page()
            page_errors = []
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))
            page.goto(f"http://127.0.0.1:{server.server_port}/{name}/")
            if name == "calculator":
                page.locator("#a").fill("12")
                page.locator("#b").fill("3")
                for op, result in [("+", "15"), ("-", "9"), ("*", "36"), ("/", "4")]:
                    page.locator("#op").select_option(op)
                    page.get_by_role("button", name="Calculate").click()
                    expect(page.locator("#result")).to_have_text(result)
                page.locator("#b").fill("0")
                page.get_by_role("button", name="Calculate").click()
                expect(page.locator("#result")).to_have_text("Cannot divide by zero")
            else:
                page.locator("#text").fill("Test entry")
                if name == "expense-tracker":
                    page.locator("#amount").fill("12.50")
                elif name == "study-planner":
                    page.locator("#date").fill("2027-01-15")
                page.get_by_role("button", name="Add").click()
                expect(page.locator("#items")).to_contain_text("Test entry")
                if name == "expense-tracker":
                    expect(page.locator("#total")).to_have_text("Total: 12.50")
                    page.locator("#text").fill("Second")
                    page.locator("#amount").fill("0.10")
                    page.get_by_role("button", name="Add").click()
                    expect(page.locator("#total")).to_have_text("Total: 12.60")
                elif name == "study-planner":
                    page.get_by_role("checkbox", name="Complete Test entry").check()
                    expect(page.locator("#total")).to_have_text("1 of 1 completed")
                page.reload()
                expect(page.locator("#items")).to_contain_text("Test entry")
                if name == "study-planner":
                    expect(page.get_by_role("checkbox", name="Complete Test entry")).to_be_checked()
                page.get_by_role("button", name="Delete Test entry").click()
                expect(page.locator("#items")).not_to_contain_text("Test entry")
            assert not page_errors, page_errors
            page.close()
            print(f"PASS {name}")
    finally:
        server.shutdown()
        server.server_close()
        browser.close()
