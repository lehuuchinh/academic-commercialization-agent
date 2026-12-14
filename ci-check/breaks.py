"""Breaks the code in one place at a time. The tests must fail for each break."""
import subprocess, sys
from pathlib import Path
JS, PY = "web/static/js/result.js", "src/academic_agent/pipeline_worker.py"
WEB, HEAD = "tests/test_web_result_readability.py", "tests/test_report_headings.py"
BREAKS = [
    (JS, WEB, "if (twin) twin.unitUnclear = row.unitUnclear = true;", "if (twin) row.unitUnclear = true;"),
    (JS, WEB, "if (twin) twin.unitUnclear = row.unitUnclear = true;", "if (twin) twin.unitUnclear = true;"),
    (JS, WEB, "if (twin) twin.unitUnclear = row.unitUnclear = true;", "if (twin) ;"),
    (JS, WEB, "const number = `${currency}|${value}`;", "const number = `${value}`;"),
    (JS, WEB, "const number = `${currency}|${value}`;", "const number = currency;"),
    (JS, WEB, "    const byNumber = new Map();\n", ""),
    (JS, WEB, "if (binned.length > 1) unclearPair = true;", ""),
    (JS, WEB, "if (binned.length > 1) unclearPair = true;", "unclearPair = true;"),
    (JS, WEB, "n === 1 || leftOut ? \"\"", "n === 1 ? \"\""),
    (JS, WEB, "ratio === null && !leftOut && found.rows", "ratio === null && found.rows"),
    (PY, HEAD, "    if canonical_lang == source_collection.output_language:\n        return source_collection.localized_headings\n", ""),
    (PY, HEAD, "    if canonical_lang == \"English\":\n        return []\n", ""),
    (PY, HEAD, "    if canonical_lang == source_collection.output_language:\n", "    if source_collection.localized_headings:\n"),
    (PY, HEAD, "            source_collection.localized_headings = _headings_for_language(\n", "            source_collection.output_language = canonical_lang\n            source_collection.localized_headings = _headings_for_language(\n"),
]
bad = 0
for path, test, old, new in BREAKS:
    file = Path(path); text = file.read_text(encoding="utf-8")
    assert old in text, old
    broken = text.replace(old, new)
    if "const byNumber" in old:  # one map for all sources
        broken = broken.replace("export function marketEstimates(sources) {\n", "export function marketEstimates(sources) {\n  const byNumber = new Map();\n")
    file.write_text(broken, encoding="utf-8")
    run = subprocess.run(["uv", "run", "--python", "3.12", "pytest", "-q", "-x", test], capture_output=True, text=True)
    file.write_text(text, encoding="utf-8")
    failed = [line for line in run.stdout.splitlines() if line.startswith(("FAILED", "SUBFAIL", "ERROR"))]
    print("found" if run.returncode == 1 else "SURVIVED", "|", new.strip()[:90] or f"without {old.strip()[:80]}", "|", (failed or ["-"])[0][:170], flush=True)
    bad |= run.returncode != 1
sys.exit(bad)
