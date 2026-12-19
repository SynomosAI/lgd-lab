#!/usr/bin/env python3
"""Lab Dossier v0 — the 'a standards reviewer pulls the reports for a subject' view.

Input: our normalised sample receipts + ORB's external receipts ledger + bench health.
It is a reading aid only, not a verdict or certification.
Usage: python lab_dossier.py --subject SynomosAI/open-review-bench [--out dossiers]
"""
from __future__ import annotations
import argparse
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name):
    p = HERE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def build(subject):
    q = subject.lower()
    receipts = _load("lab-index.json").get("receipts", [])
    if not receipts:
        # fallback: read receipts dir directly
        receipts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "receipts").glob("*.json"))]
    ext = _load("external-receipts.json")
    health = _load("bench-health.json")
    own = [r for r in receipts if q in json.dumps(
        {"subject": r.get("subject"), "claim": r.get("claim"), "origin": r.get("origin")}, ensure_ascii=False).lower()]
    exm = [r for r in ext.get("rows", []) if q in json.dumps(r, ensure_ascii=False).lower()]
    health_benches = []
    for b in health.get("benches", []):
        if q in json.dumps(b, ensure_ascii=False).lower():
            health_benches.append(b)
    return {"schema": "lgd-lab-dossier/0.1", "subject": subject, "created_at": "2026-12-19 (prototype snapshot)",
            "note": "Reading aid only; not a verdict, certification, or independent review. Sections are not summed into one score.",
            "sample_receipts": own, "external_ledger_rows": exm, "bench_health": health_benches}


def render(d):
    def esc(x):
        return html.escape(str(x))
    rows = "".join("<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        esc(r.get("report_id")), esc(r.get("origin")), esc(r.get("verdict")), esc(r.get("claim")), esc(r.get("evidence_level")))
        for r in d["sample_receipts"])
    ex = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        esc(r.get("date")), esc(r.get("runner")), esc(r.get("result")), esc(r.get("public_url") or "no public URL verified"))
        for r in d["external_ledger_rows"])
    hh = ""
    for b in d["bench_health"]:
        its = "".join("<li>%s — %s: %s <span class='hint'>(%s)</span></li>" % (
            esc(s.get("source")), esc(s.get("at")), esc(s.get("result")), esc(s.get("note"))) for s in b.get("states", []))
        hh += "<h3>%s</h3><ul>%s</ul>" % (esc(b.get("name")), its)
    return """<!doctype html><html lang="zh"><meta charset="utf-8"><title>Lab dossier — %(subject)s</title>
<style>body{font:15px/1.6 system-ui,sans-serif;max-width:1100px;margin:32px auto;padding:0 16px;color:#123}table{border-collapse:collapse;width:100%%}td,th{border-bottom:1px solid #ccd;padding:7px;vertical-align:top;text-align:left}.hint{color:#567}</style>
<h1>Lab dossier · %(subject)s</h1>
<p class="hint">%(note)s</p>
<h2>Our normalised sample receipts (same-operator / not independent where marked)</h2><table><tr><th>report_id</th><th>origin</th><th>verdict</th><th>claim</th><th>grade</th></tr>%(rows)s</table>
<h2>ORB external receipts ledger (verbatim summary; kept separate from our samples)</h2><table><tr><th>date</th><th>runner</th><th>result</th><th>receipt</th></tr>%(ex)s</table>
<h2>Bench health snapshot (dated; a number is not global)</h2>%(hh)s
<p class="hint">No single score. No certification. Not an independent review. The source files remain authoritative.</p></html>""" % {"subject": esc(d["subject"]), "note": esc(d["note"]), "rows": rows, "ex": ex, "hh": hh}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", required=True)
    ap.add_argument("--out", default=str(HERE / "dossiers"))
    a = ap.parse_args()
    d = build(a.subject)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    stem = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in a.subject.replace("/", "-"))
    (out / (stem + ".json")).write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / (stem + ".html")).write_text(render(d), encoding="utf-8")
    print("dossier:", out / (stem + ".html"), "| sample", len(d["sample_receipts"]), "| external", len(d["external_ledger_rows"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
