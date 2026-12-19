#!/usr/bin/env python3
"""Lab Author Ticket v0 — where a free-text test_design goes before it can be executed.

It creates a draft ticket with the questions an author must answer. It never
creates an executable test and never edits lab-catalog.json.
"""
from __future__ import annotations
import argparse
import datetime
import json
from pathlib import Path

import lab_plan
import nine_voice_lab

HERE = Path(__file__).resolve().parent
TICKETS = HERE / "author-tickets"
QUESTIONS = [
    "positive_case: what input should be accepted?",
    "negative_control: what mutation must make the checker fail?",
    "oracle: which exact verdict/output counts as pass or fail?",
    "scope: which claim does this test cover, and which does it not cover?",
    "stop_condition: what makes the run invalid rather than merely failing?",
    "registration: which existing lab-catalog execution covers this, or who authors the new bounded test?",
]


def build(req):
    plan = lab_plan.build(req)
    rid = req.get("request_id", "unidentified")
    return {
        "schema": "lgd-lab-author-ticket/0.1",
        "ticket_id": "AT-" + (rid[4:] if rid.startswith("REQ-") else rid),
        "request_id": rid,
        "created_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "status": "draft_needs_author",
        "instrument": req.get("requested_instrument"),
        "claim": req.get("claim"),
        "test_design": req.get("test_design", ""),
        "route_seats": plan["route"]["seats"],
        "lex_gate_blocked": plan["route"]["lex_gate_blocked"],
        "current_execution": plan["execution"]["execution_id"],
        "current_execution_scope": plan["execution"]["scope"],
        "current_execution_available": plan["execution"]["available"],
        "questions_for_author": QUESTIONS,
        "must_not": ["do not run test_design as a command", "do not edit expected values without sign-off",
                      "do not mark executable until a bounded spec is registered and reviewed"],
        "note": "A ticket is not an approved test. It becomes a bounded test only through lab-catalog.json and review.",
    }


def render_md(t):
    lines = ["# Author ticket %s" % t["ticket_id"], "",
             "- request: `%s`" % t["request_id"],
             "- status: **%s**" % t["status"],
             "- current execution: %s — %s" % (t["current_execution"] or "none", t.get("current_execution_scope") or ""),
             "- seats: %s" % ", ".join(t["route_seats"]), "",
             "Claim: " + str(t.get("claim")), "",
             "## Test design as given", "", str(t.get("test_design") or "(none)"), "",
             "## Questions the author must answer"]
    lines += ["%d. %s" % (i + 1, q) for i, q in enumerate(t["questions_for_author"])]
    lines += ["", "## Must not"] + ["- " + x for x in t["must_not"]]
    lines += ["", "A ticket is not an approved test; no command is executed from this file."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("request")
    ap.add_argument("--out", default=str(TICKETS))
    a = ap.parse_args()
    req = json.loads(Path(a.request).read_text(encoding="utf-8"))
    t = build(req)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / (t["ticket_id"] + ".json")).write_text(json.dumps(t, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / (t["ticket_id"] + ".md")).write_text(render_md(t), encoding="utf-8")
    print("ticket:", out / (t["ticket_id"] + ".json"), "|", t["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
