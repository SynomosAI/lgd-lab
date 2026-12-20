#!/usr/bin/env python3
"""Sign or verify a Lab receipt with the public demo signer.

    python lab-v0/sign_receipt.py sign lab-v0/receipts/LAB-20261219-0001.json
    python lab-v0/sign_receipt.py verify lab-v0/receipts/LAB-20261219-0001.json

The seed in lab-v0/keys is public test material. It is not an identity, not a
real trust anchor, and not independent validation. A valid signature proves
only which registered key signed the payload digest.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402

DEFAULT_KEY_ID = "lab-demo-20261220"


def sign_file(path, key_id=DEFAULT_KEY_ID, seed_path=None) -> dict:
    path = Path(path)
    receipt = json.loads(path.read_text(encoding="utf-8"))
    registry = receipt_signing.load_signers()
    if key_id not in registry:
        raise SystemExit("unknown key_id %r in signer registry" % key_id)
    seed_path = Path(seed_path) if seed_path else HERE / "keys" / (key_id + ".seed")
    private_key = receipt_signing.load_private_key(seed_path)
    if receipt_signing.b64e(receipt_signing.public_key_bytes(private_key)) != registry[key_id].get("public_key"):
        raise SystemExit("seed does not match the registered public key for %s" % key_id)
    signed = receipt_integrity.sign_receipt(receipt, key_id, private_key)
    errors = receipt_integrity.check_integrity(signed, registry)
    if errors:
        raise SystemExit("refusing to write a receipt that fails verification: " + "; ".join(errors))
    path.write_text(json.dumps(signed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return signed


def verify_file(path) -> tuple[bool, list[str], str]:
    receipt = json.loads(Path(path).read_text(encoding="utf-8"))
    errors = receipt_integrity.check_integrity(receipt)
    state = ((receipt.get("integrity") or {}).get("signature") or {}).get("state", "missing")
    return (not errors), errors, state


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=("sign", "verify"))
    ap.add_argument("receipt")
    ap.add_argument("--key-id", default=DEFAULT_KEY_ID)
    ap.add_argument("--seed", default=None)
    a = ap.parse_args(argv)
    if a.action == "sign":
        signed = sign_file(a.receipt, a.key_id, a.seed)
        print(json.dumps({"signed": str(a.receipt), "key_id": a.key_id,
                          "signature": signed["integrity"]["signature"]}, ensure_ascii=False))
        return 0
    ok, errors, state = verify_file(a.receipt)
    print(json.dumps({"file": str(a.receipt), "ok": ok, "signature_state": state, "errors": errors},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
