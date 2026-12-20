#!/usr/bin/env python3
"""One-shot resource-limit probes for the hardened LGD Lab Docker pilot.

Three separate containers, same docker_base_args() flags/no network/no source mount:
  disk   — try to write >64MB into the 64m /work tmpfs (expect ENOSPC)
  memory — try to allocate 300MB under --memory 256m (expect MemoryError/OOM kill)
  pids   — try to fork 100 sleeping children under --pids-limit 64 (expect EAGAIN)
These are finite boundary probes, not a sustained stress test or a security proof.
Run: python lab-v0/sandbox_resource_probes.py [--json]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_runner  # noqa: E402

MARK = "LAB_RESOURCE_PROBE_JSON="

DISK_CODE = r'''
import json
n = 0
err = None
try:
    with open("/work/fill.bin", "wb") as f:
        while n < 200 * 1024 * 1024:
            n += f.write(b"x" * 1048576)
            f.flush()
except OSError as e:
    err = e.errno
print("LAB_RESOURCE_PROBE_JSON=" + json.dumps({"written_bytes": n, "errno": err}))
'''

MEM_CODE = r'''
import json
try:
    b = bytearray(300 * 1024 * 1024)
    # bytearray is lazily zero-filled (copy-on-write zero page). Touch one byte
    # per page so the cgroup memory limit actually sees committed pages.
    for i in range(0, len(b), 4096):
        b[i] = 1
    print("LAB_RESOURCE_PROBE_JSON=" + json.dumps({"result": "allocated", "bytes": len(b)}))
except MemoryError:
    print("LAB_RESOURCE_PROBE_JSON=" + json.dumps({"result": "MemoryError"}))
'''

PID_CODE = r'''
import json, os, signal, time
kids = []
err = None
try:
    for i in range(100):
        pid = os.fork()
        if pid == 0:
            time.sleep(30)
            os._exit(0)
        kids.append(pid)
except OSError as e:
    err = e.errno
print("LAB_RESOURCE_PROBE_JSON=" + json.dumps({"spawned": len(kids), "errno": err}), flush=True)
for p in kids:
    try:
        os.kill(p, signal.SIGKILL)
    except OSError:
        pass
    try:
        os.waitpid(p, 0)
    except OSError:
        pass
'''


def _run(code, timeout=45):
    if not lab_runner.image_is_pinned(lab_runner.DOCKER_IMAGE):
        raise RuntimeError("refusing unpinned Docker image for resource probe")
    p = subprocess.run(lab_runner.docker_base_args() + [code], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout)
    parsed = None
    for line in reversed((p.stdout or "").splitlines()):
        if line.startswith(MARK):
            parsed = json.loads(line[len(MARK):])
            break
    return {"returncode": p.returncode, "parsed": parsed, "stderr_tail": (p.stderr or "")[-300:]}


def probe_disk():
    r = _run(DISK_CODE, timeout=60)
    d = r.get("parsed") or {}
    r["expected_enospc"] = (d.get("errno") == 28 and 0 < d.get("written_bytes", 0) <= 64 * 1024 * 1024)
    return r


def probe_memory():
    r = _run(MEM_CODE, timeout=60)
    d = r.get("parsed") or {}
    r["expected_limit"] = (r["returncode"] in (137, -9)) or d.get("result") == "MemoryError"
    return r


def probe_pids():
    r = _run(PID_CODE, timeout=90)
    d = r.get("parsed") or {}
    # `spawned` is below the total pids limit because parent/shell overhead counts too.
    r["expected_eagain"] = (d.get("errno") is not None and 0 < d.get("spawned", 0) < 64)
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run one-shot disk/memory/pids limit probes")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out = {"schema": "lgd-lab-resource-probe/0.1", "image": lab_runner.DOCKER_IMAGE,
           "disk": probe_disk(), "memory": probe_memory(), "pids": probe_pids(),
           "scope": "one-shot finite probes; not sustained stress, not a security proof"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for k in ("disk", "memory", "pids"):
            print(k, json.dumps(out[k], ensure_ascii=False))
    return 0 if all(out[k].get("expected_" + {"disk":"enospc","memory":"limit","pids":"eagain"}[k])
                    for k in ("disk", "memory", "pids")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
