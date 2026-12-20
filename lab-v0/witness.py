#!/usr/bin/env python3
"""Witness statements over a receipt-log checkpoint.

A witness signs a statement that it observed a tree_size/root pair. This is a
technical protocol demo: the included witness key is a local demo key, not an
external witness, and a witness statement is not a truth claim about receipts.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_signing  # noqa: E402
from jcs8785 import canonicalize  # noqa: E402

SCHEMA = "lgd-lab-witness-statement/0.1"
DEFAULT_REGISTRY = HERE / "witness-registry.json"
SIGNATURE_FIELDS = ("alg", "signature")


def statement_body(log: dict, witness: str, key_id: str) -> dict:
    return {
        "schema": SCHEMA,
        "witness": witness,
        "key_id": key_id,
        "tree_size": log.get("tree_size"),
        "root_sha256": log.get("root_sha256"),
        "scope": "observed checkpoint root only; not truth of receipts, not independence of the evaluation",
    }


def _digest(body: dict) -> str:
    return hashlib.sha256(canonicalize(body)).hexdigest()


def make_statement(log: dict, witness: str, key_id: str, private_key) -> dict:
    body = statement_body(log, witness, key_id)
    return {**body, "alg": receipt_signing.ALG, "signature": receipt_signing.sign_digest(_digest(body), private_key)}


def verify_statement(statement: dict, log: dict, registry: dict | None = None) -> list[str]:
    errors = []
    if statement.get("schema") != SCHEMA:
        errors.append("witness: schema must be %r" % SCHEMA)
    if statement.get("tree_size") != log.get("tree_size") or statement.get("root_sha256") != log.get("root_sha256"):
        errors.append("witness: statement root/tree_size does not match the checkpoint")
    body = {k: v for k, v in statement.items() if k not in SIGNATURE_FIELDS}
    key_id = statement.get("key_id")
    registry = registry if registry is not None else receipt_signing.load_signers()
    signer = registry.get(key_id)
    if not isinstance(signer, dict):
        errors.append("witness: key_id is not in the witness registry")
    elif not receipt_signing.verify_digest(_digest(body), statement.get("signature", ""), signer.get("public_key", "")):
        errors.append("witness: Ed25519 statement signature failed")
    return errors


def load_witness_registry(path=None) -> dict:
    p = Path(path) if path else DEFAULT_REGISTRY
    doc = json.loads(p.read_text(encoding="utf-8"))
    return {w["key_id"]: w for w in doc.get("witnesses", [])}
