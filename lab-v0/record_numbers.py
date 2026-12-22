#!/usr/bin/env python3
"""Regenerate lab-v0/numbers.json from a run, so no count is ever typed by hand.

Two different quantities live here and must never be merged:

* items  — how many tests exist in a profile (collected, not executed);
* passed — how many of the snapshot items actually ran and passed.

"108 items" and "108 passed" are only equal by accident. The file keeps both,
plus the commit, interpreter and duration of the run that produced them, so a
reader can tell which number came from which act.
"""
from __future__ import annotations

import datetime
import json
import pathlib
import platform
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
INVENTORY = HERE / "test-inventory.json"
OUT = HERE / "numbers.json"

_COLLECTED = re.compile(r"(\d+) tests? collected")
_PASSED = re.compile(r"(\d+) passed")


def _run(args):
    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", *args, "-q"],
                          cwd=str(ROOT), capture_output=True, text=True)
    return proc.stdout + proc.stderr


def _first(regex, text):
    hits = regex.findall(text)
    if not hits:
        raise SystemExit("could not parse pytest output:\n" + text[-2000:])
    return int(hits[-1])


def main() -> int:
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    profiles = inventory["profiles"]

    items, files_total = {}, set()
    for name, spec in profiles.items():
        files = spec["files"]
        files_total.update(files)
        items[name] = _first(_COLLECTED, _run([*files, "--collect-only"]))

    snapshot_out = _run(profiles["snapshot"]["files"])
    passed = _first(_PASSED, snapshot_out)
    skipped = int(re.search(r"(\d+) skipped", snapshot_out).group(1)) if re.search(r"(\d+) skipped", snapshot_out) else 0
    failed = int(re.search(r"(\d+) failed", snapshot_out).group(1)) if re.search(r"(\d+) failed", snapshot_out) else 0

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT),
                            capture_output=True, text=True).stdout.strip()
    doc = {
        "schema": "lgd-lab-numbers/1",
        "as_of": datetime.date.today().isoformat(),
        "commit": commit,
        "generated_by": "lab-v0/record_numbers.py",
        "python": platform.python_version(),
        "test_files": len(files_total),
        "items": {**items, "total": sum(items.values())},
        "snapshot_run": {"passed": passed, "failed": failed, "skipped": skipped},
        "definitions": {
            "items": "tests collected in a profile; collection does not mean execution",
            "passed": "snapshot-profile tests that ran and passed in this run",
            "total": "items summed over every profile; not a pass count",
        },
        "note": "Single source of truth for the headline counts quoted in README.md, lab-v0/README.md, llms.txt and index.html. Regenerate with lab-v0/record_numbers.py in the same change as the run that produced the numbers; old figures are history only.",
        "superseded_historical": {"files": [9, 12], "values": [85, 97, 99]},
    }
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("snapshot passed=%d failed=%d skipped=%d" % (passed, failed, skipped))
    print("items=%s total=%d files=%d" % (items, sum(items.values()), len(files_total)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
