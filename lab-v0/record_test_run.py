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
INVENTORY = ROOT / "lab-v0" / "test-inventory.json"
PROFILES = json.loads(INVENTORY.read_text(encoding="utf-8"))["profiles"]
SCOPE = PROFILES["snapshot"]["files"]
DEPS = ["pytest", "jsonschema", "pluggy", "iniconfig", "packaging", "pygments",
        "attrs", "jsonschema-specifications", "referencing", "rpds-py",
        "typing-extensions", "cryptography", "sd-jwt", "jwcrypto", "PyYAML"]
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
    ap.add_argument("--profile", default="snapshot", choices=sorted(PROFILES),
                    help="test profile from lab-v0/test-inventory.json")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    lock = ROOT / LOCK
    profile = PROFILES[args.profile]
    scope_files = profile["files"]
    cmd = [sys.executable, "-m", "pytest", *scope_files, "-q"]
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
        # The CI profile jobs check external repos into ignored/untracked paths;
        # they are dependencies, not edits to the tracked lab tree.
        "working_tree_clean": _git("status", "--porcelain", "--untracked-files=no") == "",
        "started_at_utc": started.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "finished_at_utc": finished.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "duration_s": duration,
        "profile": args.profile,
        "scope": profile["scope"],
        "profile_requires": profile.get("requires", []),
        "inventory_sha256": _sha256(INVENTORY),
        "files": scope_files,
        "file_sha256": {rel: _sha256(ROOT / rel) for rel in scope_files},
        "command": ["python", "-m", "pytest", *scope_files, "-q"],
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
