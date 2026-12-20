#!/usr/bin/env python3
"""Validate the Lab evaluation-catalogue snapshot.

The catalogue is a coverage map, not a claim of capacity. Only entries under
`executable` are runnable by the Lab today. ORB stations and gap cards are
copied from a pinned public ORB snapshot and were not re-run by this Lab.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

SCHEMA = "lgd-lab-evaluation-catalogue/0.1"
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def verify(cat: dict) -> list[str]:
    errors = []
    if cat.get("schema") != SCHEMA:
        errors.append("catalogue: schema must be %r" % SCHEMA)
    counts = cat.get("counts") or {}
    for key in ("executable", "orb_acceptance_stations", "orb_gap_cards", "total"):
        if not isinstance(counts.get(key), int):
            errors.append("catalogue: counts.%s must be int" % key)
    if not errors:
        if counts["executable"] != len(cat.get("executable") or []):
            errors.append("catalogue: counts.executable does not match list")
        if counts["orb_acceptance_stations"] != len(cat.get("orb_acceptance_stations") or []):
            errors.append("catalogue: counts.orb_acceptance_stations does not match list")
        if counts["orb_gap_cards"] != len(cat.get("orb_gap_cards") or []):
            errors.append("catalogue: counts.orb_gap_cards does not match list")
        if counts["total"] != counts["executable"] + counts["orb_acceptance_stations"] + counts["orb_gap_cards"]:
            errors.append("catalogue: total does not equal the three group counts")
    ids = []
    ids.extend(e.get("id") for e in (cat.get("executable") or []))
    ids.extend("orb-station:" + str(s.get("id")) for s in (cat.get("orb_acceptance_stations") or []))
    ids.extend("orb-gap:" + str(g.get("id")) for g in (cat.get("orb_gap_cards") or []))
    if len(ids) != len(set(ids)):
        errors.append("catalogue: duplicate ids in this snapshot")
    for e in cat.get("executable") or []:
        if not e.get("id") or not e.get("instrument") or not e.get("scope"):
            errors.append("catalogue: executable entry needs id, instrument, scope")
    for s in cat.get("orb_acceptance_stations") or []:
        if not s.get("id") or not s.get("station"):
            errors.append("catalogue: ORB station entry needs id and station")
    for g in cat.get("orb_gap_cards") or []:
        if g.get("status") not in ("covered", "analogous", "out_of_scope"):
            errors.append("catalogue: unexpected gap status %r" % (g.get("status"),))
    for src in cat.get("sources") or []:
        if not src.get("name") or not src.get("file"):
            errors.append("catalogue: source needs name and file")
        if src.get("sha256") and not _HEX64.fullmatch(str(src["sha256"])):
            errors.append("catalogue: source sha256 must be 64 lowercase hex")
    return errors


def load(path=None) -> dict:
    p = Path(path) if path else HERE / "evaluation-catalogue.json"
    return json.loads(p.read_text(encoding="utf-8"))
