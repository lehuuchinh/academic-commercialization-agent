"""Where focus is after Back to run A in each browser, with and without the check for a hidden control."""
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from e2e import compare_smoke as c

APP = Path("web/static/js/app.js")
CHECK = ' || at.closest("[hidden]")'
AT = "() => `${document.activeElement?.tagName}#${document.activeElement?.id}`"


def walk(p, kind):
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "outputs"
        app, access = c._configure_isolated_app(root)
        owner = access.owner_id(c.ACCESS_CODE)
        runs = []
        for topic, overall in zip(c.TOPICS, c.OVERALL, strict=True):
            run_id = c._write_completed_run(root, owner, topic=topic)
            c.save_scores(c._scores(overall), run_id, root)
            runs.append(run_id)
        with c._serve(app) as base:
            browser = getattr(p, kind).launch()
            page = c._context(browser, []).new_page()
            page.goto(f"{base}/run/{runs[0]}")
            expect(page.locator("#run-head")).to_be_visible()
            page.locator("#run-more").press("Enter")
            page.locator("#run-compare").press("Enter")
            page.locator(f'.picker__choice[data-run-id="{runs[1]}"]').press("Enter")
            expect(page.locator("#compare-body .compare__table")).to_be_visible()
            chosen = page.evaluate(AT)
            held = []
            page.route(f"**/api/runs/{runs[0]}/progress?*", lambda route: held.append(route))
            page.locator("#compare-back").press("Enter")
            page.wait_for_timeout(700)
            waiting = page.evaluate(AT)
            held[0].fallback()
            expect(page.locator("#run-head")).to_be_visible()
            page.wait_for_timeout(300)
            back = page.evaluate(AT)
            page.keyboard.press("Tab")
            print(kind, "| after choosing", chosen, "| while the run is read", waiting, "| after going back", back, "| next Tab", page.evaluate(AT), flush=True)
            browser.close()


text = APP.read_text(encoding="utf-8")
assert text.count(CHECK) == 1
with sync_playwright() as p:
    for kind in ("chromium", "firefox", "webkit"):
        print("--- with the check"); walk(p, kind)
        APP.write_text(text.replace(CHECK, ""), encoding="utf-8")
        print("--- without it"); walk(p, kind)
        APP.write_text(text, encoding="utf-8")
