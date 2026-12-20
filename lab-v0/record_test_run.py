#!/usr/bin/env python3
"""Run the public self-contained snapshot tests and write one test-run manifest.

This is the single entry point for the Gate 0 test number. It does not invent
a result: it runs pytest on the nine documented files, keeps the raw process
exit code/stdout summary, records the commit and working-tree state, the
pinned dependency file hash and the hash of every file in scope.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCOPE = [
    "lab-v0/test_lab_v0.py",
    "lab-v0/test_lab_submit.py",
    "lab-v0/test_lab_dossier.py",
    "lab-v0/test_lab_ninevoice.py",
    "lab-v0/test_lab_seat_protocols.py",
    "lab-v0/test_lab_plan.py",
    "lab-v0/test_lab_author_ticket.py",
    "lab-v0/test_lab_spec_check.py",
    "lab-v0/test_lab_digest.py",
]
DEPS = ["pytest", "jsonschema", "pluggy", "iniconfig", "packaging", "pygments",
        "attrs", "jsonschema-specifications", "referencing", "rpds-py",
        "typing-extensions"]
LOCK = "requirements-test.txt"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return proc.stdout.strip() if proc.returncode == 0 else ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "test-run-manifest.json"),
                    help="where to write the JSON manifest")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    lock = ROOT / LOCK
    cmd = [sys.executable, "-m", "pytest", *SCOPE, "-q"]
    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    duration = round(time.perf_counter() - t0, 2)
    finished = datetime.now(timezone.utc)
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    lines = [line.strip() for line in (proc.stdout + "\n" + proc.stderr).splitlines()
             if line.strip()]
    summary = next((line for line in reversed(lines)
                    if " passed" in line or " failed" in line or " error" in line),
                   lines[-1] if lines else "")
    manifest = {
        "schema": "lgd-lab-test-run-manifest/v1",
        "repo": "https://github.com/zhaoxinghua09-cell/lgd-lab",
        "commit_sha": _git("rev-parse", "HEAD"),
        "tree_sha": _git("rev-parse", "HEAD^{tree}"),
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "working_tree_clean": _git("status", "--porcelain") == "",
        "started_at_utc": started.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "finished_at_utc": finished.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "duration_s": duration,
        "scope": "public snapshot self-contained subset; excludes ORB/AITB checkouts and Docker tests",
        "files": SCOPE,
        "file_sha256": {rel: _sha256(ROOT / rel) for rel in SCOPE},
        "command": ["python", "-m", "pytest", *SCOPE, "-q"],
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "dependencies": {
            "lock_file": LOCK,
            "lock_sha256": _sha256(lock) if lock.exists() else None,
            "installed": {name: importlib.metadata.version(name) for name in DEPS
                          if _installed(name)},
        },
        "exit_code": proc.returncode,
        "result": summary,
        "ok": proc.returncode == 0,
        "run_by": "author-local or CI; never automatically counted as independent third-party",
    }
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"manifest: {out}")
    return proc.returncode


def _installed(name: str) -> bool:
    try:
        importlib.metadata.version(name)
        return True
    except importlib.metadata.PackageNotFoundError:
        return False


if __name__ == "__main__":
    raise SystemExit(main())
