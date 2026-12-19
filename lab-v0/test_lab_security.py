"""Security/robustness checks for the Lab v0 prototypes."""
from __future__ import annotations
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_submit
import lab_runner


def _req(instrument="ORB"):
    d = json.loads((HERE / "lab-request-example.json").read_text(encoding="utf-8"))
    d["requested_instrument"] = instrument
    d["request_id"] = "REQ-20261219-8888"
    return d


def test_request_id_path_traversal_is_rejected_by_intake_and_runner(tmp_path):
    req = _req()
    req["request_id"] = "REQ-../../escape"
    errs = lab_submit.validate(req)
    assert any("request_id" in e for e in errs)
    with pytest.raises(ValueError):
        lab_runner.run_request(req, responses=tmp_path, orb_out=tmp_path)
    assert not (tmp_path / "escape.json").exists()


def test_runner_does_not_accept_a_request_that_intake_would_reject(tmp_path):
    req = _req()
    req["evidence"] = []
    with pytest.raises(ValueError):
        lab_runner.run_request(req, responses=tmp_path, orb_out=tmp_path)


def test_claim_and_evidence_size_limits(tmp_path):
    req = _req()
    req["claim"] = "x" * 4001
    assert any("claim" in e for e in lab_submit.validate(req))
    req = _req(); req["evidence"] = ["x" * 2049]
    assert any("evidence" in e for e in lab_submit.validate(req))


def test_preset_name_path_traversal_is_rejected(tmp_path):
    req = _req("AITB"); req["preset"] = "../../evil"
    with pytest.raises(ValueError):
        lab_runner.run_request(req, responses=tmp_path)


def test_timeout_is_clamped_and_request_cannot_choose_cwd(tmp_path):
    req = _req("AITB"); req["preset"] = "demo"; req["timeout_s"] = 9999
    req["cwd"] = str(tmp_path)
    p = lab_runner.run_request(req, responses=tmp_path)
    r = json.loads(p.read_text(encoding="utf-8"))
    assert r["timeout_s"] == 60
    assert Path(r["workdir"]).resolve().is_relative_to((HERE / "artifacts").resolve())
