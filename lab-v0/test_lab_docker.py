"""Docker sandbox path tests (skip when Docker is unavailable on this machine)."""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_runner
import sandbox_probes

pytestmark = pytest.mark.skipif(not lab_runner.docker_available(), reason="Docker daemon not available")


def test_docker_demo_returns_three_passes_with_container_limits():
    r = lab_runner.run_aitb_docker("demo", "REQ-20261219-DOCKER", timeout_s=30)
    assert r["mode"] == "docker"
    assert r["exit_code"] == 0
    assert r["counts"] == {"PASS": 3}
    assert r["negative_control_items"] == 0
    assert "network none" in r["limits"]
    assert r["image"]


def test_docker_selftest_keeps_three_expected_failures_visible():
    r = lab_runner.run_aitb_docker("selftest", "REQ-20261219-DOCKER", timeout_s=30)
    assert r["counts"].get("FAIL") == 3
    assert r["counts"].get("PASS") == 1
    assert r["negative_control_items"] == 3


def test_docker_refuses_a_preset_outside_the_allowlist():
    with pytest.raises(ValueError):
        lab_runner.run_aitb_docker("w3c-aiam", "REQ-20261219-DOCKER")


def test_run_request_sandbox_flag_writes_a_docker_mode_response(tmp_path):
    req = json.loads((HERE / "lab-request-example.json").read_text(encoding="utf-8"))
    req["request_id"] = "REQ-20261219-7777"
    p = lab_runner.run_request(req, responses=tmp_path, sandbox=True)
    r = json.loads(p.read_text(encoding="utf-8"))
    assert r["mode"] == "docker"
    assert r["instrument"] == "AITB" and r["counts"] == {"PASS": 3}


def test_sandbox_boundary_probes_all_hold_in_the_hardened_container():
    r = sandbox_probes.probe()
    assert r["all_expected"] is True, r["checks"]
    assert r["checks"]["no_external_tcp_connection"] is True
    assert r["checks"]["rootfs_write_blocked"] is True
    assert r["checks"]["zero_cap_eff"] is True


def test_sandbox_stress_probes_short_repeated_cycles_hold():
    p = subprocess.run([sys.executable, str(HERE / "sandbox_stress_probes.py"),
                        "--cycles", "3", "--json"], capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["ok"] is True
    assert out["summary"]["cycle_count"] == 3
    assert out["summary"]["errors"] == []
