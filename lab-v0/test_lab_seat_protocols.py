"""Checks for the nine-seat start/output/stop protocol."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load():
    return json.loads((HERE / "seat-protocols.json").read_text(encoding="utf-8"))


def test_protocol_covers_exactly_the_nine_roster_ids():
    p = _load()
    roster = json.loads((HERE / "nine-voices.json").read_text(encoding="utf-8"))
    ids = {a["id"] for a in roster["ambassadors"]}
    assert set(p["seats"]) == ids


def test_every_seat_has_trigger_output_and_stop():
    for sid, s in _load()["seats"].items():
        assert s.get("trigger"), sid
        assert s.get("must_return"), sid
        assert s.get("stops_when"), sid


def test_no_seat_protocol_grants_approval_or_human_signature():
    for sid, s in _load()["seats"].items():
        blob = json.dumps(s, ensure_ascii=False).lower()
        assert "sign-for-holder" not in blob
        # approval/own-witness are only ever negative in the roster; protocol text should not list them as actions
        assert "approve" not in " ".join(s.get("does", [])).lower()
        assert "mark-witness" not in " ".join(s.get("does", [])).lower()
