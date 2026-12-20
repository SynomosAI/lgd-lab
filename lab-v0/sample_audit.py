#!/usr/bin/env python3
"""Reproducible sample-audit plan derived from the signed receipt-log root.

The selection is deterministic given the checkpoint root:
sort the indices by SHA-256(root_bytes || uint32be(index)) and take the first k.
A plan says which receipts an auditor should re-check; it is not an audit result
and does not make any recheck claim.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

SCHEMA = "lgd-lab-sample-audit/0.1"
RULE = "sort indices by sha256(root_bytes||uint32be(index)) ascending, take first k, report in index order"


def sample_indices(tree_size: int, root_hex: str, k: int) -> list[int]:
    if k < 1 or k > tree_size:
        raise ValueError("sample size must be between 1 and tree_size")
    root = bytes.fromhex(root_hex)
    scored = sorted(range(tree_size), key=lambda i: hashlib.sha256(root + i.to_bytes(4, "big")).digest())
    return sorted(scored[:k])


def build(log: dict, k: int) -> dict:
    n = log.get("tree_size")
    entries = log.get("entries") or []
    if not isinstance(n, int) or n != len(entries):
        raise ValueError("log tree_size/entries mismatch")
    root = log.get("root_sha256")
    chosen = sample_indices(n, root, k)
    return {
        "schema": SCHEMA,
        "tree_size": n,
        "root_sha256": root,
        "sample_size": k,
        "rule": RULE,
        "selected_indices": chosen,
        "selected_report_ids": [entries[i].get("report_id") for i in chosen],
        "status": "selected_not_reviewed",
        "note": "A reproducible sampling plan only. No sampled receipt has been re-reviewed or independently audited.",
    }


def verify(audit: dict, log: dict) -> list[str]:
    errs = []
    if audit.get("schema") != SCHEMA:
        errs.append("audit: schema must be %r" % SCHEMA)
    if audit.get("root_sha256") != log.get("root_sha256") or audit.get("tree_size") != log.get("tree_size"):
        errs.append("audit: root/tree_size does not match the log")
    try:
        expected = sample_indices(log.get("tree_size"), log.get("root_sha256"), audit.get("sample_size"))
    except (ValueError, TypeError):
        return errs + ["audit: sample size invalid"]
    if audit.get("selected_indices") != expected:
        errs.append("audit: selected_indices do not follow the declared rule")
    entries = log.get("entries") or []
    if audit.get("selected_report_ids") != [entries[i].get("report_id") for i in expected]:
        errs.append("audit: selected_report_ids do not match the selected entries")
    if audit.get("status") != "selected_not_reviewed":
        errs.append("audit: this prototype only records a not-reviewed selection")
    return errs
