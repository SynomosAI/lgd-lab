#!/usr/bin/env python3
"""LGD Lab command line — the smallest way to inspect a claim outcome.

Examples:
    lgd-lab demo
    lgd-lab check receipt.json --requirement requirement.json
    lgd-lab explain

The command is a prototype and local-only. It does not authorise an action and
it does not certify anything.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from claim_outcome import GATE_ORDER, OUTCOMES, RANKS, evaluate_claim  # noqa: E402

HERE = Path(__file__).resolve().parent
BOUNDARY = (
    "Prototype only — a check outcome is not an authorisation, a release decision, "
    "a certification or an independent third-party review."
)


class InputError(ValueError):
    """The user-supplied JSON could not be read as the minimal input shape."""


def load_json(path: str | Path) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError as exc:
        raise InputError(f"file not found: {path}") from exc
    except (OSError, UnicodeError) as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"{path} is not valid JSON: {exc}") from exc


def demo_inputs() -> tuple[dict, dict]:
    receipt = load_json(HERE / "receipts" / "LAB-20261219-0001.json")
    requirement = load_json(HERE / "demo-requirement.json")
    return receipt, requirement


def check(receipt: dict, requirement: dict) -> dict:
    if not isinstance(receipt, dict):
        raise InputError("receipt must be a JSON object")
    if not isinstance(requirement, dict):
        raise InputError("requirement must be a JSON object")
    return evaluate_claim(receipt, requirement)


def _render_text(result: dict) -> str:
    blocking = result.get("first_blocking_gate") or "none"
    lines = [
        "LGD Lab — check outcome (prototype)",
        f"Receipt: {result.get('receipt_id') or 'unknown'}",
        f"Claim:   {result.get('claim') or ''}",
        f"Outcome: {result.get('outcome')}",
        f"First blocking gate: {blocking}",
        "",
        "Gates (fixed order):",
    ]
    for index, gate in enumerate(result.get("gates", []), 1):
        lines.append(f"  {index}. {gate['status']}: {gate['name']} — {gate['detail']}")
    lines.extend(["", f"Next: {result.get('next_action', '')}", "", BOUNDARY])
    return "\n".join(lines)


def _print_result(result: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(_render_text(result))


def _explain(as_json: bool) -> dict:
    doc = {
        "schema": "lgd-lab-explain/0.1",
        "outcomes": list(OUTCOMES),
        "precedence": "REFUSE > NOT EVALUABLE > STALE > ALLOW",
        "gates": list(GATE_ORDER),
        "evidence_ranks": RANKS,
        "rules": [
            "Gates run in fixed order and stop at the first non-PASS gate.",
            "Later gates are NOT_EVALUATED (not reached), not extra failures.",
            "An ALLOW is only for the declared requirement; it is not authorisation.",
            "A signature proves bytes/authorship, not truth or independence.",
        ],
        "boundary": BOUNDARY,
    }
    if as_json:
        print(json.dumps(doc, ensure_ascii=False, indent=2))
    else:
        print("LGD Lab — four check outcomes (prototype)")
        print("Outcomes: ALLOW | REFUSE | NOT EVALUABLE | STALE")
        print("Resolution order: REFUSE > NOT EVALUABLE > STALE > ALLOW")
        print("Gates: " + " → ".join(GATE_ORDER))
        print("Evidence ranks: E0 (lowest) … E4 (highest, independence shown, not implied)")
        print("")
        for rule in doc["rules"]:
            print("• " + rule)
        print("")
        print(BOUNDARY)
    return doc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lgd-lab",
        description="Inspect an LGD Lab receipt against a claim requirement — locally, with no account.",
    )
    parser.add_argument("--version", action="version", version="%(prog)s 0.1.0")
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="evaluate the bundled sample receipt (ALLOW example)")
    demo.add_argument("--json", action="store_true", help="emit the result as JSON")

    chk = sub.add_parser("check", help="evaluate your receipt against your requirement")
    chk.add_argument("receipt", help="path to a Lab Receipt JSON object")
    chk.add_argument("--requirement", "-r", required=True, help="path to the requirement JSON object")
    chk.add_argument("--json", action="store_true", help="emit the result as JSON")

    exp = sub.add_parser("explain", help="show the four outcomes, gate order and boundaries")
    exp.add_argument("--json", action="store_true", help="emit the explanation as JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "demo":
            receipt, requirement = demo_inputs()
            _print_result(check(receipt, requirement), args.json)
            return 0
        if args.command == "check":
            _print_result(check(load_json(args.receipt), load_json(args.requirement)), args.json)
            return 0
        if args.command == "explain":
            _explain(args.json)
            return 0
    except InputError as exc:
        print(f"lgd-lab: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
