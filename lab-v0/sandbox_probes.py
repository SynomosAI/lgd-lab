#!/usr/bin/env python3
"""Bounded probes inside the same hardened Docker pilot as lab_runner.

It checks observable local boundaries: no external TCP connection, rootfs write
blocked, /work writable, uid/gid 65534, NoNewPrivs=1, zero CapEff, Seccomp=2, and the
reported cgroup/rlimit values. This is a narrow probe, not a security proof:
it does not test kernel escapes, DNS timing, seccomp coverage or sustained load.

Usage: python lab-v0/sandbox_probes.py [--json] [--timeout 45]
Exit 0 only when every expected observation holds.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import lab_runner  # noqa: E402

SCHEMA = "lgd-lab-sandbox-probe/0.1"

PROBE_CODE = r'''
import json, os, resource, socket
out = {}
try:
    s = socket.create_connection(("1.1.1.1", 443), timeout=2)
    s.close()
    out["network_connected"] = True
except OSError as e:
    out["network_connected"] = False
    out["network_error"] = type(e).__name__
try:
    with open("/etc/lab-probe", "w") as f:
        f.write("x")
    out["readonly_blocked"] = False
except OSError as e:
    out["readonly_blocked"] = True
    out["readonly_error"] = type(e).__name__
try:
    with open("/work/lab-probe", "w") as f:
        f.write("ok")
    out["work_writable"] = True
except OSError:
    out["work_writable"] = False
status = open("/proc/self/status").read().splitlines()
out["uid"] = os.getuid()
out["gid"] = os.getgid()
out["no_new_privs"] = any(x.strip() == "NoNewPrivs:\t1" for x in status)
out["cap_eff_zero"] = next((x.split()[1] for x in status if x.startswith("CapEff:")), "") == "0" * 16
out["seccomp_mode"] = next((x.split()[1] for x in status if x.startswith("Seccomp:")), "")
out["nofile"] = list(resource.getrlimit(resource.RLIMIT_NOFILE))
try:
    out["memory_max"] = open("/sys/fs/cgroup/memory.max").read().strip()
except Exception:
    out["memory_max"] = None
try:
    out["pids_max"] = open("/sys/fs/cgroup/pids.max").read().strip()
except Exception:
    out["pids_max"] = None
try:
    out["cpu_max"] = open("/sys/fs/cgroup/cpu.max").read().strip()
except Exception:
    out["cpu_max"] = None
print("LAB_SANDBOX_PROBE_JSON=" + json.dumps(out, sort_keys=True))
'''


def probe():
    if not lab_runner.image_is_pinned(lab_runner.DOCKER_IMAGE):
        raise RuntimeError("refusing unpinned Docker image for sandbox probe")
    cmd = lab_runner.docker_base_args() + [PROBE_CODE]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=45)
    if p.returncode != 0:
        raise RuntimeError("sandbox probe failed rc=%s: %s" % (p.returncode, (p.stderr or p.stdout)[-500:]))
    for line in reversed(p.stdout.splitlines()):
        if line.startswith("LAB_SANDBOX_PROBE_JSON="):
            data = json.loads(line.split("=", 1)[1])
            break
    else:
        raise RuntimeError("sandbox probe produced no JSON: " + p.stdout[-500:])
    checks = {
        "no_external_tcp_connection": data.get("network_connected") is False,
        "rootfs_write_blocked": data.get("readonly_blocked") is True,
        "work_tmpfs_writable": data.get("work_writable") is True,
        "non_root_uid_65534": data.get("uid") == 65534 and data.get("gid") == 65534,
        "no_new_privileges": data.get("no_new_privs") is True,
        "zero_cap_eff": data.get("cap_eff_zero") is True,
        "seccomp_filter_mode_2": data.get("seccomp_mode") == "2",
        "nofile_256": data.get("nofile", [None])[0] == 256,
    }
    return {"schema": SCHEMA, "image": lab_runner.DOCKER_IMAGE,
            "observed": data, "checks": checks, "all_expected": all(checks.values()),
            "scope": "narrow boundary probe only; not a general safety or isolation proof"}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Probe the hardened LGD Lab Docker boundary")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    r = probe()
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        for k, v in r["checks"].items():
            print(("PASS " if v else "FAIL ") + k)
        print(json.dumps(r["observed"], ensure_ascii=False))
        print("all_expected=" + str(r["all_expected"]))
    return 0 if r["all_expected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
