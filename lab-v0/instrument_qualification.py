#!/usr/bin/env python3
"""Instrument qualification registry: negative-control evidence first.

A qualification record is a signed claim about one narrow instrument scope:
whether this AITB selftest actually produced expected-FAIL negative controls.
It is not a general qualification, certification or independent validation.

Scope: ``negative_control_sensitivity`` only. An AITB receipt qualifies when its
negative_control.required is true and observed count is > 0 and at least that
many FAIL items are present. Evidence remains same-operator / E1.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402
import signer_authority  # noqa: E402

SCHEMA = "lgd-lab-instrument-qualification/0.1"
KEY_ID = "lab-demo-20261220"
QUALIFIED_SCOPE = "negative_control_sensitivity"


def _private_key():
    return receipt_signing.load_private_key(HERE / "keys" / (KEY_ID + ".seed"))


def assess(receipt: dict) -> dict:
    """Return the narrow qualification fact from one receipt's negative-control data."""
    nc = receipt.get("negative_control") or {}
    observed = nc.get("observed")
    observed = observed if isinstance(observed, int) else 0
    counts = receipt.get("counts") or {}
    fails = counts.get("FAIL", 0) if isinstance(counts.get("FAIL", 0), int) else 0
    qualified = bool(
        receipt.get("origin") == "AITB"
        and nc.get("required") is True
        and observed > 0
        and fails >= observed
    )
    return {
        "qualified_scope": QUALIFIED_SCOPE if qualified else None,
        "observed_negative_controls": observed,
        "negative_control_required": bool(nc.get("required") is True),
        "fail_count": fails,
        "evidence_level": receipt.get("evidence_level"),
        "rationale": (
            "observed %d expected-FAIL negative controls in the AITB selftest" % observed
            if qualified else "negative-control sensitivity was not demonstrated by this receipt"
        ),
    }


def build(receipt: dict, qualification_id: str, issued_at: str) -> dict:
    fact = assess(receipt)
    if not fact["qualified_scope"]:
        raise ValueError("receipt does not qualify for %s" % QUALIFIED_SCOPE)
    body = {
        "schema": SCHEMA,
        "qualification_id": qualification_id,
        "instrument": copy.deepcopy(receipt.get("instrument")),
        "qualified_scope": fact["qualified_scope"],
        "rationale": fact["rationale"],
        "observed_negative_controls": fact["observed_negative_controls"],
        "negative_control_required": fact["negative_control_required"],
        "fail_count": fact["fail_count"],
        "evidence_level": fact["evidence_level"],
        "issued_at": issued_at,
        "evidence_receipt": {
            "report_id": receipt.get("report_id"),
            "payload_sha256": (receipt.get("integrity") or {}).get("payload_sha256"),
            "signature_key_id": ((receipt.get("integrity") or {}).get("signature") or {}).get("key_id"),
        },
        "note": "Narrow qualification of negative-control sensitivity only. Same-operator evidence; not independent validation, not a general instrument certification.",
    }
    return signer_authority.sign_object(body, KEY_ID, _private_key(), issued_at)


def verify(record: dict, receipt: dict) -> list[str]:
    errs = list(receipt_integrity.check_integrity(record))
    if record.get("schema") != SCHEMA:
        errs.append("qualification: schema must be %r" % SCHEMA)
    fact = assess(receipt)
    if not fact["qualified_scope"]:
        errs.append("qualification: evidence receipt does not qualify")
    anchors = record.get("evidence_receipt") or {}
    if anchors.get("report_id") != receipt.get("report_id"):
        errs.append("qualification: evidence report_id mismatch")
    if anchors.get("payload_sha256") != (receipt.get("integrity") or {}).get("payload_sha256"):
        errs.append("qualification: evidence payload_sha256 mismatch")
    for key in ("qualified_scope", "observed_negative_controls", "negative_control_required", "fail_count"):
        if record.get(key) != fact.get(key):
            errs.append("qualification: recomputed %s does not match" % key)
    if record.get("qualified_scope") != QUALIFIED_SCOPE:
        errs.append("qualification: only scope %r is supported" % QUALIFIED_SCOPE)
    return errs
