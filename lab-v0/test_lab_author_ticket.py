"""Tests for the free-text test_design → author ticket path."""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_author_ticket


def _req():
    return json.loads((HERE / "lab-request-ninevoice-example.json").read_text(encoding="utf-8"))


def test_ticket_is_a_draft_with_the_six_questions():
    t = lab_author_ticket.build(_req())
    assert t["ticket_id"] == "AT-20261219-0003"
    assert t["status"] == "draft_needs_author"
    assert len(t["questions_for_author"]) == 6
    assert any("negative_control" in q for q in t["questions_for_author"])
    assert "do not run test_design as a command" in t["must_not"]


def test_ticket_preserves_the_design_without_creating_a_test():
    before = json.loads((HERE / "lab-catalog.json").read_text(encoding="utf-8"))
    t = lab_author_ticket.build(_req())
    after = json.loads((HERE / "lab-catalog.json").read_text(encoding="utf-8"))
    assert before == after
    assert t["test_design"] == _req()["test_design"]
    assert t["current_execution"] == "aitb.selftest"
    assert "does NOT evaluate" in t["current_execution_scope"]
