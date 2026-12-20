#!/usr/bin/env python3
"""Signed dispute (challenge) records for a Reliance Record.

A dispute is a signed claim that a decision/gate has a counterexample. It is not
itself a finding and does not automatically downgrade the decision: a separate
adjudicator must respond. Keeping the original record and the challenge both
visible is the LGD contestability point.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402
import signer_authority  # noqa: E402

SCHEMA = "lgd-lab-dispute/0.1"
KEY_ID = "lab-demo-20261220"
STATUSES = ("open",)
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _private_key():
    return receipt_signing.load_private_key(HERE / "keys" / (KEY_ID + ".seed"))


def build(dispute_id: str, target_reliance_id: str, challenged_gate: str,
          counterexample_sha256: str, reason: str, filed_at: str) -> dict:
    if not _HEX64.fullmatch(counterexample_sha256 or ""):
        raise ValueError("counterexample_sha256 must be 64 lowercase hex characters")
    if not reason.strip() or not challenged_gate.strip():
        raise ValueError("challenged_gate and reason are required")
    doc = {
        "schema": SCHEMA,
        "dispute_id": dispute_id,
        "target_reliance_id": target_reliance_id,
        "challenged_gate": challenged_gate,
        "counterexample_sha256": counterexample_sha256,
        "reason": reason,
        "filed_at": filed_at,
        "status": "open",
        "note": "A signed challenge only. It is not a finding and does not itself change a decision.",
    }
    return signer_authority.sign_object(doc, KEY_ID, _private_key(), filed_at)


def verify(dispute: dict) -> list[str]:
    errs = list(receipt_integrity.check_integrity(dispute))
    if dispute.get("schema") != SCHEMA:
        errs.append("dispute: schema must be %r" % SCHEMA)
    if dispute.get("status") not in STATUSES:
        errs.append("dispute: status must be one of %r" % (STATUSES,))
    if not dispute.get("dispute_id") or not dispute.get("target_reliance_id"):
        errs.append("dispute: dispute_id and target_reliance_id are required")
    if not dispute.get("challenged_gate") or not dispute.get("reason"):
        errs.append("dispute: challenged_gate and reason are required")
    if not _HEX64.fullmatch(str(dispute.get("counterexample_sha256", ""))):
        errs.append("dispute: counterexample_sha256 must be 64 lowercase hex characters")
    return errs


def open_disputes(reliance_id: str, disputes) -> list[dict]:
    return [d for d in (disputes or [])
            if d.get("target_reliance_id") == reliance_id and d.get("status") == "open" and not verify(d)]
