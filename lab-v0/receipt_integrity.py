#!/usr/bin/env python3
"""Receipt integrity helpers for the Lab Receipt v0 prototype.

This module is deliberately independent of any signing tool. It computes a
deterministic digest over the receipt body and checks the explicit signature
state. The current alpha never generates or verifies a signature: the only
accepted state is unsigned / verified false. A receipt claiming a verified
signature is rejected rather than silently trusted.

Canonicalization is a small deterministic JSON encoding (UTF-8, lexicographic
key order via sort_keys, no insignificant whitespace). It is not claimed to be
RFC 8785.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re

CANONICALIZATION = "lgd-lab-cjson/1"
UNSIGNED_REASON = "alpha prototype: no signing key; no signature was generated or verified"
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def canonical_json(value) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def body_without_integrity(receipt: dict) -> dict:
    return {k: v for k, v in receipt.items() if k != "integrity"}


def payload_sha256(receipt: dict) -> str:
    """sha256 over canonical JSON of every top-level field except integrity."""
    data = canonical_json(body_without_integrity(receipt)).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def build_integrity(receipt: dict) -> dict:
    return {
        "canonicalization": CANONICALIZATION,
        "payload_sha256": payload_sha256(receipt),
        "signature": {
            "state": "unsigned",
            "verified": False,
            "reason": UNSIGNED_REASON,
        },
    }


def seal(receipt: dict) -> dict:
    """Attach a fresh digest and an explicit unsigned signature block."""
    out = copy.deepcopy(receipt)
    out["integrity"] = build_integrity(out)
    return out


def check_integrity(receipt: dict) -> list[str]:
    """Return integrity errors; empty list means digest ok AND state unsigned."""
    errors = []
    integ = receipt.get("integrity")
    if not isinstance(integ, dict):
        return ["integrity: missing; receipt is not self-describing"]
    if integ.get("canonicalization") != CANONICALIZATION:
        errors.append("integrity: canonicalization must be %r" % CANONICALIZATION)
    expected = payload_sha256(receipt)
    declared = integ.get("payload_sha256")
    if not isinstance(declared, str) or not _HEX64.match(declared):
        errors.append("integrity: payload_sha256 must be 64 lowercase hex characters")
    elif declared != expected:
        errors.append("integrity: payload_sha256 mismatch (body changed or digest stale)")
    sig = integ.get("signature")
    if not isinstance(sig, dict):
        errors.append("integrity: signature block missing")
        return errors
    if sig.get("state") != "unsigned":
        errors.append(
            "integrity: signature state %r is not supported; this prototype can only represent unsigned"
            % (sig.get("state"),)
        )
    if sig.get("verified") is not False:
        errors.append("integrity: signature.verified must be false; no signature verification exists in this prototype")
    return errors
