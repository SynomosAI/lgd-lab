#!/usr/bin/env python3
"""Bounded test for SPEC-20261220-0001 — RFC 9162 SHA-256 hash-tree inclusion vectors.

verify_inclusion(leaf_data, index, size, inclusion_path, root) -> bool

The RFC 9162 verification loop, hashlib only. Vectors: lab-v0/vectors/scitt-rfc9162/v1
(5 expected.json files) copied from ietf-wg-scitt/examples PR #6 at head a00df013f9.
This is the test the proposed spec describes; it is bounded to these five vectors.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
VECTORS = HERE / "vectors" / "scitt-rfc9162" / "v1"


def leaf_hash(data):
    return hashlib.sha256(b"\x00" + data).digest()


def node_hash(a, b):
    return hashlib.sha256(b"\x01" + a + b).digest()


def verify_inclusion(leaf_data, index, size, path, root):
    """Return True iff the inclusion proof for leaf_data at index in a tree of size folds to root."""
    if size <= 0 or index < 0 or index >= size:
        return False
    fn, sn = index, size - 1
    r = leaf_hash(leaf_data)
    for p in path:
        if sn == 0:
            return False
        if (fn & 1) or fn == sn:
            r = node_hash(p, r)
            while not (fn & 1) and fn != 0:
                fn >>= 1
                sn >>= 1
        else:
            r = node_hash(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == root


def run(vectors_dir=None):
    vd = Path(vectors_dir) if vectors_dir else VECTORS
    items = []
    for d in sorted(p for p in vd.iterdir() if p.is_dir()):
        e = json.loads((d / "expected.json").read_text(encoding="utf-8"))
        leaf = bytes.fromhex(e["leaf_entry"]["leaf_input_hex"])
        path = [bytes.fromhex(x) for x in e["inclusion_path"]]
        root = bytes.fromhex(e["root_true"])
        got = verify_inclusion(leaf, e["leaf_index"], e["tree_size"], path, root)
        expected = (e["result"] == "VALID")
        items.append({"id": d.name, "result": e["result"], "expected_true": expected,
                      "got": got, "agree": got == expected})
    agree = sum(1 for i in items if i["agree"])
    return {"spec_id": "SPEC-20261220-0001", "vectors_dir": str(vd).replace("\\", "/"),
            "total": len(items), "agree": agree, "items": items}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vectors", default=None)
    a = ap.parse_args()
    r = run(a.vectors)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    raise SystemExit(0 if r["agree"] == r["total"] and r["total"] == 5 else 1)


if __name__ == "__main__":
    main()
