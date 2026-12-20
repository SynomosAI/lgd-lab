#!/usr/bin/env python3
"""CI bridge providing the small `aitb_run(args)` surface lab_runner expects.

The desktop uses a DSH plugin; CI does not have that plugin. This bridge calls
the pinned AITB package's own CLI/module. It is deliberately limited to the
allowlist enforced by lab_runner and does not re-grade results.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

PRESET_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def _err(code: str, message: str, **extra) -> dict:
    return {"error": {"code": code, "message": message, **extra}}


def aitb_run(args) -> dict:
    args = args or {}
    preset = args.get("preset")
    if not isinstance(preset, str) or not preset.strip():
        return _err("E_PRESET_REQUIRED", "preset is required")
    preset = preset.strip()
    if not PRESET_RE.match(preset) or preset.startswith("-"):
        return _err("E_PRESET_INVALID", "preset must match [A-Za-z0-9_.-]+ and not start with '-'")
    try:
        timeout = max(1, min(900, int(args.get("timeout_s", 300))))
    except (TypeError, ValueError):
        timeout = 300
    cwd = args.get("cwd") or os.getcwd()
    cmd = [sys.executable, "-m", "aitb_bench.core", "--json"]
    if args.get("offline"):
        cmd.append("--offline")
    cmd.append(preset)
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env=dict(os.environ))
    except subprocess.TimeoutExpired:
        return _err("E_AITB_TIMEOUT", "aitb run exceeded %ss" % timeout)
    except OSError as exc:
        return _err("E_AITB_NOT_INSTALLED", str(exc))
    items = None
    for line in reversed((p.stdout or "").splitlines()):
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            try:
                value = json.loads(s)
            except json.JSONDecodeError:
                continue
            if isinstance(value, list):
                items = value
                break
    if items is None:
        return _err("E_AITB_NO_JSON", "aitb did not print a JSON item array",
                    exit_code=p.returncode, stdout_tail=(p.stdout or "")[-600:],
                    stderr_tail=(p.stderr or "")[-400:])
    counts = {}
    for it in items:
        status = it.get("status") if isinstance(it, dict) else None
        counts[status] = counts.get(status, 0) + 1
    try:
        max_items = max(1, min(200, int(args.get("max_items", 30))))
    except (TypeError, ValueError):
        max_items = 30
    slim = []
    for it in items[:max_items]:
        if isinstance(it, dict):
            slim.append({k: it.get(k) for k in
                         ("id", "type", "status", "why", "evidence", "ms", "negative_control") if k in it})
    return {
        "schema": "lgd-aitb-bridge/1",
        "preset": preset,
        "exit_code": p.returncode,
        "counts": counts,
        "total": len(items),
        "items": slim,
        "truncated": len(items) > max_items,
        "negative_control_items": sum(1 for it in items if isinstance(it, dict) and it.get("negative_control")),
        "offline": bool(args.get("offline")),
        "timeout_s": timeout,
    }
