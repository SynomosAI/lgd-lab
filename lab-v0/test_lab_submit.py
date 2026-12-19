"""Tests for the Lab Request v0 intake. Run: python -m pytest test_lab_submit.py -q."""
from __future__ import annotations
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_submit


def _example():
    return json.loads((HERE / "lab-request-example.json").read_text(encoding="utf-8"))


def test_example_request_is_valid():
    assert lab_submit.validate(_example()) == []


def test_submit_writes_a_queued_request_not_a_verdict(tmp_path):
    p = lab_submit.submit(_example(), dest=tmp_path)
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["state"] == "queued"
    assert d["answer_report_id"] is None
    assert "No automatic runner" in d["note"]
    assert d["request_id"].startswith("REQ-")


def test_two_submissions_get_distinct_ids(tmp_path):
    p1 = lab_submit.submit(_example(), dest=tmp_path)
    p2 = lab_submit.submit(_example(), dest=tmp_path)
    assert p1 != p2
    assert json.loads(p1.read_text(encoding="utf-8"))["request_id"] != json.loads(p2.read_text(encoding="utf-8"))["request_id"]


def test_empty_evidence_is_rejected():
    req = _example(); req["evidence"] = []
    assert any("evidence" in e for e in lab_submit.validate(req))
    with pytest.raises(ValueError):
        lab_submit.submit(req, dest=HERE / "unused_should_not_be_written")


def test_short_claim_and_wrong_instrument_are_rejected():
    req = _example(); req["claim"] = "too short"; req["requested_instrument"] = "OTHER"
    errs = lab_submit.validate(req)
    assert any("claim" in e for e in errs)
    assert any("requested_instrument" in e for e in errs)


def test_existing_requests_are_valid():
    for f in sorted((HERE / "requests").glob("*.json")):
        assert lab_submit.validate(json.loads(f.read_text(encoding="utf-8"))) == []
