#!/usr/bin/env python3
"""Nine-voice routing for a Lab Request v0 (prototype).

Reads the frozen roster in nine-voices.json (verbatim copy of ORB ambassadors.json).
The route is deterministic: base seats (didaskalos -> map, krites -> run, lex -> wording)
plus domain seats selected by domain_hints / claim / test_design keywords.
No seat is given the right to approve, change-expected, or sign for a human.
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
VOICES = HERE / "nine-voices.json"

# keyword -> seat ids; most specific first is not needed because all matches are kept.
RULES = [
    ("medical", ["medical"]),
    ("medxpert", ["medical"]),
    ("medical device", ["medical"]),
    ("医疗器械", ["medical"]),
    ("clinical", ["medical"]),
    ("itu", ["itu"]), ("fg-tida", ["itu"]), ("fg tida", ["itu"]), ("itu-t", ["itu"]),
    ("w3c", ["w3c"]), ("did", ["w3c"]), ("verifiable credential", ["w3c"]), ("vc", ["w3c"]),
    ("witness", ["witness"]), ("见证", ["witness"]), ("third-party", ["witness"]), ("第三方", ["witness"]),
    ("charter", ["nomos"]), ("vote", ["nomos"]), ("quorum", ["nomos"]), ("章程", ["nomos"]), ("投票", ["nomos"]),
    ("core-lock", ["core"]), ("core lock", ["core"]), ("invariant", ["core"]), ("骨架", ["core"]),
    ("acceptance", ["ops"]), ("ci ", ["ops"]), ("回归", ["ops"]), ("acceptance.py", ["ops"]),
]

BASE = ["didaskalos", "ops", "lex"]


def roster():
    return json.loads(VOICES.read_text(encoding="utf-8"))


def _text(req):
    parts = [str(req.get("claim", "")), str(req.get("test_design", "")), str(req.get("notes", ""))]
    hints = req.get("domain_hints") or []
    if isinstance(hints, list):
        parts += [str(x) for x in hints]
    return " \n ".join(parts)


def route(req):
    d = roster()
    by_id = {a["id"]: a for a in d["ambassadors"]}
    text = _text(req).lower()
    matches = {}
    for kw, ids in RULES:
        if kw.lower() in text:
            for sid in ids:
                matches.setdefault(sid, []).append(kw)
    selected = list(BASE)
    for sid in by_id:  # stable roster order after the base three
        if sid in matches and sid not in selected:
            selected.append(sid)
    seats = []
    for sid in selected:
        a = by_id[sid]
        seats.append({"id": sid, "name": a.get("name"), "slug": a.get("slug"),
                      "domain": a.get("domain"), "duty": a.get("duty"),
                      "may": a.get("may"), "may_not": a.get("may_not"),
                      "triggered_by": matches.get(sid, ["base"] if sid in BASE else [])})
    banned = d.get("voice_rules", {}).get("banned_phrases", [])
    hits = [b for b in banned if b and b in _text(req)]
    return {
        "schema": "lgd-lab-routing/0.1",
        "request_id": req.get("request_id"),
        "mode": "deterministic prototype routing; not an LLM review and not an approval",
        "seats": seats,
        "lex_gate": {"blocked": bool(hits), "hits": hits,
                     "meaning": "banned phrases found in the request text; a seat must refuse that wording, not soften it"},
        "constraints": ["any outward seat text must carry AI-AMBASSADOR stamp",
                        "no seat approves, signs for a human, changes expected values, or counts an AI as third-party witness",
                        "human counter-sign stays blank until a natural person signs"],
        "has_test_design": bool(str(req.get("test_design", "")).strip()),
        "test_design_supported": "routing records it; execution still only uses the allowlisted AITB presets / ORB probe. No arbitrary command from test_design is executed.",
    }


def render_md(r):
    lines = ["# Nine-voice routing: %s" % r.get("request_id"), "",
             "> %s" % r.get("mode"), "",
             "| seat | domain | why routed |", "|---|---|---|"]
    for s in r["seats"]:
        lines.append("| %s (`%s`) | %s | %s |" % (s["name"], s["slug"], s["domain"], ", ".join(s["triggered_by"])))
    lines += ["", "Lex gate: **%s**%s" % ("BLOCK" if r["lex_gate"]["blocked"] else "pass",
                                            (" — hits: " + ", ".join(r["lex_gate"]["hits"])) if r["lex_gate"]["hits"] else "")]
    if r.get("has_test_design"):
        lines.append("")
        lines.append("A test design was supplied. Routing recorded it; no arbitrary commands are executed.")
    lines += ["", "Constraints:"] + ["- " + c for c in r["constraints"]]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("request")
    ap.add_argument("--out", default=str(HERE / "routing"))
    a = ap.parse_args()
    req = json.loads(Path(a.request).read_text(encoding="utf-8"))
    r = route(req)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rid = req.get("request_id") or "unidentified"
    if not re.fullmatch(r"REQ-\d{8}-\d{4}", rid):
        rid = "unidentified"
    (out / (rid + ".json")).write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / (rid + ".md")).write_text(render_md(r), encoding="utf-8")
    print("routed:", rid, "|", ", ".join(s["name"] for s in r["seats"]), "| lex", "BLOCK" if r["lex_gate"]["blocked"] else "pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
