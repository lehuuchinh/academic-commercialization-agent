"""Screenshots and :focus-visible after each step, by keyboard and by mouse."""
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from e2e import compare_smoke as c

OUT = Path("look"); OUT.mkdir(exist_ok=True)
AT = """() => { const e = document.activeElement; return `${e.tagName}#${e.id} ring=${e.matches(':focus-visible')}`; }"""

with TemporaryDirectory() as tmp:
    root = Path(tmp) / "outputs"
    app, access = c._configure_isolated_app(root)
    owner = access.owner_id(c.ACCESS_CODE)
    runs = []
    for topic, overall in zip(c.TOPICS, c.OVERALL, strict=True):
        run_id = c._write_completed_run(root, owner, topic=topic)
        c.save_scores(c._scores(overall), run_id, root)
        runs.append(run_id)
    with c._serve(app) as base, sync_playwright() as p:
        browser = p.chromium.launch()
        for how in ("keyboard", "mouse"):
            for name, size in (("wide", c.WIDE), ("phone", c.PHONE)):
                context = c._context(browser, [], viewport=size)
                page = context.new_page()
                act = (lambda loc: loc.press("Enter")) if how == "keyboard" else (lambda loc: loc.click())
                page.goto(f"{base}/run/{runs[0]}")
                expect(page.locator("#run-head")).to_be_visible()
                act(page.locator("#run-more"))
                act(page.locator("#run-compare"))
                act(page.locator(f'.picker__choice[data-run-id="{runs[1]}"]'))
                expect(page.locator("#compare-body .compare__table")).to_be_visible()
                print(how, name, "after choosing:", page.evaluate(AT))
                page.screenshot(path=str(OUT / f"{how}-{name}-compare.png"))
                act(page.locator("#compare-back"))
                expect(page.locator("#run-head")).to_be_visible()
                page.wait_for_timeout(300)
                print(how, name, "after going back:", page.evaluate(AT))
                page.screenshot(path=str(OUT / f"{how}-{name}-run.png"))
                context.close()
        browser.close()
