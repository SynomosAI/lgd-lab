#!/usr/bin/env python3
"""Remediation registry checker — the P2 detector for Lab findings.

It joins an observed reason code to the remediation registry and reports:
  ready          — an actionable_v1 entry has command + field + acceptance text
  manual         — text_only_v0; a human must act, not auto-fix
  not_evaluable  — code/registry entry is missing or malformed
If a post-fix reason-code list is supplied (`--after`), the only claim is
whether that same code is still present. It never turns absence of one code
into a PASS, never runs the command, and never edits a record.

Usage:
  python lab-v0/remediation_check.py --findings BATCH_ROOT_ABSENT
  python lab-v0/remediation_check.py --findings BATCH_ROOT_ABSENT --after CLAIM_TOO_THIN
  python lab-v0/remediation_check.py --audit-registry
  python lab-v0/remediation_check.py --audit-registry --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_REGISTRY = HERE / "remedies-v0.json"
SCHEMA = "lgd-lab-remediation-report/0.1"
REQUIRED_ACTIONABLE = ("next_command", "where_to_fix", "expected_when_fixed")


def load_registry(path=None) -> dict:
    p = Path(path) if path else DEFAULT_REGISTRY
    return json.loads(p.read_text(encoding="utf-8"))


def _action_text(entry):
    wt = entry.get("what_to_change") if isinstance(entry, dict) else None
    if isinstance(wt, dict):
        return wt.get("en") or wt.get("zh") or ""
    return wt if isinstance(wt, str) else ""


def audit_registry(registry: dict) -> dict:
    """Check the registry is usable; no external truth is implied."""
    errors = []
    codes = registry.get("codes")
    if not isinstance(codes, dict) or not codes:
        return {"ok": False, "errors": ["codes must be a non-empty object"], "counts": {}}
    kind_counts = {}
    for code, entry in sorted(codes.items()):
        if not isinstance(entry, dict):
            errors.append("%s: entry must be an object" % code)
            continue
        kind = entry.get("kind")
        kind_counts[kind] = kind_counts.get(kind, 0) + 1
        if not _action_text(entry).strip():
            errors.append("%s: missing what_to_change text" % code)
        if kind == "actionable_v1":
            missing = [k for k in REQUIRED_ACTIONABLE
                       if not isinstance(entry.get(k), str) or not entry.get(k, "").strip()]
            if missing:
                errors.append("%s: actionable_v1 missing %s" % (code, ", ".join(missing)))
        elif kind != "text_only_v0":
            errors.append("%s: unknown kind %r" % (code, kind))
    return {"ok": not errors, "errors": errors,
            "counts": {"codes": len(codes), **kind_counts}}


def classify_finding(code: str, registry: dict) -> dict:
    entry = (registry.get("codes") or {}).get(code)
    if not isinstance(entry, dict):
        return {"finding_id": code, "state": "not_evaluable",
                "why": "reason code has no remediation entry"}
    out = {"finding_id": code, "state": "manual", "kind": entry.get("kind"),
           "action": _action_text(entry), "why": "text_only_v0: human action and judgement required"}
    if entry.get("kind") == "actionable_v1":
        missing = [k for k in REQUIRED_ACTIONABLE
                   if not isinstance(entry.get(k), str) or not entry.get(k, "").strip()]
        if missing:
            return {"finding_id": code, "state": "not_evaluable", "kind": entry.get("kind"),
                    "why": "actionable_v1 is missing: " + ", ".join(missing)}
        out.update({"state": "ready", "next_command": entry.get("next_command"),
                    "where_to_fix": entry.get("where_to_fix"),
                    "expected_when_fixed": entry.get("expected_when_fixed"),
                    "why": "executable remediation entry; the command still has to be run"})
    elif entry.get("kind") != "text_only_v0":
        out["state"] = "not_evaluable"
        out["why"] = "unknown registry kind %r" % (entry.get("kind"),)
    return out


def check(findings, registry, after=None) -> dict:
    """Return remediation actions and (optionally) same-code recheck state.

    `after` is a reason-code list observed after an attempted fix. Absence of
    the code is reported as `cleared_on_recheck`; it is explicitly NOT a PASS.
    """
    if isinstance(findings, str):
        findings = [x.strip() for x in findings.split(",") if x.strip()]
    after_set = None if after is None else set(after if not isinstance(after, str)
                                              else [x.strip() for x in after.split(",") if x.strip()])
    rows = []
    for code in findings:
        row = classify_finding(code, registry)
        if after_set is not None:
            if code not in after_set:
                row = {**row, "state": "cleared_on_recheck",
                       "why": "this reason code is absent from the supplied after list; this is not a PASS"}
            elif row["state"] in ("ready", "manual"):
                row = {**row, "state": "still_present",
                       "why": "this reason code is still in the supplied after list"}
        rows.append(row)
    return {"schema": SCHEMA, "scope": "reason-code remediation status only; not a verdict, not a safety claim",
            "findings": rows, "after_supplied": after_set is not None}


def _emit(obj, as_json: bool, as_text: str) -> None:
    if as_json:
        print(json.dumps(obj, ensure_ascii=False, indent=2))
    else:
        print(as_text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check LGD Lab reason codes against the remediation registry")
    ap.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    ap.add_argument("--findings", help="comma-separated reason codes")
    ap.add_argument("--findings-file", help="JSON list of codes or {reason_codes: []}")
    ap.add_argument("--after", help="comma-separated reason codes observed after an attempted fix")
    ap.add_argument("--after-file", help="JSON list of codes observed after an attempted fix")
    ap.add_argument("--audit-registry", action="store_true", help="validate the remediation registry itself")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    registry = load_registry(a.registry)
    if a.audit_registry:
        r = audit_registry(registry)
        _emit(r, a.json, ("registry OK: %s" % json.dumps(r["counts"], ensure_ascii=False)) if r["ok"]
              else "registry errors:\n" + "\n".join(r["errors"]))
        return 0 if r["ok"] else 1
    if not a.findings and not a.findings_file:
        ap.error("pass --findings, --findings-file or --audit-registry")
    try:
        findings = (json.loads(Path(a.findings_file).read_text(encoding="utf-8"))
                    if a.findings_file else a.findings)
        if isinstance(findings, dict):
            findings = findings.get("reason_codes", findings.get("findings", []))
        if isinstance(findings, list) and findings and isinstance(findings[0], dict):
            findings = [x.get("reason_code") or x.get("finding_id") for x in findings]
        after = None
        if a.after_file:
            after = json.loads(Path(a.after_file).read_text(encoding="utf-8"))
            if isinstance(after, dict):
                after = after.get("reason_codes", after.get("findings", []))
            if isinstance(after, list) and after and isinstance(after[0], dict):
                after = [x.get("reason_code") or x.get("finding_id") for x in after]
        elif a.after:
            after = a.after
        report = check(findings, registry, after)
    except Exception as exc:  # noqa: BLE001
        print("cannot read finding input: %s" % exc, file=sys.stderr)
        return 2
    lines = ["%s  %s  %s" % (row["finding_id"], row["state"], row["why"]) for row in report["findings"]]
    _emit(report, a.json, "\n".join(lines) or "(no findings supplied)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
