#!/usr/bin/env python3
"""Signer identity/permission checks — distinct from cryptographic verification.

`receipt_integrity.check_integrity` answers "did this registered key sign the
bytes?". This module answers "was that key allowed to sign this kind of object
at that date?". Signature != authority: a cryptographically valid signature by
a demo/revoked/expired/unpermitted key is rejected for reliance here.

Registry fields used: status (active/retired/revoked), valid_from, valid_until,
permissions. The current registry still contains only a PUBLIC DEMO key; these
checks do not turn it into a real lab identity.
"""
from __future__ import annotations

from datetime import date
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_signing  # noqa: E402
import receipt_integrity  # noqa: E402

SCHEMA_ACTION = {
    "lgd-lab-receipt/0.1": "sign_receipt",
    "lgd-lab-reliance/0.1": "sign_reliance",
    "lgd-lab-precommit/0.1": "sign_precommit",
    "lgd-lab-lifecycle-event/0.1": "sign_lifecycle",
    "lgd-lab-dispute/0.1": "sign_dispute",
    "lgd-lab-adjudication/0.1": "sign_adjudication",
    "lgd-lab-instrument-qualification/0.1": "sign_qualification",
    "lgd-lab-receipt-log/0.1": "sign_receipt",
    "lgd-lab-signer-ledger-entry/0.1": "sign_lifecycle",
    "lgd-lab-signer-ledger-anchor/0.1": "sign_lifecycle",
}


class SignerAuthorityError(PermissionError):
    """A cryptographic signature would be valid, but this key may not sign this object now."""



def _parse(value):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def check_authority(key_id: str, action: str, as_of: str, signers=None) -> list[str]:
    registry = signers if signers is not None else receipt_signing.load_signers()
    signer = registry.get(key_id)
    if not isinstance(signer, dict):
        return ["authority: key_id %r is not in the signer registry" % key_id]
    errs = []
    if signer.get("alg") != receipt_signing.ALG:
        errs.append("authority: signer alg must be %r" % receipt_signing.ALG)
    if signer.get("status") != "active":
        errs.append("authority: signer status is %r, not active" % (signer.get("status"),))
    at = _parse(as_of)
    valid_from = _parse(signer.get("valid_from"))
    valid_until = _parse(signer.get("valid_until"))
    if at is None or valid_from is None or valid_until is None:
        errs.append("authority: as_of, valid_from and valid_until must be ISO dates")
    else:
        if at < valid_from:
            errs.append("authority: signer key is not valid until %s" % valid_from)
        if at > valid_until:
            errs.append("authority: signer key expired at %s" % valid_until)
    if action not in set(signer.get("permissions") or []):
        errs.append("authority: signer is not permitted to %s" % action)
    return errs


def check_object_authority(obj: dict, as_of: str, signers=None) -> list[str]:
    """Check signature state and signer permission for a signed Lab object."""
    schema = obj.get("schema") if isinstance(obj, dict) else None
    action = SCHEMA_ACTION.get(schema)
    if action is None:
        return ["authority: no signer-action mapping for schema %r" % (schema,)]
    sig = ((obj.get("integrity") or {}).get("signature") or {})
    if sig.get("state") != "signed":
        return ["authority: object has no signed signature block"]
    return check_authority(sig.get("key_id"), action, as_of, signers)


def require_authority(key_id: str, action: str, as_of: str, signers=None) -> None:
    """Raise SignerAuthorityError unless this key may sign this action on this date."""
    errors = check_authority(key_id, action, as_of, signers)
    if errors:
        raise SignerAuthorityError("; ".join(errors))


def sign_object(obj: dict, key_id: str, private_key, as_of: str, signers=None) -> dict:
    """The only intended object-signing gate: verify authority, then sign.

    `receipt_integrity.sign_receipt` remains the low-level cryptographic
    primitive. Production builders use this function so a valid signature by
    a retired, expired or unpermitted key cannot be emitted as an authored
    object. This is still a public-demo signer; authority here is policy
    mechanics, not real-world identity.
    """
    schema = obj.get("schema") if isinstance(obj, dict) else None
    action = SCHEMA_ACTION.get(schema)
    if action is None:
        raise SignerAuthorityError("authority: no signer-action mapping for schema %r" % (schema,))
    require_authority(key_id, action, as_of, signers)
    return receipt_integrity.sign_receipt(obj, key_id, private_key)


def revoke_signer(registry: dict, key_id: str, at: str, reason: str) -> dict:
    """Return a revised registry (new copy): mark a key revoked and add history."""
    out = dict(registry)
    signers = [dict(s) for s in registry.get("signers", [])]
    for signer in signers:
        if signer.get("key_id") == key_id:
            if signer.get("status") != "active":
                raise ValueError("only an active signer can be revoked")
            signer["status"] = "revoked"
            signer["revoked_at"] = at
            signer["revocation_reason"] = reason
            out["signers"] = signers
            out["revision"] = int(registry.get("revision", 1)) + 1
            out.setdefault("history", [])
            out["history"] = list(registry.get("history", [])) + [{
                "event": "revoke", "key_id": key_id, "at": at, "reason": reason,
                "revision": out["revision"],
            }]
            return out
    raise KeyError("unknown signer %r" % key_id)


def rotate_signer(registry: dict, old_key_id: str, new_signer: dict, at: str, reason: str) -> dict:
    """Retire old_key_id and activate a new signer entry; return a new registry copy."""
    out = dict(registry)
    signers = [dict(s) for s in registry.get("signers", [])]
    old = next((s for s in signers if s.get("key_id") == old_key_id), None)
    if old is None:
        raise KeyError("unknown signer %r" % old_key_id)
    if old.get("status") != "active":
        raise ValueError("only an active signer can be rotated")
    if any(s.get("key_id") == new_signer.get("key_id") for s in signers):
        raise ValueError("new signer key_id already exists")
    old["status"] = "retired"
    old["retired_at"] = at
    old["successor"] = new_signer.get("key_id")
    signers.append(dict(new_signer))
    out["signers"] = signers
    out["revision"] = int(registry.get("revision", 1)) + 1
    out["history"] = list(registry.get("history", [])) + [{
        "event": "rotate", "from": old_key_id, "to": new_signer.get("key_id"),
        "at": at, "reason": reason, "revision": out["revision"],
    }]
    return out
