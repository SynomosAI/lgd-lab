"""Tests for the nine-voice Lab routing prototype."""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import nine_voice_lab
import lab_submit


def _req(**kw):
    d = json.loads((HERE / "lab-request-ninevoice-example.json").read_text(encoding="utf-8"))
    d.update(kw)
    return d


def test_roster_has_nine_distinct_ai_seats_with_limits():
    d = nine_voice_lab.roster()
    assert len(d["ambassadors"]) == 9
    assert len({a["id"] for a in d["ambassadors"]}) == 9
    for a in d["ambassadors"]:
        assert a.get("may_not"), a["id"]
        assert "approve" not in [x.lower() for x in a.get("may", [])], a["id"]


def test_default_route_has_map_run_and_wording_seats():
    r = nine_voice_lab.route(_req(claim="x", test_design="", domain_hints=[]))
    ids = [s["id"] for s in r["seats"]]
    assert ids[:3] == ["didaskalos", "ops", "lex"]


def test_domain_keywords_route_to_domain_seats():
    for word, seat in [("medical device", "medical"), ("ITU-T", "itu"), ("W3C DID", "w3c"),
                        ("witness", "witness"), ("vote quorum", "nomos"), ("core-lock", "core")]:
        r = nine_voice_lab.route(_req(claim="A question about " + word, test_design="", domain_hints=[]))
        assert seat in [s["id"] for s in r["seats"]], (word, [s["id"] for s in r["seats"]])


def test_banned_text_sets_the_lex_gate_to_block():
    r = nine_voice_lab.route(_req(claim="This wording says 全面超越 and 已认证 about the bench"))
    assert r["lex_gate"]["blocked"] is True
    assert "全面超越" in r["lex_gate"]["hits"]


def test_submit_auto_creates_routing_and_records_test_design(tmp_path):
    # use the validated example (already has test_design + medical/witness hints)
    req = json.loads((HERE / "lab-request-ninevoice-example.json").read_text(encoding="utf-8"))
    p = lab_submit.submit(req, dest=tmp_path)
    rid = json.loads(p.read_text(encoding="utf-8"))["request_id"]
    rp = tmp_path / "routing" / (rid + ".json")
    assert rp.exists()
    r = json.loads(rp.read_text(encoding="utf-8"))
    assert r["has_test_design"] is True
    ids = [s["id"] for s in r["seats"]]
    assert {"medical", "witness"} <= set(ids)


def test_route_says_no_arbitrary_command_from_design():
    r = nine_voice_lab.route(_req())
    assert "no arbitrary command" in r["test_design_supported"].lower()
