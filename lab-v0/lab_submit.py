#!/usr/bin/env python3
"""Lab Request v0 — the local intake front door for the prototype.

It validates a request and writes a QUEUED request file. It does NOT run a bench,
does NOT answer, and is not a live service. A queued request has no verdict.
"""
from __future__ import annotations
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REQUESTS = HERE / "requests"
SCHEMA = "lgd-lab-request/0.1"
ALLOWED = {"ORB", "AITB"}
REQUEST_ID_RE = re.compile(r"^REQ-\d{8}-\d{4}$")


def validate(req):
    errs = []
    if not isinstance(req, dict):
        return ["request must be a JSON object"]
    if "request_id" in req and (not isinstance(req.get("request_id"), str) or not REQUEST_ID_RE.fullmatch(req["request_id"])):
        errs.append("request_id must match REQ-YYYYMMDD-NNNN (no path separators)")
    if not isinstance(req.get("claim"), str) or len(req.get("claim", "").strip()) < 20:
        errs.append("claim must be a string of at least 20 characters")
    elif len(req.get("claim", "")) > 4000:
        errs.append("claim must be at most 4000 characters")
    ev = req.get("evidence")
    if not isinstance(ev, list) or not ev or len(ev) > 50 or any(not isinstance(x, str) or not x.strip() or len(x) > 2048 for x in ev):
        errs.append("evidence must be 1-50 non-empty strings of at most 2048 chars")
    if req.get("requested_instrument") not in ALLOWED:
        errs.append("requested_instrument must be ORB or AITB")
    td = req.get("test_design")
    if td is not None and (not isinstance(td, str) or len(td) > 8000):
        errs.append("test_design must be a string of at most 8000 chars")
    hints = req.get("domain_hints")
    if hints is not None and (not isinstance(hints, list) or len(hints) > 10 or any(not isinstance(h, str) or len(h) > 64 for h in hints)):
        errs.append("domain_hints must be a list of at most 10 strings (<=64 chars)")
    return errs


def submit(req, dest=None):
    errs = validate(req)
    if errs:
        raise ValueError("; ".join(errs))
    dest = Path(dest) if dest else REQUESTS
    dest.mkdir(parents=True, exist_ok=True)
    day = datetime.date.today().strftime("%Y%m%d")
    n = 1
    while (dest / ("REQ-%s-%04d.json" % (day, n))).exists():
        n += 1
    rid = "REQ-%s-%04d" % (day, n)
    doc = dict(req)
    doc.update({"schema": SCHEMA, "request_id": rid,
                "received_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                "state": "queued", "answer_report_id": None,
                "note": "Queued request only. No automatic runner and no verdict in v0."})
    p = dest / (rid + ".json")
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Auto-route through the nine-seat roster. A route is not an answer or an approval.
    import nine_voice_lab as nv
    route_dir = HERE / "routing" if dest.resolve() == REQUESTS.resolve() else dest / "routing"
    route_dir.mkdir(parents=True, exist_ok=True)
    r = nv.route(doc)
    (route_dir / (rid + ".json")).write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (route_dir / (rid + ".md")).write_text(nv.render_md(r), encoding="utf-8")
    return p


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--request", help="path to a lab-request JSON")
    ap.add_argument("--check", action="store_true", help="validate requests/ files only")
    a = ap.parse_args(argv)
    if a.check:
        errs = []
        for f in sorted(REQUESTS.glob("*.json")):
            e = validate(json.loads(f.read_text(encoding="utf-8")))
            if e:
                errs.append(f.name + ": " + "; ".join(e))
        print("check:", "PASS" if not errs else "FAIL")
        for e in errs:
            print(" -", e)
        return 0 if not errs else 1
    if not a.request:
        ap.print_help()
        return 2
    req = json.loads(Path(a.request).read_text(encoding="utf-8"))
    p = submit(req)
    print("queued:", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
