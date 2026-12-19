"""Tests for Lab Runner v0. Run: python -m pytest test_lab_runner.py -q."""
from __future__ import annotations
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_runner


def _req(instrument, **kw):
    d = json.loads((HERE / "lab-request-example.json").read_text(encoding="utf-8"))
    d["requested_instrument"] = instrument
    d["request_id"] = "REQ-20261219-9999"
    d.update(kw)
    return d


def test_aitb_demo_request_returns_counts(tmp_path):
    d = _req("AITB", preset="demo")
    p = lab_runner.run_request(d, responses=tmp_path)
    r = json.loads(p.read_text(encoding="utf-8"))
    assert r["state"] == "answered"
    assert r["instrument"] == "AITB"
    assert r["exit_code"] == 0
    assert r["counts"].get("PASS") == 3
    assert r["negative_control_items"] == 0
    assert r["timeout_s"] == 30 and r["offline"] is True
    assert "REQ-20261219-9999-aitb" in r["workdir"]
    assert Path(r["workdir"]).is_dir()


def test_orb_probe_request_returns_a_heading_not_a_verdict(tmp_path):
    d = _req("ORB")
    p = lab_runner.run_request(d, responses=tmp_path, orb_out=tmp_path)
    r = json.loads(p.read_text(encoding="utf-8"))
    assert r["state"] == "answered"
    assert r["instrument"] == "ORB"
    assert r["outcome"] == "HUMAN"
    assert r["probe_kind"] == "unknown"
    assert "not a review" in r["note"].lower()


def test_runner_rejects_unknown_instrument(tmp_path):
    d = _req("OTHER")
    with pytest.raises(ValueError):
        lab_runner.run_request(d, responses=tmp_path)


def test_aitb_preset_outside_the_v0_allowlist_is_refused(tmp_path):
    d = _req("AITB", preset="w3c-aiam")
    with pytest.raises(ValueError) as e:
        lab_runner.run_request(d, responses=tmp_path)
    assert "allowlist" in str(e.value)


def test_saved_aitb_response_is_marked_as_not_certification():
    p = HERE / "responses" / "REQ-20261219-0002.json"
    assert p.exists()
    r = json.loads(p.read_text(encoding="utf-8"))
    assert r["request_id"] == "REQ-20261219-0002"
    assert r["instrument"] == "AITB" and r["preset"] == "demo"
    assert "not a certification" in r["note"].lower()
