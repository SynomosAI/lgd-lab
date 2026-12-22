#!/usr/bin/env python3
"""Lab Receipt v0 — a small, dependency-free prototype for ORB/AITB receipts + report wall.

Not a service, and not a verdict authority. It normalises two existing run artefacts
(ORB report JSON, AITB run directory) into one receipt shape and renders a static index.
The examples are labelled as examples; they are not external reviews.
"""
from __future__ import annotations
import argparse
import collections
import html
import json
import os
import sys
from pathlib import Path

from receipt_integrity import check_integrity, seal, NotEvaluable

HERE = Path(__file__).resolve().parent
RECEIPTS = HERE / "receipts"
SCHEMA = "lgd-lab-receipt/0.1"
REQUIRED = ["schema", "report_id", "origin", "source_report_id", "subject", "claim",
            "instrument", "environment", "verdict", "counts", "evidence_level",
            "independence", "negative_control", "limitations", "not_claimed", "evidence_refs",
            "integrity"]


def save(receipt):
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    rid = receipt["report_id"]
    if "integrity" not in receipt:
        receipt = seal(receipt)
    (RECEIPTS / (rid + ".json")).write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return RECEIPTS / (rid + ".json")


def decode_orb(path, report_id, claim):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = d.get("cases", [])
    by = collections.Counter(c.get("result", "?") for c in cases if isinstance(c, dict))
    env = d.get("execution_environment") or {}
    rv = d.get("reviewer") or {}
    receipt = {
        "schema": SCHEMA,
        "report_id": report_id,
        "origin": "ORB",
        "source_report_id": d.get("report_id"),
        "source_ref": str(path).replace("\\", "/"),
        "claim": claim,
        "subject": {"project_id": d.get("project_id"), "commit_sha": d.get("commit_sha"),
                    "census_commit": d.get("census_commit")},
        "instrument": {"name": d.get("test_suite"), "version": d.get("test_engine_version"),
                       "rule_version": d.get("rule_version")},
        "environment": env,
        "verdict": d.get("summary"),
        "counts": {"total": len(cases), "by_result": dict(by), "PASS": by.get("PASS", 0),
                   "FAIL": by.get("FAIL", 0), "not_passed": len(cases) - by.get("PASS", 0)},
        "evidence_level": d.get("evidence_level"),
        "authorization_status": d.get("authorization_status"),
        "independence": {"kind": rv.get("kind"), "independent": bool(rv.get("independent")),
                         "name": rv.get("name")},
        "negative_control": {"recorded": any("negative" in str(c.get("test_case_id", "")).lower() for c in cases)},
        "limitations": d.get("limitations", []),
        "not_claimed": ["not a certification", "not an independent third-party review"],
        "evidence_refs": d.get("evidence_refs", [])[:5],
    }
    return receipt


def decode_aitb(run_dir, report_id, claim):
    run_dir = Path(run_dir)
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    verdicts = json.loads((run_dir / "verdicts.json").read_text(encoding="utf-8"))
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    counts = dict(run.get("counts") or {})
    neg = sum(1 for v in verdicts if isinstance(v, dict) and v.get("negative_control"))
    passed = counts.get("PASS", 0); failed = counts.get("FAIL", 0)
    blocked = counts.get("BLOCKED", 0); skipped = counts.get("SKIP", 0)
    # AITB is a CLI self-use run here. We must not turn an expected-red selftest into PASS.
    verdict = "PASS" if failed == 0 and blocked == 0 else ("EXPECTED_RED" if "selftest" in str(run.get("preset")) else "FAIL")
    receipt = {
        "schema": SCHEMA,
        "report_id": report_id,
        "origin": "AITB",
        "source_report_id": run.get("run_id"),
        "source_ref": str(run_dir).replace("\\", "/"),
        "claim": claim,
        "subject": {"project_id": "AITB-Bench/aitb-bench", "commit_sha": "eec2fd28b0",
                    "preset": run.get("preset")},
        "instrument": {"name": "aitb", "version": "checkpoint eec2fd28b0", "preset": run.get("preset")},
        "environment": {"os": run.get("os"), "python": run.get("python"), "host": run.get("host")},
        "verdict": verdict,
        "counts": {"total": len(verdicts), "PASS": passed, "FAIL": failed, "SKIP": skipped,
                   "BLOCKED": blocked, "negative_controls": neg, "exit_code": 1 if failed else 0},
        "evidence_level": "E1",
        "authorization_status": "NOT_GRANTED",
        "independence": {"kind": "maintainer", "independent": False, "name": "same-operator local run"},
        "negative_control": {"observed": neg, "required": neg > 0,
                             "note": "observed negative_control items are counted by AITB; this is not an outside review"},
        "limitations": ["same-operator local run; not an independent reproduction"],
        "not_claimed": ["not a certification", "not an independent third-party review"],
        "evidence_refs": [str(run_dir / "run.json").replace("\\", "/"),
                          str(run_dir / "verdicts.json").replace("\\", "/")],
        "manifest": manifest,
    }
    return receipt


def load():
    out = []
    for p in sorted(RECEIPTS.glob("*.json")):
        out.append(json.loads(p.read_text(encoding="utf-8")))
    return out


def check(receipts):
    errs = []
    ids = set()
    for r in receipts:
        rid = r.get("report_id")
        if rid in ids:
            errs.append("duplicate report_id: %s" % rid)
        ids.add(rid)
        for k in REQUIRED:
            if k not in r:
                errs.append("%s: missing %s" % (rid, k))
        if r.get("schema") != SCHEMA:
            errs.append("%s: bad schema %r" % (rid, r.get("schema")))
        try:
            for e in check_integrity(r):
                errs.append("%s: %s" % (rid, e))
        except NotEvaluable as exc:
            # a check that could not run is neither a pass nor a failure; it is
            # reported with its own prefix so no reader mistakes it for a finding
            errs.append("%s: NOT_EVALUABLE: %s" % (rid, exc))
        if r.get("verdict") == "PASS" and r.get("counts", {}).get("not_passed", 0) not in (0, None):
            errs.append("%s: PASS with not_passed=%r" % (rid, r.get("counts", {}).get("not_passed")))
        if r.get("verdict") == "PASS":
            if str(r.get("independence", {}).get("kind", "")).lower() == "maintainer":
                # allowed for local evidence, but must say not independent (we do not reword E2/E1 here)
                if r.get("independence", {}).get("independent") is True:
                    errs.append("%s: maintainer run marked independent" % rid)
    return errs


def stats(receipts):
    by_origin = collections.Counter(r.get("origin", "?") for r in receipts)
    by_verdict = collections.Counter(r.get("verdict", "?") for r in receipts)
    external = sum(1 for r in receipts if r.get("independence", {}).get("independent"))
    same_operator = len(receipts) - external
    return {
        "total": len(receipts), "by_origin": dict(by_origin), "by_verdict": dict(by_verdict),
        "independent": external, "same_operator": same_operator,
        "not_independent": same_operator,
        "note": "prototype sample only; independence false does not mean the run is false — it means not an outside review",
    }


STYLE = "body{font:15px/1.6 system-ui,sans-serif;max-width:1100px;margin:32px auto;padding:0 16px;color:#123}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccd;padding:7px;vertical-align:top;text-align:left}code{font-size:13px}.hint{color:#567}"


def render(receipts):
    s = stats(receipts)
    ext = json.loads((HERE / "external-receipts.json").read_text(encoding="utf-8")) if (HERE / "external-receipts.json").exists() else {}
    rem = json.loads((HERE / "remedies-v0.json").read_text(encoding="utf-8")) if (HERE / "remedies-v0.json").exists() else {}
    rows = []
    for r in receipts:
        sig = ((r.get("integrity") or {}).get("signature") or {}).get("state", "missing")
        rows.append("<tr><td><code>%s</code></td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            html.escape(r.get("report_id", "")), html.escape(str(r.get("origin", ""))),
            html.escape(str(r.get("verdict", ""))), html.escape(str(r.get("claim", ""))[:220]),
            html.escape(str(r.get("evidence_level", ""))), html.escape(str(sig))))
    table = "\n".join(rows)
    ext_counts = ext.get("counts", {}) if ext else {}
    bench = [r for r in ext.get("rows", []) if r.get("category") == "bench_outside_run"] if ext else []
    ext_rows = "\n".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        html.escape(str(r.get("date", ""))), html.escape(str(r.get("runner", ""))),
        html.escape(str(r.get("result", ""))[:240]), html.escape(str(r.get("public_url") or "no public URL verified")))
        for r in bench)
    ext_extra = ""
    if ext:
        ext_extra = f"""
<h2>ORB external receipts — ledger, kept separate</h2>
<p class="hint">Verbatim summary from ORB's claims/outside_receipts.jsonl. These are NOT our normalised sample receipts.
bench outside runs: {ext_counts.get('bench_outside_run', 0)} · sister-repo outside runs: {ext_counts.get('sister_repo_outside_run', 0)} · pending classification: {ext_counts.get('pending_classification', 0)}.
Sister-repo runs are never runs of this bench.</p>
<table><thead><tr><th>date</th><th>runner</th><th>result</th><th>receipt</th></tr></thead><tbody>
{ext_rows}
</tbody></table>
<p class="hint">Source: {html.escape(str(ext.get('source', '')))} · snapshot {html.escape(str(ext.get('captured_at', '')))}</p>
"""
    rem_count = len(rem.get("codes", {}))
    health = json.loads((HERE / "bench-health.json").read_text(encoding="utf-8")) if (HERE / "bench-health.json").exists() else {}
    health_html = ""
    if health:
        bits = []
        for b in health.get("benches", []):
            items = "".join("<li>%s — %s: %s <span class=\"hint\">(%s)</span></li>" % (
                html.escape(str(st.get("source", ""))), html.escape(str(st.get("at", ""))),
                html.escape(str(st.get("result", ""))), html.escape(str(st.get("note", ""))))
                for st in b.get("states", []))
            bits.append("<h3>%s <span class=\"hint\">%s</span></h3><ul>%s</ul>" % (
                html.escape(str(b.get("name", ""))), html.escape(str(b.get("main_head", ""))[:12]), items))
        health_html = "<h2>Bench health — a snapshot with dates, not one global number</h2><p class=\"hint\">%s</p>%s" % (
            html.escape(str(health.get("note", ""))), "".join(bits))
    page = f"""<!doctype html>
<html lang="zh"><meta charset="utf-8"><title>Lab Receipt wall (prototype)</title>
<style>{STYLE}</style>
<h1>Lab Receipt wall · prototype</h1>
<p class="hint">Sample receipts only. Not a certification, not an independent review, not a service. Each line is a normalized view of a source run.</p>
<p><b>{s['total']}</b> sample receipts · by origin {html.escape(json.dumps(s['by_origin'], ensure_ascii=False))} · by verdict {html.escape(json.dumps(s['by_verdict'], ensure_ascii=False))} · independent {s['independent']} · same-operator {s['same_operator']}</p>
<table><thead><tr><th>report_id</th><th>origin</th><th>verdict</th><th>claim</th><th>grade</th><th>signature</th></tr></thead><tbody>
{table}
</tbody></table>
{ext_extra}
{health_html}
<p class="hint">Remedies: {rem_count} reason codes in remedies-v0.json (text-only v0; no next_command yet). Source: work/lab-v0-20261219/receipts/*.json · generated by lab_v0.py render</p>
</html>"""
    (HERE / "wall.html").write_text(page, encoding="utf-8")
    payload = {"stats": s, "receipts": receipts,
               "external_registry": {"counts": ext_counts, "source": ext.get("source"), "note": "kept separate; not part of sample receipt stats"} if ext else None,
               "remedies": {"codes": rem_count, "note": "text-only v0"},
               "bench_health": health or None}
    (HERE / "lab-index.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return page


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("init"); p.add_argument("--orb", required=True); p.add_argument("--aitb-demo", required=True); p.add_argument("--aitb-selftest", required=True)
    sub.add_parser("render")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.cmd == "init":
        save(decode_orb(a.orb, "LAB-20261219-0001",
             "ORB acceptance: 73 stations, summary PASS at the recorded commit, environment and reviewer"))
        save(decode_aitb(a.aitb_demo, "LAB-20261219-0002", "AITB demo preset: three local checks PASS; not a negative-control selftest"))
        save(decode_aitb(a.aitb_selftest, "LAB-20261219-0003", "AITB selftest: 3 negative controls expected to FAIL (EXPECTED-RED), 1 real PASS"))
    rs = load()
    if a.check:
        errs = check(rs); print("check:", "PASS" if not errs else "FAIL", errs); return 0 if not errs else 1
    if rs:
        render(rs); print("rendered", len(rs), "receipts; stats", json.dumps(stats(rs), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
