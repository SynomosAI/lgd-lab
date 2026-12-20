#!/usr/bin/env python3
"""A small Merkle transparency log for the public sample receipts.

Leaves are SHA-256(0x00 || payload_sha256); nodes are SHA-256(0x01 || left || right).
The ordered list, root and per-receipt inclusion proofs live in receipt-log.json.
The root is signed by the public demo signer; that proves who signed the root,
not that the receipts are true, independent or certified.

    python lab-v0/receipt_log.py build
    python lab-v0/receipt_log.py verify
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402
import signer_authority  # noqa: E402
from jcs8785 import canonicalize  # noqa: E402

SCHEMA = "lgd-lab-receipt-log/0.1"
KEY_ID = "lab-demo-20261220"


def _leaf_bytes(payload_hex: str) -> bytes:
    return hashlib.sha256(b"\x00" + bytes.fromhex(payload_hex)).digest()


def leaf_hash(payload_hex: str) -> str:
    return _leaf_bytes(payload_hex).hex()


def node_hash(left_hex: str, right_hex: str) -> str:
    return hashlib.sha256(b"\x01" + bytes.fromhex(left_hex) + bytes.fromhex(right_hex)).hexdigest()


def _split(tree_size: int) -> int:
    # largest power of two strictly less than tree_size (tree_size >= 2)
    return 1 << ((tree_size - 1).bit_length() - 1)


def merkle_root(leaves: list[str]) -> str:
    if not leaves:
        raise ValueError("an empty log has no root")
    if len(leaves) == 1:
        return leaves[0]
    k = _split(len(leaves))
    return node_hash(merkle_root(leaves[:k]), merkle_root(leaves[k:]))


def inclusion_proof(leaves: list[str], index: int) -> list[str]:
    n = len(leaves)
    if not (0 <= index < n):
        raise ValueError("index outside the tree")
    if n == 1:
        return []
    k = _split(n)
    if index < k:
        return inclusion_proof(leaves[:k], index) + [merkle_root(leaves[k:])]
    return inclusion_proof(leaves[k:], index - k) + [merkle_root(leaves[:k])]


def _reconstruct(leaf: str, index: int, tree_size: int, proof: list[str]):
    if not (0 <= index < tree_size):
        return None
    if tree_size == 1:
        return leaf if not proof else None
    if not proof:
        return None
    sibling = proof[-1]
    lower = proof[:-1]
    k = _split(tree_size)
    if index < k:
        left = _reconstruct(leaf, index, k, lower)
        return None if left is None else node_hash(left, sibling)
    right = _reconstruct(leaf, index - k, tree_size - k, lower)
    return None if right is None else node_hash(sibling, right)


def verify_inclusion(leaf: str, index: int, tree_size: int, proof: list[str], root: str) -> bool:
    try:
        return _reconstruct(leaf, index, tree_size, proof) == root
    except (ValueError, TypeError):
        return False


def checkpoint_message(tree_size: int, root: str) -> bytes:
    return canonicalize({"schema": SCHEMA, "tree_size": tree_size, "root_sha256": root})


def _sorted_receipts(receipts):
    return sorted(receipts, key=lambda r: r.get("report_id", ""))


def build_log(receipts: list[dict], *, signer_seed: Path | None = None,
              as_of: str | None = None) -> dict:
    receipts = _sorted_receipts(receipts)
    errors = []
    for r in receipts:
        errors.extend("%s: %s" % (r.get("report_id"), e) for e in receipt_integrity.check_integrity(r))
    if errors:
        raise ValueError("cannot build log: " + "; ".join(errors))
    entries = []
    leaves = []
    for i, r in enumerate(receipts):
        digest = r["integrity"]["payload_sha256"]
        lh = leaf_hash(digest)
        leaves.append(lh)
        entries.append({"index": i, "report_id": r["report_id"], "payload_sha256": digest, "leaf_hash": lh})
    root = merkle_root(leaves)
    proofs = {r["report_id"]: {"index": i, "audit_path": inclusion_proof(leaves, i)}
              for i, r in enumerate(receipts)}
    seed = signer_seed or (HERE / "keys" / (KEY_ID + ".seed"))
    private_key = receipt_signing.load_private_key(seed)
    signer_authority.require_authority(KEY_ID, "sign_receipt",
                                       as_of or date.today().isoformat())
    msg_digest = hashlib.sha256(checkpoint_message(len(receipts), root)).hexdigest()
    return {
        "schema": SCHEMA,
        "hash": "sha256",
        "leaf_prefix": "00",
        "node_prefix": "01",
        "tree_size": len(receipts),
        "root_sha256": root,
        "entries": entries,
        "inclusion_proofs": proofs,
        "checkpoint": {
            "alg": receipt_signing.ALG,
            "key_id": KEY_ID,
            "signature": receipt_signing.sign_digest(msg_digest, private_key),
        },
    }


def verify_log(log: dict, receipts: list[dict], signers=None) -> list[str]:
    errors = []
    if log.get("schema") != SCHEMA:
        errors.append("log: schema must be %r" % SCHEMA)
    entries = log.get("entries")
    if not isinstance(entries, list) or not entries:
        return errors + ["log: entries missing or empty"]
    if log.get("tree_size") != len(entries):
        errors.append("log: tree_size does not match entries")
    receipts = _sorted_receipts(receipts)
    by_id = {r.get("report_id"): r for r in receipts}
    if set(by_id) != {e.get("report_id") for e in entries}:
        errors.append("log: receipt set differs from log entries")
    leaves = []
    for i, e in enumerate(entries):
        if e.get("index") != i:
            errors.append("log: entry index mismatch at %d" % i)
        r = by_id.get(e.get("report_id"))
        if r is None:
            errors.append("log: entry %d has unknown report_id" % i)
            continue
        errors.extend("%s: %s" % (r.get("report_id"), x) for x in receipt_integrity.check_integrity(r, signers))
        digest = r.get("integrity", {}).get("payload_sha256")
        if e.get("payload_sha256") != digest:
            errors.append("log: entry %d payload_sha256 does not match receipt" % i)
        expected_leaf = leaf_hash(digest) if isinstance(digest, str) else None
        if e.get("leaf_hash") != expected_leaf:
            errors.append("log: entry %d leaf_hash does not match receipt" % i)
        leaves.append(e.get("leaf_hash"))
    if not all(isinstance(x, str) for x in leaves):
        return errors + ["log: a leaf hash is not a string"]
    try:
        root = merkle_root(leaves)
    except ValueError:
        return errors + ["log: cannot compute root"]
    if log.get("root_sha256") != root:
        errors.append("log: root_sha256 does not match the recomputed root")
    for i, e in enumerate(entries):
        p = (log.get("inclusion_proofs") or {}).get(e.get("report_id"))
        if not isinstance(p, dict):
            errors.append("log: missing inclusion proof for entry %d" % i)
            continue
        if p.get("index") != i or not verify_inclusion(leaves[i], i, len(leaves), p.get("audit_path") or [], root):
            errors.append("log: inclusion proof failed for entry %d" % i)
    cp = log.get("checkpoint")
    if not isinstance(cp, dict):
        errors.append("log: checkpoint missing")
    else:
        registry = signers if signers is not None else receipt_signing.load_signers()
        signer = registry.get(cp.get("key_id"))
        # Verify the signature over the values the log DECLARES, not over the
        # values recomputed from the leaves. Otherwise a changed root would be
        # "verified" against the old root's signature (the root mismatch above
        # catches it, but the checkpoint must also be bound to the declared log).
        try:
            msg_digest = hashlib.sha256(checkpoint_message(log.get("tree_size"), log.get("root_sha256"))).hexdigest()
        except (TypeError, ValueError):
            errors.append("log: checkpoint fields are not canonicalizable")
        else:
            if not isinstance(signer, dict) or not receipt_signing.verify_digest(
                    msg_digest, cp.get("signature", ""), signer.get("public_key", "")):
                errors.append("log: checkpoint signature failed")
    return errors


def _load_receipts(root: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(root).glob("LAB-*.json"))]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=("build", "verify"))
    a = ap.parse_args(argv)
    receipts = _load_receipts(HERE / "receipts")
    log_path = HERE / "receipt-log.json"
    if a.action == "build":
        log = build_log(receipts)
        log_path.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps({"tree_size": log["tree_size"], "root_sha256": log["root_sha256"],
                          "checkpoint_key": log["checkpoint"]["key_id"]}, ensure_ascii=False))
        return 0
    log = json.loads(log_path.read_text(encoding="utf-8"))
    errors = verify_log(log, receipts)
    print(json.dumps({"ok": not errors, "tree_size": log.get("tree_size"), "errors": errors},
                     ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
