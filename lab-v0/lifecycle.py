#!/usr/bin/env python3
"""Signed lifecycle events: withdraw or supersede a receipt without deleting it.

A receipt remains historical evidence. Its current dependence status can change:
- withdraw: the receipt must no longer support an ALLOW outcome;
- supersede: point to a replacement receipt.

apply() only downgrades ALLOW-like results to STALE. REFUSE / NOT EVALUABLE keep
their higher priority. This is not an authorisation decision and the signer's
authority to withdraw is not verified here.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import receipt_integrity  # noqa: E402
import receipt_signing  # noqa: E402
import signer_authority  # noqa: E402

SCHEMA = "lgd-lab-lifecycle-event/0.1"
KEY_ID = "lab-demo-20261220"
ACTIONS = ("withdraw", "supersede")


def _private_key():
    return receipt_signing.load_private_key(HERE / "keys" / (KEY_ID + ".seed"))


def build(event_id: str, action: str, target_report_id: str, effective_at: str, reason: str,
          replacement_report_id: str | None = None) -> dict:
    if action not in ACTIONS:
        raise ValueError("unknown lifecycle action")
    if action == "supersede" and (not replacement_report_id or replacement_report_id == target_report_id):
        raise ValueError("supersede requires a different replacement_report_id")
    doc = {
        "schema": SCHEMA,
        "event_id": event_id,
        "action": action,
        "target_report_id": target_report_id,
        "replacement_report_id": replacement_report_id,
        "effective_at": effective_at,
        "reason": reason,
        "note": "Lifecycle event. The signature binds this statement; it does not by itself verify signer authority.",
    }
    return signer_authority.sign_object(doc, KEY_ID, _private_key(), effective_at)


def verify_event(event: dict) -> list[str]:
    errs = list(receipt_integrity.check_integrity(event))
    if event.get("schema") != SCHEMA:
        errs.append("lifecycle: schema must be %r" % SCHEMA)
    if event.get("action") not in ACTIONS:
        errs.append("lifecycle: unknown action")
    if not event.get("target_report_id") or not event.get("effective_at"):
        errs.append("lifecycle: target_report_id and effective_at are required")
    if event.get("action") == "supersede":
        r = event.get("replacement_report_id")
        if not r or r == event.get("target_report_id"):
            errs.append("lifecycle: supersede needs a different replacement_report_id")
    return errs


def state_of(report_id: str, events, as_of: str) -> dict:
    """Effective lifecycle state at as_of (ISO date strings, lexicographically ordered)."""
    active = []
    for event in events or []:
        if event.get("target_report_id") != report_id:
            continue
        errs = verify_event(event)
        if errs:
            return {"status": "invalid", "errors": errs, "effective_event_id": event.get("event_id")}
        if event.get("effective_at", "") <= as_of:
            active.append(event)
    active.sort(key=lambda e: (e.get("effective_at", ""), e.get("event_id", "")))
    state = {"status": "active", "effective_event_id": None, "replacement_report_id": None}
    for event in active:
        if event["action"] == "withdraw":
            state = {"status": "withdrawn", "effective_event_id": event.get("event_id"),
                     "replacement_report_id": None}
        elif event["action"] == "supersede":
            state = {"status": "superseded", "effective_event_id": event.get("event_id"),
                     "replacement_report_id": event.get("replacement_report_id")}
    return state


def apply(outcome: dict, report_id: str, events, as_of: str) -> dict:
    """Attach lifecycle state; downgrade ALLOW to STALE when no longer current."""
    result = copy.deepcopy(outcome)
    state = state_of(report_id, events, as_of)
    result["lifecycle"] = state
    if state.get("status") == "invalid":
        result["outcome"] = "NOT EVALUABLE"
        result["first_blocking_gate"] = "lifecycle"
        result["next_action"] = "provide signed lifecycle events with valid integrity and fields, then re-evaluate"
        return result
    if state["status"] != "active" and result.get("outcome") not in ("REFUSE", "NOT EVALUABLE", "STALE"):
        result.setdefault("gates", []).append({
            "name": "lifecycle",
            "status": "FAIL",
            "detail": "%s via %s" % (state["status"], state.get("effective_event_id")),
        })
        result["outcome"] = "STALE"
        result["first_blocking_gate"] = "lifecycle"
        result["next_action"] = (
            "do not rely on this withdrawn/superseded receipt; use the replacement or request re-evaluation"
            if state.get("status") == "withdrawn" else
            "use the replacement receipt %s, or re-evaluate" % state.get("replacement_report_id")
        )
    return result
