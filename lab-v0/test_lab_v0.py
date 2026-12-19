"""Tests for the Lab Receipt v0 prototype. Run: python -m pytest test_lab_v0.py -q."""
from __future__ import annotations
import copy
import json
import sys
from pathlib import Path

import jsonschema
import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_v0


def _rs():
    return json.loads(json.dumps(lab_v0.load(), ensure_ascii=False))


def test_receipts_are_valid_against_schema():
    schema = json.loads((HERE / "lab-receipt.schema.json").read_text(encoding="utf-8"))
    rs = lab_v0.load()
    assert len(rs) == 3
    for r in rs:
        jsonschema.validate(r, schema)
    assert lab_v0.check(rs) == []
    assert [r["origin"] for r in rs].count("ORB") == 1
    assert [r["origin"] for r in rs].count("AITB") == 2
    assert any(r["verdict"] == "EXPECTED_RED" for r in rs)


def test_the_wall_keeps_external_receipts_separate_from_samples():
    lab_v0.render(lab_v0.load())
    wall = (HERE / "wall.html").read_text(encoding="utf-8")
    assert "Sample receipts only" in wall
    assert "ORB external receipts" in wall
    assert "bench outside runs: 6" in wall
    assert "sister-repo outside runs: 16" in wall
    assert "pending classification: 1" in wall
    idx = json.loads((HERE / "lab-index.json").read_text(encoding="utf-8"))
    assert idx["stats"]["total"] == 3
    assert idx["external_registry"]["counts"]["bench_outside_run"] == 6
    assert idx["external_registry"]["counts"]["sister_repo_outside_run"] == 16
    assert idx["external_registry"]["counts"]["pending_classification"] == 1
    # stats for the sample remain the sample; external rows are not folded into them
    assert idx["stats"]["same_operator"] == 3


def test_remedies_exist_for_the_two_observed_uc30_reason_codes():
    r = json.loads((HERE / "remedies-v0.json").read_text(encoding="utf-8"))
    assert len(r["codes"]) == 37
    for code in ("STAGE_EVIDENCE_MISSING", "INCLUSION_MISMATCH"):
        assert r["codes"][code]["what_to_change"]["en"]
        assert r["codes"][code]["what_to_change"]["zh"]
    # Five high-value codes are actionable_v1 with a verified ORB command,
    # a JSON field path, and a bounded expected result; the rest stay text-only.
    actionable = sorted(k for k, v in r["codes"].items() if v["kind"] == "actionable_v1")
    assert actionable == sorted([
        "BATCH_ROOT_ABSENT", "BATCH_ROOT_MISMATCH", "CLAIM_TOO_THIN",
        "INCLUSION_PROOF_INVALID", "STAGE_EVIDENCE_MISSING",
    ])
    for code in actionable:
        v = r["codes"][code]
        assert v["next_command"] == "cd <orb-checkout> && python uc30/check_uc30.py <record.json>"
        assert v["where_to_fix"] and v["expected_when_fixed"]
        assert "this only clears this reason" in v["expected_when_fixed"]
    for code, v in r["codes"].items():
        if v["kind"] != "actionable_v1":
            assert v["kind"] == "text_only_v0"
            assert v["next_command"] is None


def test_every_remedy_has_a_fixture_reach_flag():
    r = json.loads((HERE / "remedies-v0.json").read_text(encoding="utf-8"))
    assert all(v.get("has_fixture_reach") is True for v in r["codes"].values())
    need_key = sorted(k for k, v in r["codes"].items() if v.get("requires_key"))
    assert need_key == ["STH_INVALID", "STH_KEY_ID_MISMATCH"]


def test_bench_health_shows_dated_states_including_the_red_branch():
    idx = json.loads((HERE / "lab-index.json").read_text(encoding="utf-8"))
    h = idx.get("bench_health") or {}
    benches = {b["name"]: b for b in h.get("benches", [])}
    assert "ORB" in benches and "AITB" in benches
    orb_results = " | ".join(str(s.get("result")) for s in benches["ORB"]["states"])
    assert "73/73" in orb_results
    assert "66/74" in orb_results
    wall = (HERE / "wall.html").read_text(encoding="utf-8")
    assert "Bench health" in wall and "66/74" in wall


def test_check_rejects_a_maintainer_run_marked_independent():
    rs = _rs()
    rs[0]["independence"]["independent"] = True
    errs = lab_v0.check(rs)
    assert any("independence" in e or "independent" in e for e in errs)


def test_check_rejects_pass_with_nonzero_not_passed():
    rs = _rs()
    rs[0]["counts"]["not_passed"] = 1
    errs = lab_v0.check(rs)
    assert any("not_passed" in e for e in errs)


def test_expected_red_is_not_pass():
    rs = lab_v0.load()
    selftest = [r for r in rs if r["report_id"] == "LAB-20261219-0003"][0]
    assert selftest["verdict"] == "EXPECTED_RED"
    assert selftest["counts"]["FAIL"] == 3
    assert selftest["counts"]["PASS"] == 1
