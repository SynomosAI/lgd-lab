#!/usr/bin/env python3
"""Lab Test Spec v0 — validate/register a proposed, authored test spec.

A registered spec is still only `proposed`: it does NOT edit lab-catalog.json and
does NOT make itself executable. Moving it into the catalogue needs review.
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

import jsonschema

HERE = Path(__file__).resolve().parent
SCHEMA = HERE / "lab-spec.schema.json"
SPECS = HERE / "specs"
FORBIDDEN = {"cmd", "command", "commands", "shell", "script", "exec", "argv"}


def _walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_keys(v)


def validate_spec(spec):
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errs = [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(spec)]
    bad = sorted({k for k in _walk_keys(spec) if k in FORBIDDEN})
    if bad:
        errs.append("executable-looking keys are not allowed in a proposed spec: " + ", ".join(bad))
    return errs


def register(path, dest=None):
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    errs = validate_spec(spec)
    if errs:
        raise ValueError("; ".join(errs))
    dest = Path(dest) if dest else SPECS
    dest.mkdir(parents=True, exist_ok=True)
    p = dest / (spec["spec_id"] + ".json")
    p.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", help="spec JSON file to validate and write to specs/")
    ap.add_argument("--check", action="store_true", help="validate specs/*.json")
    a = ap.parse_args()
    if a.register:
        p = register(a.register)
        print("registered proposed spec:", p)
        return 0
    if a.check:
        errs = []
        for f in sorted(SPECS.glob("*.json")):
            e = validate_spec(json.loads(f.read_text(encoding="utf-8")))
            if e:
                errs.append(f.name + ": " + "; ".join(e))
        print("check:", "PASS" if not errs else "FAIL")
        for e in errs: print(" -", e)
        return 0 if not errs else 1
    ap.print_help(); return 2


if __name__ == "__main__":
    raise SystemExit(main())
