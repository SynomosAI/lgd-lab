#!/usr/bin/env python3
"""Short repeated resource cycles inside one hardened container.

This is a finite soak-style check (memory/disk/fork cycles), not a long-duration
stress test or a security proof. Same docker_base_args() as the other probes:
network none, read-only root, uid 65534, caps dropped, pids 64, 256MB total RAM+swap.
Run: python lab-v0/sandbox_stress_probes.py [--cycles 10]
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

MARK = "LAB_STRESS_PROBE_JSON="
CONTAINER_CODE = r'''
import gc, json, os, shutil, time
cycles = int(os.environ.get("LGD_STRESS_CYCLES", "10"))
out = {"cycles": [], "errors": []}
start = time.monotonic()
for i in range(cycles):
    try:
        chunk = bytearray(32 * 1024 * 1024)
        for j in range(0, len(chunk), 4096):
            chunk[j] = 1
        del chunk
        gc.collect()
        with open("/work/stress.bin", "wb") as f:
            f.write(b"z" * (4 * 1024 * 1024))
        os.unlink("/work/stress.bin")
        gc.collect()
        if i % 2 == 0:
            kids = []
            for _ in range(30):
                p = os.fork()
                if p == 0:
                    time.sleep(0.05)
                    os._exit(0)
                kids.append(p)
            for p in kids:
                os.waitpid(p, 0)
    except Exception as e:
        out["errors"].append({"cycle": i, "type": type(e).__name__, "errno": getattr(e, "errno", None)})
        break
    memory_current = int(open("/sys/fs/cgroup/memory.current").read().strip())
    st = os.statvfs("/work")
    out["cycles"].append({"i": i, "memory_current": memory_current,
                          "work_used": (st.f_blocks - st.f_bfree) * st.f_frsize})
try:
    out["memory_peak"] = int(open("/sys/fs/cgroup/memory.peak").read().strip())
except OSError:
    out["memory_peak"] = None
out["memory_events"] = open("/sys/fs/cgroup/memory.events").read().strip()
out["elapsed_s"] = round(time.monotonic() - start, 3)
print("LAB_STRESS_PROBE_JSON=" + json.dumps(out))
'''


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cycles", type=int, default=10)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not lab_runner.image_is_pinned(lab_runner.DOCKER_IMAGE):
        raise RuntimeError("refusing unpinned Docker image for stress probe")
    env = ["-e", "LGD_STRESS_CYCLES=%d" % a.cycles]
    cmd = lab_runner.docker_base_args(env) + [CONTAINER_CODE]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=max(120, a.cycles * 20))
    parsed = None
    for line in reversed((p.stdout or "").splitlines()):
        if line.startswith(MARK):
            parsed = json.loads(line[len(MARK):])
            break
    out = {"schema": "lgd-lab-stress-probe/0.1", "image": lab_runner.DOCKER_IMAGE,
           "cycles_requested": a.cycles, "returncode": p.returncode,
           "parsed": parsed, "stderr_tail": (p.stderr or "")[-300:]}
    if parsed:
        cycles = parsed.get("cycles", [])
        out["ok"] = (p.returncode == 0 and len(cycles) == a.cycles and not parsed.get("errors")
                     and all(c.get("memory_current", 0) < 200 * 1024 * 1024 for c in cycles)
                     and all(c.get("work_used", 0) < 8 * 1024 * 1024 for c in cycles))
        out["summary"] = {"cycle_count": len(cycles), "errors": parsed.get("errors"),
                          "max_memory_current": max((c.get("memory_current", 0) for c in cycles), default=None),
                          "max_work_used": max((c.get("work_used", 0) for c in cycles), default=None),
                          "memory_peak": parsed.get("memory_peak")}
    else:
        out["ok"] = False
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(out, ensure_ascii=False))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
