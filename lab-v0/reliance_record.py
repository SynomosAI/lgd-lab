#!/usr/bin/env python3
"""Signed Reliance Record: a claim-level decision that can be audited and recomputed.

A receipt records a measurement result. A reliance record records the four-valued
claim outcome for a stated requirement, its gate trace and what would change it.
The signature binds the decision snapshot; verify() recomputes it from the signed
receipt. It is not an entitlement, certification or authorisation.
"""
from __future__ import annotations

import copy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import claim_outcome  # noqa: E402
import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402
import signer_authority  # noqa: E402

SCHEMA = "lgd-lab-reliance/0.1"
KEY_ID = "lab-demo-20261220"


def _private_key():
    return receipt_signing.load_private_key(HERE / "keys" / (KEY_ID + ".seed"))


def build(receipt: dict, requirement: dict, reliance_id: str, evaluated_at: str) -> dict:
    out = claim_outcome.evaluate_claim(receipt, requirement)
    body = {
        "schema": SCHEMA,
        "reliance_id": reliance_id,
        "claim_id": out.get("claim_id"),
        "claim": out.get("claim"),
        "evaluated_at": evaluated_at,
        "requirement": copy.deepcopy(requirement),
        "receipt": {
            "report_id": receipt.get("report_id"),
            "payload_sha256": (receipt.get("integrity") or {}).get("payload_sha256"),
            "signature_key_id": ((receipt.get("integrity") or {}).get("signature") or {}).get("key_id"),
        },
        "outcome": out["outcome"],
        "first_blocking_gate": out["first_blocking_gate"],
        "gates": out["gates"],
        "next_action": out["next_action"],
        "not_claimed": list(out.get("not_claimed", [])) + [
            "a signed reliance record is not an authorisation or entitlement",
            "it cannot prove the underlying claim beyond the declared gates",
        ],
    }
    return signer_authority.sign_object(body, KEY_ID, _private_key(), evaluated_at)


def verify(record: dict, receipt: dict) -> list[str]:
    """Return errors; [] means signature, digest, anchors and recomputation agree."""
    errs = list(receipt_integrity.check_integrity(record))
    try:
        requirement = record.get("requirement") or {}
        out = claim_outcome.evaluate_claim(receipt, requirement)
    except Exception as exc:
        return errs + ["reliance: cannot recompute (%s: %s)" % (type(exc).__name__, exc)]
    anchors = record.get("receipt") or {}
    if anchors.get("report_id") != receipt.get("report_id"):
        errs.append("reliance: receipt report_id does not match")
    if anchors.get("payload_sha256") != (receipt.get("integrity") or {}).get("payload_sha256"):
        errs.append("reliance: receipt payload_sha256 does not match")
    for key in ("outcome", "first_blocking_gate", "gates", "next_action", "claim_id", "claim"):
        if record.get(key) != out.get(key):
            errs.append("reliance: recomputed %s does not match the record" % key)
    return errs
