"""Breaks the page in one place at a time. The journeys must fail for each break."""
import subprocess, sys
from pathlib import Path
APP, HTML = "web/static/js/app.js", "web/index.html"
GUARD = 'if (!at || at === document.body || at.closest("[hidden]")) $("#run-title").focus();'
BREAKS = [
    ("run title cannot take focus", [(HTML, 'id="run-title" tabindex="-1"', 'id="run-title"')]),
    ("comparison heading cannot take focus", [(HTML, 'id="compare-title" tabindex="-1"', 'id="compare-title"')]),
    ("no focus after choosing", [(APP, '      $("#compare-title").focus();\n', "")]),
    ("no focus after going back", [(APP, "openRun(comparePair[0], { focusTitle: true })", "openRun(comparePair[0])")]),
    ("focus at once, title still hidden", [(APP, "openRun(comparePair[0], { focusTitle: true });", '{ openRun(comparePair[0]); $("#run-title").focus(); }')]),
    ("focus taken from a reader who moved on", [(APP, GUARD, '$("#run-title").focus();')]),
    ("heading focused by Swap too", [(APP, "  openCompare(b, a, { push: true });\n", '  openCompare(b, a, { push: true });\n  $("#compare-title").focus();\n')]),
    ("hidden control not looked at (may survive: timing)", [(APP, ' || at.closest("[hidden]")', "")]),
]
bad = 0
for name, edits in BREAKS:
    kept = {}
    for path, old, new in edits:
        text = Path(path).read_text(encoding="utf-8")
        kept.setdefault(path, text)
        assert text.count(old) == 1, (name, text.count(old))
        Path(path).write_text(text.replace(old, new), encoding="utf-8")
    said = []
    for journey in ("compare_smoke", "keyboard_smoke"):
        run = subprocess.run(["uv", "run", "--python", "3.12", "--group", "e2e", "python", "-m", f"e2e.{journey}"], capture_output=True, text=True)
        why = [line for line in run.stderr.splitlines() if "Error" in line or "Locator" in line][:1]
        said.append(f"{journey}: {'found' if run.returncode else 'SURVIVED'} {why[0][:110] if why else ''}")
    for path, text in kept.items():
        Path(path).write_text(text, encoding="utf-8")
    print(name, "|", " | ".join(said), flush=True)
    if "may survive" not in name:
        bad |= "compare_smoke: SURVIVED" in said[0]
sys.exit(bad)
