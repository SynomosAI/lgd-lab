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

try:  # the Ed25519 backend is the one non-stdlib dependency of the runtime
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    CRYPTO_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover - exercised by the missing-backend test
    class InvalidSignature(Exception):  # type: ignore[no-redef]
        pass

    Ed25519PrivateKey = Ed25519PublicKey = None  # type: ignore[assignment]
    Encoding = PublicFormat = None  # type: ignore[assignment]
    CRYPTO_AVAILABLE = False

HERE = Path(__file__).resolve().parent
DEFAULT_SIGNERS = HERE / "signers.json"
ALG = "Ed25519"
BACKEND_MISSING = (
    "signature check NOT EVALUABLE: the Ed25519 backend (cryptography) is not installed, "
    "so no signature was verified. This is not a failed verification and not a pass."
)


class SigningUnavailable(RuntimeError):
    """The Ed25519 backend is absent: the check could not run.

    Not a failed verification and not a pass. Callers must surface this as
    NOT_EVALUABLE; it must never be folded into either verdict.
    """


def b64e(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def require_backend() -> None:
    """Raise SigningUnavailable if the Ed25519 backend is missing."""
    if not CRYPTO_AVAILABLE:
        raise SigningUnavailable(BACKEND_MISSING)


def private_from_seed(seed_hex: str) -> Ed25519PrivateKey:
    require_backend()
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
    require_backend()
    return b64e(private_key.sign(bytes.fromhex(digest_hex)))


def verify_digest(digest_hex: str, signature_b64: str, public_key_b64: str) -> bool:
    require_backend()
    try:
        pk = Ed25519PublicKey.from_public_bytes(b64d(public_key_b64))
        pk.verify(b64d(signature_b64), bytes.fromhex(digest_hex))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False
