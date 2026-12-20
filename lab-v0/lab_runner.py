#!/usr/bin/env python3
"""Lab Runner v0 — dispatch one queued request to the matching local bench.

Prototype only: runs a local ORB probe or a local AITB preset and writes an answer
record. It is not a live service, does not grade, and does not replace ORB's public
issue reply or AITB's own report files.
"""
from __future__ import annotations
import argparse
from collections import Counter
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from lab_submit import validate as validate_request
from rfc9162_inclusion import run as rfc9162_run

HERE = Path(__file__).resolve().parent
RESPONSES = HERE / "responses"
ORB_DIR = Path(os.environ.get("LAB_ORB_DIR", str(HERE.parent / "orb-current-20261219")))
AITB_SERVER = Path(os.environ.get("LAB_AITB_SERVER", str(HERE.parent.parent / "plugins" / "dsh-plugin-aitb" / "server.py")))


def _now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def _aitb():
    spec = importlib.util.spec_from_file_location("aitb_bridge_server", AITB_SERVER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _heading(reply_text):
    # ORB reply.md starts with e.g. "### `HUMAN` — ..."
    for line in reply_text.splitlines():
        if line.startswith("### "):
            m = re.search(r"`([A-Z]+)`", line)
            if m:
                return m.group(1)
            return line[4:].strip().split("—")[0].strip()
    return None


def run_orb(claim, request_id, out_root):
    # Absolute: the probe subprocess runs with cwd=ORB_DIR, so a relative --out
    # would otherwise be resolved under the ORB checkout instead of the caller.
    out = Path(out_root).resolve() / (request_id + "-orb")
    out.mkdir(parents=True, exist_ok=True)
    if not (Path(ORB_DIR) / "probe.py").exists():
        raise SystemExit("ORB directory not found or has no probe.py: %s. Set LAB_ORB_DIR to a checkout that contains probe.py." % ORB_DIR)
    env = dict(os.environ); env.setdefault("PYTHONIOENCODING", "utf-8")
    p = subprocess.run([sys.executable, "probe.py", "--text", claim, "--out", str(out)],
                       cwd=str(ORB_DIR), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120, env=env)
    if p.returncode != 0:
        raise RuntimeError("ORB probe rc=%s: %s" % (p.returncode, (p.stderr or p.stdout)[-300:]))
    pj = out / "probe.json"
    rp = out / "reply.md"
    data = json.loads(pj.read_text(encoding="utf-8")) if pj.exists() else {}
    reply = rp.read_text(encoding="utf-8") if rp.exists() else ""
    return {"schema": "lgd-lab-response/0.1", "request_id": request_id, "instrument": "ORB",
            "state": "answered", "created_at": _now(), "outcome": _heading(reply),
            "probe_kind": data.get("kind"), "matched_cards": data.get("matched_cards", []),
            "answer_excerpt": reply[:1200], "artifact_dir": str(out).replace("\\", "/"),
            "note": "Copied from local ORB probe output. Not a review, not a verdict, not a certification."}


# Prototype guard only: these two presets are the only AITB presets this v0 will run by default.
# This is NOT a sandbox. Arbitrary presets execute local commands; do not open them to strangers.
SAFE_AITB_PRESETS = {"demo", "selftest"}


def run_aitb(preset, request_id, offline=True, allow_any=False, timeout_s=30, artifacts_dir=None):
    if not preset or not re.match(r"^[A-Za-z0-9_.-]+$", preset) or preset.startswith("-"):
        raise ValueError("AITB request needs a safe preset name (e.g. demo)")
    if not allow_any and preset not in SAFE_AITB_PRESETS:
        raise ValueError("v0 guard: AITB preset %r is not in safe allowlist (only demo/selftest); pass allow_any/--allow-any for local use after you trust the preset" % preset)
    try:
        timeout_s = max(1, min(60, int(timeout_s)))
    except (TypeError, ValueError):
        timeout_s = 30
    server = _aitb()
    # Light guard, NOT a sandbox: a fresh working directory + bounded timeout + offline flag.
    workdir = Path(artifacts_dir or (HERE / "artifacts")) / (request_id + "-aitb")
    workdir.mkdir(parents=True, exist_ok=True)
    r = server.aitb_run({"preset": preset, "offline": bool(offline), "max_items": 10,
                         "cwd": str(workdir), "timeout_s": timeout_s})
    if "error" in r:
        raise RuntimeError("AITB error: " + json.dumps(r["error"], ensure_ascii=False))
    return {"schema": "lgd-lab-response/0.1", "request_id": request_id, "instrument": "AITB",
            "state": "answered", "created_at": _now(), "preset": preset,
            "exit_code": r.get("exit_code"), "counts": r.get("counts"),
            "negative_control_items": r.get("negative_control_items"),
            "items": r.get("items", [])[:10], "workdir": str(workdir).replace("\\", "/"),
            "timeout_s": timeout_s, "offline": bool(offline),
            "note": "Copied from local AITB run. Not a certification; AITB FAIL/SKIP/BLOCKED are not folded into PASS. Fresh workdir + timeout is a light guard, not a sandbox."}


# Official Python 3.13 Alpine digest used as the build base (2026-12-21):
# 28 apk packages, 4 Alpine:v3.25 OSV records (busybox 1.38.0-r9). The runnable
# image below is that base plus busybox/busybox-binsh 1.38.0-r13; it has 0 OSV
# querybatch hits on the 28-package inventory and is distributed as the release
# asset `LGD-LAB-SANDBOX-IMAGE-busybox-r13-20261221.tar.gz`.
# Docker Hub tags/image IDs are not stable; this image ID is pinned content.
SANDBOX_BASE_IMAGE = "python:3.13-alpine@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e"
SANDBOX_IMAGE_ID = "sha256:0e638a7bb497ad2f6bbcfc65b5a639fb32f0db1a6ae68a89ce8f89adf15aedbc"
DEFAULT_DOCKER_IMAGE = SANDBOX_IMAGE_ID
DOCKER_IMAGE = os.environ.get("LAB_DOCKER_IMAGE", DEFAULT_DOCKER_IMAGE)
AITB_SRC = Path(os.environ.get("LAB_AITB_SRC", str(HERE.parent / "aitb-current-20261219")))
_DOCKER_COPY_RUN = ("import sys,os,shutil; shutil.copytree('/src','/work/aitb'); "
                    "os.chdir('/work/aitb'); sys.path.insert(0,'/work/aitb'); "
                    "from aitb_bench.core import main; main()")


def docker_available():
    try:
        p = subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        return p.returncode == 0 and bool((p.stdout or "").strip())
    except (OSError, subprocess.TimeoutExpired):
        return False


def image_is_pinned(ref):
    """True for a full image ID or name@sha256 digest; false for any tag."""
    return bool(re.fullmatch(r"sha256:[0-9a-f]{64}", ref or "") or
                re.fullmatch(r"[^\s]+@sha256:[0-9a-f]{64}", ref or ""))


def docker_base_args(extra_before_image=None):
    """Common hardened pilot flags + interpreter command prefix.

    No daemon call. No source mount here; callers append their own short
    `python -c` expression after this list. The policy is deliberately narrow:
    digest-pinned image, no network, read-only root, tmpfs work, non-root uid,
    all caps dropped, no-new-privileges, IPC off, and pid/memory/CPU/file limits.
    The Docker default seccomp profile is left in place (not disabled).
    """
    return [
        "docker", "run", "--rm", "--pull=never",
        "--network=none", "--ipc=none", "--read-only",
        "--tmpfs", "/work:rw,mode=1777,nosuid,nodev,size=64m",
        "--tmpfs", "/tmp:rw,mode=1777,nosuid,nodev,size=16m",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
        "--pids-limit", "64", "--memory", "256m", "--memory-swap", "256m", "--cpus", "1",
        "--ulimit", "nofile=256:256", "--ulimit", "nproc=64:64",
        "-u", "65534:65534",
        "-e", "PYTHONDONTWRITEBYTECODE=1",
        "-e", "PYTHONUNBUFFERED=1", "-e", "AITB_RUNS=/work/runs",
        *(extra_before_image or []),
        "-w", "/work", DOCKER_IMAGE, "python", "-c",
    ]


def docker_command(preset):
    """Build the hardened AITB preset command. No daemon call; safe to unit-test."""
    return docker_base_args([
        "-v", "%s:/src:ro" % str(AITB_SRC).replace("\\", "/"),
    ]) + [_DOCKER_COPY_RUN, "--json", preset]


def run_aitb_docker(preset, request_id, timeout_s=30, allow_any=False):
    """Run an allowlisted AITB preset inside a constrained Docker container.

    Real container boundary for this demo (no network, read-only root, tmpfs work,
    non-root, cap-drop, pids/mem/cpu limits), but still a pilot, not a hardened
    multi-tenant sandbox. Uses the local pinned Alpine busybox-r13 image ID.
    """
    if not preset or not re.match(r"^[A-Za-z0-9_.-]+$", preset) or preset.startswith("-"):
        raise ValueError("AITB request needs a safe preset name (e.g. demo)")
    if not allow_any and preset not in SAFE_AITB_PRESETS:
        raise ValueError("v0 guard: AITB preset %r is not in safe allowlist (only demo/selftest)" % preset)
    try:
        timeout_s = max(1, min(60, int(timeout_s)))
    except (TypeError, ValueError):
        timeout_s = 30
    if not AITB_SRC.is_dir():
        raise RuntimeError("AITB source not found: %s" % AITB_SRC)
    if not image_is_pinned(DOCKER_IMAGE):
        raise RuntimeError("LAB_DOCKER_IMAGE must be content-addressed (sha256:<image-id> or name@sha256:<digest>); refusing an unpinned tag")
    cmd = docker_command(preset)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout_s + 30)
    except FileNotFoundError:
        raise RuntimeError("docker executable not found; use the local runner or pass --sandbox only where Docker exists")
    except subprocess.TimeoutExpired:
        raise RuntimeError("docker sandbox run timed out")
    items = None
    for line in reversed((p.stdout or "").splitlines()):
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            try:
                v = json.loads(s)
            except json.JSONDecodeError:
                continue
            if isinstance(v, list):
                items = v
                break
    if items is None:
        raise RuntimeError("docker sandbox produced no item JSON (rc=%s): %s" % (p.returncode, (p.stderr or p.stdout)[-500:]))
    counts = dict(Counter(str(i.get("status", "UNKNOWN")) for i in items))
    verdict = ""
    for line in (p.stdout or "").splitlines():
        if line.strip().startswith("VERDICT:"):
            verdict = line.strip(); break
    return {"schema": "lgd-lab-response/0.1", "request_id": request_id, "instrument": "AITB",
            "preset": preset, "state": "answered", "created_at": _now(), "mode": "docker",
            "exit_code": p.returncode, "counts": counts,
            "negative_control_items": sum(1 for i in items if i.get("negative_control")),
            "items": items[:10], "verdict_line": verdict[:200], "image": DOCKER_IMAGE,
            "timeout_s": timeout_s, "offline": True,
            "image_digest_pinned": True,
            "limits": ["network none", "ipc none", "read-only root", "tmpfs /work 64m",
                       "tmpfs /tmp 16m", "uid 65534", "cap-drop ALL",
                       "no-new-privileges", "pids 64", "memory 256m", "cpus 1",
                       "nofile 256", "nproc 64", "docker default seccomp left enabled"],
            "note": "Docker container run of AITB demo/selftest (pilot). Not a certification; not a hardened multi-tenant sandbox. No arbitrary preset; allowlist only. See THREAT-MODEL."}


def run_rfc9162(request_id):
    r = rfc9162_run()
    agree = r["agree"] == r["total"] and r["total"] == 5
    return {"schema": "lgd-lab-response/0.1", "request_id": request_id, "instrument": "ORB",
            "state": "answered", "created_at": _now(), "mode": "rfc9162-inclusion",
            "spec_id": "SPEC-20261220-0001", "outcome": "AGREE" if agree else "DISAGREE",
            "counts": {"agree": r["agree"], "disagree": r["total"] - r["agree"], "total": r["total"]},
            "items": r["items"],
            "note": "Bounded test SPEC-20261220-0001 over the five RFC 9162 vectors. Same-operator local run; not a certification."}


def run_request(request, responses=None, orb_out=None, allow_any=False, sandbox=False):
    """request: parsed request dict or path; returns the written response path."""
    if not isinstance(request, dict):
        request = json.loads(Path(request).read_text(encoding="utf-8"))
    errs = validate_request(request)
    if errs:
        raise ValueError("; ".join(errs))
    rid = request["request_id"]
    inst = request.get("requested_instrument")
    if inst == "ORB":
        if request.get("spec_id") == "SPEC-20261220-0001":
            resp = run_rfc9162(rid)
        else:
            resp = run_orb(request.get("claim", ""), rid, orb_out or (HERE / "artifacts"))
    elif inst == "AITB":
        if sandbox:
            resp = run_aitb_docker(request.get("preset", ""), rid,
                                   timeout_s=request.get("timeout_s", 30), allow_any=allow_any)
        else:
            resp = run_aitb(request.get("preset", ""), rid, allow_any=allow_any,
                            timeout_s=request.get("timeout_s", 30))
    else:
        raise ValueError("requested_instrument must be ORB or AITB")
    rdir = Path(responses) if responses else RESPONSES
    rdir.mkdir(parents=True, exist_ok=True)
    p = rdir / (rid + ".json")
    p.write_text(json.dumps(resp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("request", help="a queued request JSON path")
    ap.add_argument("--responses", default=None)
    ap.add_argument("--orb-out", default=None)
    ap.add_argument("--allow-any", action="store_true", help="local trusted use only: allow non-allowlisted AITB presets")
    ap.add_argument("--sandbox", action="store_true", help="AITB only: run in the Docker container pilot (not a hardened sandbox)")
    a = ap.parse_args(argv)
    p = run_request(a.request, a.responses, a.orb_out, allow_any=a.allow_any, sandbox=a.sandbox)
    print("response:", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
