#!/usr/bin/env python3
"""Selective disclosure for a Lab receipt with the SD-JWT reference library.

This is a demonstration presentation layer, not a replacement for the receipt
signature and not proof of the receipt's truth. It uses sd-jwt 0.10.4 (the
reference implementation, 2024) and the public Ed25519 demo signer. The SD-JWT
carries an anchor to the signed receipt digest; the verifier still checks the
original receipt with receipt_integrity separately.

The SD-JWT conventions here are a lab demo, not a statement that the final
SD-JWT specifications have been adopted by any standards body.
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

from jwcrypto.jwk import JWK
from sd_jwt.common import SDObj
from sd_jwt.holder import SDJWTHolder
from sd_jwt.issuer import SDJWTIssuer
from sd_jwt.verifier import SDJWTVerifier

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402

SCHEMA = "lgd-lab-sdjwt-demo/0.1"
ISSUER = "lgd-lab-demo"
KEY_ID = "lab-demo-20261220"
SELECTIVE_FIELDS = (
    "claim", "subject", "instrument", "environment", "verdict", "counts",
    "evidence_level", "authorization_status", "independence", "negative_control",
    "limitations", "not_claimed", "evidence_refs",
)
ANCHOR_FIELDS = ("iss", "receipt_id", "receipt_payload_sha256", "receipt_signature_key_id")


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _private_jwk() -> JWK:
    seed_path = HERE / "keys" / (KEY_ID + ".seed")
    private_key = receipt_signing.load_private_key(seed_path)
    pub = receipt_signing.public_key_bytes(private_key)
    seed = bytes.fromhex(seed_path.read_text(encoding="ascii").strip())
    return JWK(kty="OKP", crv="Ed25519", d=_b64url(seed), x=_b64url(pub), alg="EdDSA")


def public_jwk() -> dict:
    signer = receipt_signing.load_signers()[KEY_ID]
    x = _b64url(receipt_signing.b64d(signer["public_key"]))
    return {"kty": "OKP", "crv": "Ed25519", "x": x}


def _issuer_claims(receipt: dict) -> dict:
    return {
        "iss": ISSUER,
        "receipt_id": receipt.get("report_id"),
        "receipt_payload_sha256": (receipt.get("integrity") or {}).get("payload_sha256"),
        "receipt_signature_key_id": ((receipt.get("integrity") or {}).get("signature") or {}).get("key_id"),
    }


def issue_receipt(receipt: dict, selective_fields=SELECTIVE_FIELDS) -> str:
    """Issue an SD-JWT over a signed receipt; fields become selectively disclosable."""
    if receipt_integrity.check_integrity(receipt):
        raise ValueError("cannot issue SD-JWT for a receipt that fails integrity/signature")
    wanted = [f for f in selective_fields if f in receipt]
    claims = _issuer_claims(receipt)
    for field in wanted:
        claims[SDObj(field)] = receipt[field]
    issuer = SDJWTIssuer(claims, _private_jwk(), add_decoy_claims=True, sign_alg="EdDSA")
    return issuer.sd_jwt_issuance


def present(issuance: str, disclose_fields) -> str:
    holder = SDJWTHolder(issuance)
    holder.create_presentation({f: True for f in disclose_fields})
    return holder.sd_jwt_presentation


def verify_presentation(presentation: str) -> dict:
    public = JWK.from_json(json.dumps(public_jwk()))
    def cb_get_issuer_key(issuer, headers):
        if issuer != ISSUER:
            raise ValueError("unknown issuer")
        return public
    return SDJWTVerifier(presentation, cb_get_issuer_key).get_verified_payload()


def check_verified_against_receipt(verified: dict, receipt: dict) -> list[str]:
    """Ensure disclosed values are exactly the signed receipt's values and anchored."""
    errs = []
    anchor = _issuer_claims(receipt)
    for k in ("iss", "receipt_id", "receipt_payload_sha256", "receipt_signature_key_id"):
        if verified.get(k) != anchor[k]:
            errs.append("sdjwt: anchor mismatch for %s" % k)
    for k, v in verified.items():
        if k in ANCHOR_FIELDS:
            continue
        if k not in SELECTIVE_FIELDS:
            errs.append("sdjwt: unexpected disclosed field %r" % k)
        elif receipt.get(k) != v:
            errs.append("sdjwt: disclosed field %r differs from the signed receipt" % k)
    return errs
