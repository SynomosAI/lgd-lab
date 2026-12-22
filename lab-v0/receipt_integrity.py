#!/usr/bin/env python3
"""Receipt integrity and signed authorship for the Lab Receipt v0 prototype.

The payload digest uses the full RFC 8785 JSON Canonicalization Scheme over
every top-level field except `integrity`. A receipt may be:

* unsigned: explicit state `unsigned`, `verified: false`; or
* signed: Ed25519 over the 32-byte payload digest, key_id resolved through the
  public signer registry (`signers.json`).

A valid signature is cryptographic authorship only. It is not truth, an
evidence level, independence, an authorisation, or a certification. The
verifier computes the result; the signature block must not claim `verified`.
"""
from __future__ import annotations

import copy
import hashlib
import re

from jcs8785 import canonicalize
import receipt_signing as signing

CANONICALIZATION = "RFC8785"
UNSIGNED_REASON = "sample receipt is unsigned; no signature was generated or verified"
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class NotEvaluable(RuntimeError):
    """The integrity check could not run, so no verdict exists either way.

    Raised when a receipt carries a signature but the Ed25519 backend
    (cryptography) is absent. Callers must report NOT_EVALUABLE: folding this
    into PASS would claim a check that never ran, and folding it into FAIL
    would accuse an author of something nobody examined.
    """


def canonical_json(value) -> str:
    return canonicalize(value).decode("utf-8")


def body_without_integrity(receipt: dict) -> dict:
    return {k: v for k, v in receipt.items() if k != "integrity"}


def payload_sha256(receipt: dict) -> str:
    """sha256 over RFC 8785 canonical JSON of every top-level field except integrity."""
    data = canonicalize(body_without_integrity(receipt))
    return hashlib.sha256(data).hexdigest()


def unsigned_signature() -> dict:
    return {"state": "unsigned", "verified": False, "reason": UNSIGNED_REASON}


def signed_signature(key_id: str, signature_b64: str) -> dict:
    return {"state": "signed", "alg": "Ed25519", "key_id": key_id, "signature": signature_b64}


def build_integrity(receipt: dict, signature=None) -> dict:
    return {
        "canonicalization": CANONICALIZATION,
        "payload_sha256": payload_sha256(receipt),
        "signature": unsigned_signature() if signature is None else signature,
    }


def seal(receipt: dict, signature=None) -> dict:
    """Attach a fresh digest and either the unsigned block or a supplied signature block."""
    out = copy.deepcopy(receipt)
    out["integrity"] = build_integrity(out, signature)
    return out


def sign_receipt(receipt: dict, key_id: str, private_key) -> dict:
    """Return a signed copy. The private key must correspond to key_id's registry key."""
    out = seal(receipt)  # recompute the digest; any prior signature is discarded
    signature_b64 = signing.sign_digest(out["integrity"]["payload_sha256"], private_key)
    out["integrity"]["signature"] = signed_signature(key_id, signature_b64)
    return out


def check_integrity(receipt: dict, signers=None) -> list[str]:
    """Return integrity errors; empty means digest ok and signature state valid.

    `signers` defaults to the public signers.json registry. A self-asserted
    `verified` field is rejected; the caller gets the computed result here.
    """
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

    state = sig.get("state")
    if state == "unsigned":
        if sig.get("verified") is not False:
            errors.append("integrity: unsigned signature must have verified: false")
        return errors

    if state != "signed":
        errors.append("integrity: signature state %r is not supported (expected unsigned or signed)" % (state,))
        return errors

    if "verified" in sig:
        errors.append("integrity: signature must not self-assert verified; verification is computed by check_integrity")
    if sig.get("alg") != signing.ALG:
        errors.append("integrity: signed signature alg must be %r" % signing.ALG)
    key_id = sig.get("key_id")
    signature_b64 = sig.get("signature")
    if not isinstance(key_id, str) or not key_id:
        errors.append("integrity: signed signature needs a key_id")
        return errors
    if not isinstance(signature_b64, str) or not signature_b64:
        errors.append("integrity: signed signature needs a signature value")
        return errors

    if not signing.CRYPTO_AVAILABLE:
        raise NotEvaluable(signing.BACKEND_MISSING)

    registry = signers if signers is not None else signing.load_signers()
    signer = registry.get(key_id)
    if not isinstance(signer, dict):
        errors.append("integrity: signature key_id %r is not in the signer registry" % key_id)
        return errors
    if signer.get("alg") != signing.ALG:
        errors.append("integrity: signer %r alg is not %r" % (key_id, signing.ALG))
        return errors
    try:
        ok = signing.verify_digest(expected, signature_b64, signer.get("public_key", ""))
    except (ValueError, TypeError):
        ok = False
    if not ok:
        errors.append("integrity: Ed25519 signature verification failed for key_id %r" % key_id)
    return errors
