#!/usr/bin/env python3
"""LGD Lab MCP server — a tiny, stdlib-only stdio JSON-RPC surface.

It exposes three tools:
  * lgd_lab_explain           — static four-outcome semantics and boundaries
  * lgd_lab_check_receipt     — evaluate one receipt against one requirement
  * lgd_lab_make_request      — validate and draft a Lab Request (never submits)

Run with:  lgd-lab-mcp       (installed console script)
Transport: newline-delimited JSON-RPC over stdin/stdout.

Prototype only. It cannot authorise, sign, certify, submit, or change expectations.
"""
from __future__ import annotations

import json
import sys
from typing import Any

from claim_outcome import GATE_ORDER, OUTCOMES, RANKS, evaluate_claim  # noqa: E402
from lab_submit import validate as validate_request  # noqa: E402

PROTOCOL_FALLBACK = "2025-06-18"
SERVER_INFO = {"name": "lgd-lab", "version": "0.1.0"}
INSTRUCTIONS = (
    "LGD Lab public prototype (not a certification, not independent validation). "
    "Use lgd_lab_check_receipt only with a receipt and a stated requirement. "
    "ALLOW is only for that requirement and is not an authorisation. "
    "lgd_lab_make_request returns a draft only; it never submits anything."
)

TOOLS = [
    {
        "name": "lgd_lab_explain",
        "description": (
            "Explain the four LGD Lab check outcomes (ALLOW / REFUSE / NOT EVALUABLE / STALE), "
            "their precedence, the fixed gate order and the prototype boundary. Static, no input needed."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "lgd_lab_check_receipt",
        "description": (
            "Evaluate one LGD Lab receipt against one explicit claim requirement using the prototype "
            "claim_outcome semantics. Returns a four-outcome result with per-gate statuses. "
            "A check outcome is not an authorisation or certification."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["receipt", "requirement"],
            "properties": {
                "receipt": {
                    "description": "A Lab Receipt JSON object (or its JSON text).",
                    "type": ["object", "string"],
                },
                "requirement": {
                    "description": (
                        "The requirement to check against. Keys: required_evidence_level (E0-E4), "
                        "require_independent (bool), as_of and valid_until (ISO dates), optional scope (nested object)."
                    ),
                    "type": ["object", "string"],
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "lgd_lab_make_request",
        "description": (
            "Validate inputs and return a draft LGD Lab test request JSON. This only produces draft data; "
            "it does NOT submit a request, run an instrument or give a verdict. Submit separately via the "
            "GitHub Lab test request form."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["claim", "evidence", "requested_instrument"],
            "properties": {
                "claim": {"type": "string", "description": "A decidable claim, 20-4000 characters."},
                "evidence": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "1-50 public evidence URLs or repo paths.",
                },
                "requested_instrument": {"type": "string", "enum": ["ORB", "AITB"]},
                "subject": {"type": "object", "description": "Optional subject metadata (repo, commit, version)."},
                "negative_control": {"type": "string", "description": "Optional: what should make the test go red."},
                "test_design": {"type": "string", "description": "Optional free-text design note; recorded, not executed."},
                "domain_hints": {"type": "array", "items": {"type": "string"}},
            },
            "additionalProperties": False,
        },
    },
]


def _explain() -> dict:
    return {
        "schema": "lgd-lab-explain/0.1",
        "outcomes": list(OUTCOMES),
        "precedence": "REFUSE > NOT EVALUABLE > STALE > ALLOW",
        "gates": list(GATE_ORDER),
        "evidence_ranks": RANKS,
        "rules": [
            "Gates run in a fixed order and stop at the first non-PASS gate.",
            "Later gates are NOT_EVALUATED (not reached), not extra failures.",
            "ALLOW applies only to the stated requirement and is not an authorisation.",
            "A signature proves bytes/authorship, not truth, independence or authority.",
        ],
        "boundary": (
            "Public prototype only. Not a certification, accreditation, independent third-party review "
            "or legal judgment. External independent validation = 0."
        ),
    }


def _as_dict(value: Any, label: str) -> dict:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{label} is not valid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _check(arguments: dict) -> dict:
    receipt = _as_dict(arguments.get("receipt"), "receipt")
    requirement = _as_dict(arguments.get("requirement"), "requirement")
    return evaluate_claim(receipt, requirement)


def _make_request(arguments: dict) -> dict:
    allowed = ("claim", "evidence", "requested_instrument", "subject", "negative_control",
               "test_design", "domain_hints")
    draft = {key: arguments[key] for key in allowed if key in arguments}
    errors = validate_request(draft)
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "schema": "lgd-lab-request-draft/0.1",
        "draft": draft,
        "validation_errors": [],
        "submitted": False,
        "note": (
            "Draft only — nothing was submitted or executed. Submit via the GitHub Lab test request "
            "form; a maintainer then applies the lab-run label. A request is not a verdict."
        ),
    }


def _result(payload: dict, *, is_error: bool = False) -> dict:
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    return {
        "content": [{"type": "text", "text": text}],
        "structuredContent": payload,
        "isError": is_error,
    }


def _call_tool(name: str, arguments: dict) -> dict:
    try:
        if name == "lgd_lab_explain":
            if arguments not in ({}, None):
                raise ValueError("lgd_lab_explain takes no arguments")
            return _result(_explain())
        if name == "lgd_lab_check_receipt":
            return _result(_check(arguments or {}))
        if name == "lgd_lab_make_request":
            return _result(_make_request(arguments or {}))
        raise KeyError(name)
    except (ValueError, TypeError) as exc:
        return _result({"error": str(exc)}, is_error=True)


def _response(request_id: Any, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _error(request_id: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def handle(message: dict) -> dict | None:
    """Handle one JSON-RPC request object; return a response or None for notifications."""
    if not isinstance(message, dict):
        return _error(None, -32600, "Invalid Request")
    method = message.get("method")
    request_id = message.get("id")
    params = message.get("params") or {}
    if not isinstance(params, dict):
        params = {}
    if "id" not in message:
        return None
    if method == "initialize":
        version = params.get("protocolVersion") or PROTOCOL_FALLBACK
        return _response(request_id, {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": SERVER_INFO,
            "instructions": INSTRUCTIONS,
        })
    if method == "ping":
        return _response(request_id, {})
    if method == "tools/list":
        return _response(request_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments", {})
        if not isinstance(arguments, dict):
            return _error(request_id, -32602, "arguments must be an object")
        if not isinstance(name, str) or name not in {t["name"] for t in TOOLS}:
            return _error(request_id, -32602, f"unknown tool: {name}")
        return _response(request_id, _call_tool(name, arguments))
    return _error(request_id, -32601, f"Method not found: {method}")


def main() -> int:
    """Read newline-delimited JSON-RPC from stdin and write responses to stdout."""
    # MCP stdio is UTF-8 regardless of the platform/console default (Windows
    # often uses a legacy code page, which would corrupt em dashes and arrows).
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response = _error(None, -32700, "Parse error")
        else:
            try:
                response = handle(message)
            except Exception as exc:  # keep the transport alive; fail visibly in the response
                response = _error(message.get("id") if isinstance(message, dict) else None,
                                  -32603, f"Internal error: {exc}")
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
