#!/usr/bin/env python3
"""Signed, hash-chained, append-only signer-lifecycle ledger (demo).

The signer registry's `history` list is mutable JSON. This module adds a
separate JSONL ledger whose entries each embed the previous entry's payload
SHA-256 and are signed through the shared signer_authority gate. Each append
opens the file in append mode; verification recomputes the chain and every
Ed25519 signature.

This is not a transparency service and cannot detect whole-file replacement /
truncation without an external anchor. The public demo key is not a real
identity. Authority is checked when an entry is appended; verification checks
signatures and chain integrity, not historical permission state.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402
import signer_authority  # noqa: E402

SCHEMA = "lgd-lab-signer-ledger/0.1"
ENTRY_SCHEMA = "lgd-lab-signer-ledger-entry/0.1"
ANCHOR_SCHEMA = "lgd-lab-signer-ledger-anchor/0.1"
GENESIS = "0" * 64


def tail_sha256(entries: list[dict]) -> str:
    """Payload digest of the last entry, or GENESIS for an empty ledger."""
    if not entries:
        return GENESIS
    return receipt_integrity.payload_sha256(entries[-1])


def verify_ledger(entries, signers=None) -> list[str]:
    """Return chain/signature errors; empty means intact in the local chain."""
    if not isinstance(entries, list):
        return ["ledger: must be a list of entries"]
    errors = []
    prev = GENESIS
    for n, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            errors.append("ledger: entry %d is not an object" % n)
            continue
        if entry.get("schema") != ENTRY_SCHEMA:
            errors.append("ledger: entry %d schema must be %r" % (n, ENTRY_SCHEMA))
        if entry.get("seq") != n:
            errors.append("ledger: entry %d seq is %r" % (n, entry.get("seq")))
        if entry.get("prev_sha256") != prev:
            errors.append("ledger: entry %d prev_sha256 does not match previous payload" % n)
        errors.extend("ledger: entry %d: %s" % (n, e)
                      for e in receipt_integrity.check_integrity(entry, signers))
        prev = receipt_integrity.payload_sha256(entry)
    return errors


def append_entry(entries, event: dict, key_id: str, private_key, signers=None) -> list[dict]:
    """Return a new list with a signed next entry; does not mutate the input.

    `event` must carry an ISO `at` date. The active signer must have the
    `sign_lifecycle` permission for that date (the shared sign_object gate).
    """
    if not isinstance(event, dict) or not isinstance(event.get("at"), str):
        raise ValueError("event must be an object with an ISO 'at' string")
    existing = verify_ledger(entries, signers)
    if existing:
        raise ValueError("refusing to append to invalid ledger: " + "; ".join(existing))
    body = {
        "schema": ENTRY_SCHEMA,
        "seq": len(entries) + 1,
        "prev_sha256": tail_sha256(entries),
        "at": event["at"],
        "event": copy.deepcopy(event),
    }
    signed = signer_authority.sign_object(body, key_id, private_key, event["at"], signers)
    return list(entries) + [signed]


def read_ledger(path: str | Path) -> list[dict]:
    entries = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError("ledger line %d is not JSON: %s" % (n, exc)) from exc
    return entries


def append_file(path: str | Path, event: dict, key_id: str, private_key, signers=None) -> list[dict]:
    """Verify the existing JSONL file, append exactly one line, return all entries."""
    path = Path(path)
    entries = read_ledger(path) if path.exists() else []
    out = append_entry(entries, event, key_id, private_key, signers)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out[-1], ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    return out


def make_anchor(entries: list[dict], key_id: str, private_key, as_of: str, signers=None) -> dict:
    """Return a signed checkpoint of entry count and tail payload digest.

    Retain this object separately (ideally externally). If an operator controls
    both ledger and anchor they can still replace both; this is not a
    transparency service. Authority is checked at checkpoint time.
    """
    errors = verify_ledger(entries, signers)
    if errors:
        raise ValueError("refusing to anchor invalid ledger: " + "; ".join(errors))
    body = {"schema": ANCHOR_SCHEMA, "ledger_schema": SCHEMA,
            "entries": len(entries), "tail_sha256": tail_sha256(entries)}
    return signer_authority.sign_object(body, key_id, private_key, as_of, signers)


def verify_anchor(anchor, entries: list[dict], signers=None) -> list[str]:
    """Compare a signed anchor to a ledger; catches truncation/extension vs the anchor."""
    errors = []
    if not isinstance(anchor, dict) or anchor.get("schema") != ANCHOR_SCHEMA:
        return ["anchor: schema must be %r" % ANCHOR_SCHEMA]
    if anchor.get("ledger_schema") != SCHEMA:
        errors.append("anchor: ledger_schema must be %r" % SCHEMA)
    if anchor.get("entries") != len(entries):
        errors.append("anchor: entries %r does not match ledger length %d"
                      % (anchor.get("entries"), len(entries)))
    if anchor.get("tail_sha256") != tail_sha256(entries):
        errors.append("anchor: tail_sha256 does not match ledger tail")
    errors.extend("anchor: " + e for e in receipt_integrity.check_integrity(anchor, signers))
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Verify an lgd-lab signer ledger JSONL")
    ap.add_argument("path", help="ledger JSONL path")
    ap.add_argument("--anchor", help="optional signed anchor JSON to compare")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        entries = read_ledger(a.path)
    except (OSError, ValueError) as exc:
        print("ledger read: %s" % exc)
        return 2
    errors = verify_ledger(entries)
    if a.anchor:
        try:
            anchor = json.loads(Path(a.anchor).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print("anchor read: %s" % exc)
            return 2
        errors += verify_anchor(anchor, entries)
    out = {"schema": SCHEMA, "entries": len(entries), "tail_sha256": tail_sha256(entries),
           "valid": not errors, "errors": errors}
    print(json.dumps(out, ensure_ascii=False, indent=2) if a.json else
          ("signer-ledger OK entries=%d tail=%s" % (len(entries), out["tail_sha256"])
           if not errors else "signer-ledger FAIL: " + "; ".join(errors)))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
