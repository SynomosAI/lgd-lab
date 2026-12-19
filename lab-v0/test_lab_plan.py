"""Tests for Lab Plan v0 and its closed execution catalogue."""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_plan


def _req():
    return json.loads((HERE / "lab-request-ninevoice-example.json").read_text(encoding="utf-8"))


def test_example_plan_has_a_registered_execution_and_keeps_design_draft_only():
    d = lab_plan.build(_req())
    assert d["execution"]["execution_id"] == "aitb.selftest"
    assert d["execution"]["available"] is True
    assert "does NOT evaluate" in d["execution"]["scope"]
    assert d["test_design"]["status"] == "recorded_not_executed"
    assert "not compile free text" in d["test_design"]["note"]


def test_unregistered_preset_is_not_marked_executable():
    r = _req(); r["preset"] = "new-test"
    d = lab_plan.build(r)
    assert d["execution"]["available"] is False
    assert d["execution"]["execution_id"] is None
    assert "no registered execution" in d["execution"]["reason_if_unavailable"]


def test_orb_uses_the_only_registered_orb_execution():
    r = _req(); r["requested_instrument"] = "ORB"; r.pop("preset", None)
    d = lab_plan.build(r)
    assert d["execution"]["execution_id"] == "orb.probe"
    assert "not a verdict" in d["execution"]["scope"]


def test_lex_block_makes_the_plan_unavailable():
    r = _req(); r["claim"] = "This says 全面超越 and 已认证 about the bench"
    d = lab_plan.build(r)
    assert d["route"]["lex_gate_blocked"] is True
    assert d["execution"]["available"] is False
    assert "lex gate blocked" in d["execution"]["reason_if_unavailable"]
