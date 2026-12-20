#!/usr/bin/env python3
"""Signed adjudication responses to a dispute.

A dispute is an allegation; an adjudication records a reviewer's decision on it.
- rejected: the original decision stands.
- upheld: an ALLOW/STALE outcome is downgraded to STALE for re-evaluation.

The adjudicator's authority is not verified here. Records are additive: neither
the original decision nor the dispute is deleted.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import dispute as dispute_mod  # noqa: E402
import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402
import signer_authority  # noqa: E402

SCHEMA = "lgd-lab-adjudication/0.1"
KEY_ID = "lab-demo-20261220"
DECISIONS = ("upheld", "rejected")


def _private_key():
    return receipt_signing.load_private_key(HERE / "keys" / (KEY_ID + ".seed"))


def build(adjudication_id: str, dispute_id: str, decision: str, rationale: str, decided_at: str) -> dict:
    if decision not in DECISIONS:
        raise ValueError("decision must be one of %r" % (DECISIONS,))
    if not dispute_id or not rationale.strip():
        raise ValueError("dispute_id and rationale are required")
    doc = {
        "schema": SCHEMA,
        "adjudication_id": adjudication_id,
        "dispute_id": dispute_id,
        "decision": decision,
        "rationale": rationale,
        "decided_at": decided_at,
        "note": "Signed adjudication response. Signer authority is not verified; history is not deleted.",
    }
    return signer_authority.sign_object(doc, KEY_ID, _private_key(), decided_at)


def verify(adjudication: dict) -> list[str]:
    errs = list(receipt_integrity.check_integrity(adjudication))
    if adjudication.get("schema") != SCHEMA:
        errs.append("adjudication: schema must be %r" % SCHEMA)
    if adjudication.get("decision") not in DECISIONS:
        errs.append("adjudication: decision must be one of %r" % (DECISIONS,))
    if not adjudication.get("adjudication_id") or not adjudication.get("dispute_id"):
        errs.append("adjudication: adjudication_id and dispute_id are required")
    if not adjudication.get("rationale"):
        errs.append("adjudication: rationale is required")
    return errs


def latest_for(dispute_id: str, adjudications):
    valid = [a for a in (adjudications or [])
             if a.get("dispute_id") == dispute_id and not verify(a)]
    if not valid:
        return None
    return sorted(valid, key=lambda a: (a.get("decided_at", ""), a.get("adjudication_id", "")))[-1]


def dispute_status(dispute_record: dict, adjudications) -> str:
    latest = latest_for(dispute_record.get("dispute_id"), adjudications)
    return latest.get("decision") if latest else "open"


def apply(outcome: dict, reliance_id: str, disputes, adjudications) -> dict:
    """Downgrade ALLOW/STALE to STALE only when a valid dispute is upheld."""
    result = copy.deepcopy(outcome)
    for d in disputes or []:
        if d.get("target_reliance_id") != reliance_id:
            continue
        if dispute_mod.verify(d):
            continue
        a = latest_for(d.get("dispute_id"), adjudications)
        if a and a.get("decision") == "upheld":
            if result.get("outcome") in ("ALLOW", "STALE"):
                result.setdefault("gates", []).append({
                    "name": "dispute", "status": "FAIL",
                    "detail": "dispute %s upheld by %s" % (d.get("dispute_id"), a.get("adjudication_id")),
                })
                result["outcome"] = "STALE"
                result["first_blocking_gate"] = "dispute"
                result["next_action"] = "a dispute was upheld: re-evaluate the underlying evidence; do not rely on the earlier ALLOW"
            result["dispute"] = {
                "dispute_id": d.get("dispute_id"),
                "adjudication_id": a.get("adjudication_id"),
                "decision": "upheld",
            }
            break
    return result
