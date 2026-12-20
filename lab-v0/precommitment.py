#!/usr/bin/env python3
"""Signed pre-registration (precommit) of a Lab request before execution.

The request fingerprint is RFC 8785 JSON over the defining fields only (not the
volatile queue fields). A later receipt can cite precommit_sha256 so a reader
can see what claim/instrument/test design was fixed before the run. A precommit
proves a statement was signed, not that it was made before something else; a
trusted timestamp / issue history is still needed for that.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402
import signer_authority  # noqa: E402
from jcs8785 import canonicalize  # noqa: E402

SCHEMA = "lgd-lab-precommit/0.1"
KEY_ID = "lab-demo-20261220"
REQUEST_FIELDS = (
    "claim", "evidence", "requested_instrument", "subject", "negative_control",
    "notes", "preset", "timeout_s", "test_design", "domain_hints", "contact",
)


def _private_key():
    return receipt_signing.load_private_key(HERE / "keys" / (KEY_ID + ".seed"))


def defining_fields(request: dict) -> dict:
    return {k: request[k] for k in REQUEST_FIELDS if k in request}


def request_fingerprint(request: dict) -> str:
    return hashlib.sha256(canonicalize(defining_fields(request))).hexdigest()


def build(request: dict, precommit_id: str, created_at: str, source_issue: int | None = None) -> dict:
    body = {
        "schema": SCHEMA,
        "precommit_id": precommit_id,
        "request_id": request.get("request_id"),
        "created_at": created_at,
        "request_fingerprint": request_fingerprint(request),
        "claim_sha256": hashlib.sha256(str(request.get("claim", "")).encode("utf-8")).hexdigest(),
        "instrument": request.get("requested_instrument"),
        "preset": request.get("preset"),
        "source_issue": source_issue,
        "note": "Signed statement of the defining request fields. It is not a verdict; timestamp ordering needs an external anchor.",
    }
    return signer_authority.sign_object(body, KEY_ID, _private_key(), created_at)


def verify(precommit: dict, request: dict) -> list[str]:
    errs = list(receipt_integrity.check_integrity(precommit))
    if precommit.get("schema") != SCHEMA:
        errs.append("precommit: schema must be %r" % SCHEMA)
    if precommit.get("request_fingerprint") != request_fingerprint(request):
        errs.append("precommit: request fingerprint differs from the request (claim/test design changed?)")
    if precommit.get("request_id") != request.get("request_id"):
        errs.append("precommit: request_id does not match")
    return errs


def from_file(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
