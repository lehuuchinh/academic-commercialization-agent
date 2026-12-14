"""Runs the browser smoke and prints, for each journey, what it spent of the request budget."""
import functools, json, sys, time
from pathlib import Path
from e2e import browser_smoke as smoke

spent = []          # (time, key, refused, tokens left)

configure = smoke._configure_isolated_app
def configured(*args, **kwargs):
    result = configure(*args, **kwargs)
    from api import main as api_main
    limited = api_main._rate_limit_exceeded
    def counted(key):
        refused = limited(key)
        spent.append((time.monotonic(), key, refused, api_main._rate_buckets[key][0]))
        return refused
    api_main._rate_limit_exceeded = counted
    return result
smoke._configure_isolated_app = configured

def watched(name, journey):
    @functools.wraps(journey)
    def run(*args, **kwargs):
        first, start = len(spent), time.monotonic()
        try:
            return journey(*args, **kwargs)
        finally:
            code = [row for row in spent[first:] if row[1].startswith("code:")]
            print(f"BUDGET {name}: {time.monotonic() - start:.0f} s, {len(code)} counted requests with the code, "
                  f"{sum(row[2] for row in code)} refused, bucket {code[0][3] + 1:.0f} at the start, "
                  f"{min(row[3] for row in code):.0f} at the lowest" if code else f"BUDGET {name}: none", flush=True)
    return run
for name in ("_exercise_browser", "_exercise_run_contents", "_exercise_run_history",
             "_exercise_run_reading_position", "_exercise_resume_before_scoring"):
    setattr(smoke, name, watched(name, getattr(smoke, name)))
try:
    smoke.main()
    print("SMOKE passed")
except BaseException as exc:
    print("SMOKE failed:", type(exc).__name__, str(exc).splitlines()[0])
    notes = Path("output/playwright/browser-smoke-failure.json")
    if notes.exists():
        facts = json.loads(notes.read_text(encoding="utf-8"))
        print("NOTES", json.dumps({k: facts.get(k) for k in ("refused", "page_errors", "http_failures")}))
    sys.exit(1)
