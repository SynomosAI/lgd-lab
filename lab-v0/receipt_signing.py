#!/usr/bin/env python3
"""Ed25519 signing/verification for Lab receipts, plus the signer registry.

This is cryptographic authorship, not authority or truth: a valid signature says
which registered demo key signed this digest. It does not change the evidence
level, independence, verdict, or claim outcome.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

HERE = Path(__file__).resolve().parent
DEFAULT_SIGNERS = HERE / "signers.json"
ALG = "Ed25519"


def b64e(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def private_from_seed(seed_hex: str) -> Ed25519PrivateKey:
    raw = bytes.fromhex(seed_hex.strip())
    if len(raw) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes (64 hex characters)")
    return Ed25519PrivateKey.from_private_bytes(raw)


def load_private_key(path) -> Ed25519PrivateKey:
    return private_from_seed(Path(path).read_text(encoding="ascii"))


def public_key_bytes(private_key: Ed25519PrivateKey) -> bytes:
    return private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def load_signers(path=None) -> dict:
    p = Path(path) if path else DEFAULT_SIGNERS
    doc = json.loads(p.read_text(encoding="utf-8"))
    return {s["key_id"]: s for s in doc.get("signers", []) if isinstance(s, dict) and s.get("key_id")}


def sign_digest(digest_hex: str, private_key: Ed25519PrivateKey) -> str:
    """Sign the raw 32-byte payload digest and return base64 signature."""
    return b64e(private_key.sign(bytes.fromhex(digest_hex)))


def verify_digest(digest_hex: str, signature_b64: str, public_key_b64: str) -> bool:
    try:
        pk = Ed25519PublicKey.from_public_bytes(b64d(public_key_b64))
        pk.verify(b64d(signature_b64), bytes.fromhex(digest_hex))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False
