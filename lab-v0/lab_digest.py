#!/usr/bin/env python3
"""Lab Digest v0 — a one-page manual daily digest from the current local ledgers.

No network, no scheduler. This is what a human/agent operator would read before
deciding whether anything needs a human gate. It is not a service status page.
"""
from __future__ import annotations
import argparse
import datetime
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, default=None):
    p = HERE / name
    if not p.exists():
        return default if default is not None else {}
    return json.loads(p.read_text(encoding="utf-8"))


def build():
    idx = _load("lab-index.json")
    health = _load("bench-health.json")
    reqs = sorted((HERE / "requests").glob("*.json"))
    resp = {p.stem for p in (HERE / "responses").glob("*.json")}
    pending = [p.stem for p in reqs if p.stem not in resp]
    orb_states = []
    for b in health.get("benches", []):
        if b.get("name") == "ORB":
            orb_states = b.get("states", [])
    last = orb_states[-1] if orb_states else {}
    return {
        "schema": "lgd-lab-digest/0.1",
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "sample_receipts": {"total": idx.get("stats", {}).get("total"),
                            "by_verdict": idx.get("stats", {}).get("by_verdict", {}),
                            "independent": idx.get("stats", {}).get("independent", 0)},
        "external_ledger": idx.get("external_registry", {}).get("counts") if idx.get("external_registry") else {},
        "requests": {"total": len(reqs), "answered": len(reqs) - len(pending), "pending": pending},
        "latest_orb_health": {"at": last.get("at"), "tested_commit": last.get("tested_commit"),
                              "result": last.get("result"), "source": last.get("source")},
        "human_gates": ["new test scope or permission", "outward post / certification language", "human counter-sign / owner approval"],
        "note": "Manual digest; no daemon or scheduled run is implied. Pending = queued requests without a response file.",
    }


def render(d):
    p = d["latest_orb_health"]
    return "\n".join([
        "# Lab Digest", "",
        "- generated: %s" % d["generated_at"],
        "- sample receipts: %s; verdicts %s; independent %s" % (
            d["sample_receipts"]["total"], json.dumps(d["sample_receipts"]["by_verdict"], ensure_ascii=False),
            d["sample_receipts"]["independent"]),
        "- external ledger: %s" % json.dumps(d["external_ledger"], ensure_ascii=False),
        "- requests: %s total, %s answered, pending %s" % (
            d["requests"]["total"], d["requests"]["answered"], ", ".join(d["requests"]["pending"]) or "none"),
        "- latest ORB health: %s — %s" % (p.get("tested_commit"), p.get("result")),
        "- human gates: " + "; ".join(d["human_gates"]),
        "", "Manual digest only; no scheduler/daemon implied.",
    ]) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="write digests/<date>.md and .json")
    a = ap.parse_args()
    d = build()
    md = render(d)
    print(md)
    if a.write:
        out = HERE / "digests"; out.mkdir(exist_ok=True)
        day = datetime.date.today().strftime("%Y%m%d")
        (out / (day + ".md")).write_text(md, encoding="utf-8")
        (out / (day + ".json")).write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
