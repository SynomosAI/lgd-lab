#!/usr/bin/env python3
"""Lab Plan v0 — bounded plan from a request to one registered execution.

Important: free-text `test_design` is recorded as a draft, not compiled into code.
Only the closed `lab-catalog.json` executions can be marked executable. A plan is
not approval and not a verdict.
"""
from __future__ import annotations
import argparse
import datetime
import json
from pathlib import Path

import nine_voice_lab

HERE = Path(__file__).resolve().parent
CATALOG = HERE / "lab-catalog.json"
PLANS = HERE / "plans"


def load_catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def choose_execution(req):
    cat = load_catalog()["executions"]
    inst = req.get("requested_instrument")
    if inst == "ORB":
        if req.get("spec_id") == "SPEC-20261220-0001" and "rfc9162.inclusion" in cat:
            return "rfc9162.inclusion", cat["rfc9162.inclusion"], None
        return "orb.probe", cat["orb.probe"], None
    if inst == "AITB":
        preset = req.get("preset")
        eid = "aitb." + str(preset)
        if eid in cat:
            return eid, cat[eid], None
        return None, None, "AITB preset %r has no registered execution in lab-catalog.json" % preset
    return None, None, "requested_instrument must be ORB or AITB"


def build(req):
    route = nine_voice_lab.route(req)
    eid, ex, reason = choose_execution(req)
    td = str(req.get("test_design", "")).strip()
    return {
        "schema": "lgd-lab-plan/0.1",
        "request_id": req.get("request_id"),
        "created_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "claim": req.get("claim"),
        "claim_is_not_a_verdict": True,
        "route": {"seats": [s["id"] for s in route["seats"]],
                  "lex_gate_blocked": route["lex_gate"]["blocked"],
                  "lex_gate_hits": route["lex_gate"]["hits"]},
        "execution": {
            "available": eid is not None and not route["lex_gate"]["blocked"],
            "execution_id": eid,
            "mode": ex.get("mode") if ex else None,
            "preset": ex.get("preset") if ex else None,
            "scope": ex.get("scope") if ex else None,
            "reason_if_unavailable": ("lex gate blocked: " + ", ".join(route["lex_gate"]["hits"])) if route["lex_gate"]["blocked"] else reason,
        },
        "test_design": {
            "status": "recorded_not_executed",
            "has_text": bool(td),
            "text": td,
            "note": "v0 does not compile free text into code. To make it executable, an author must register a bounded test in lab-catalog.json; until then this is a draft only.",
        },
        "next_actions": ["human/test author reviews test_design", "if covered: choose a registered execution id", "run through lab_runner (local or --sandbox)", "write a separate response; no approval follows from a run"],
        "not_claimed": ["not an approval", "not a certification", "a smoke/selftest run does not evaluate this claim"],
    }


def render(d):
    e = d["execution"]
    return "\n".join([
        "# Lab plan: %s" % d.get("request_id"), "",
        "Claim: %s" % d.get("claim"), "",
        "Seats: %s" % ", ".join(d["route"]["seats"]), "",
        "Executable now: **%s**%s" % (e["available"], (" — " + e["execution_id"]) if e["execution_id"] else ""),
        ("Scope: " + e["scope"]) if e["scope"] else ("Why unavailable: " + str(e["reason_if_unavailable"])),
        "", "Test design: %s" % ("recorded, NOT executed" if d["test_design"]["has_text"] else "not supplied"),
        d["test_design"]["text"], "",
        "No approval. No certification. " + " ".join(d["not_claimed"]),
    ]) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("request")
    ap.add_argument("--out", default=str(PLANS))
    a = ap.parse_args()
    req = json.loads(Path(a.request).read_text(encoding="utf-8"))
    d = build(req)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rid = req.get("request_id", "unidentified")
    (out / (rid + ".json")).write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / (rid + ".md")).write_text(render(d), encoding="utf-8")
    print("plan:", out / (rid + ".json"), "| executable:", d["execution"]["available"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
