#!/usr/bin/env python3
"""LGD four-value claim outcome — a small layer above a Lab receipt.

A receipt records what a measurement run reported. It does not by itself tell a
relying party whether a particular claim may be relied on. This module evaluates
one claim against one sealed receipt and a stated requirement, and returns one
of the four LGD check outcomes:

    REFUSE > NOT EVALUABLE > STALE > ALLOW

Gates are checked in a fixed order and stop at the first non-PASS gate; later
gates are recorded NOT_EVALUATED because they were not reached. This is a
prototype semantics, not a formal proof and not an authorisation.
"""
from __future__ import annotations

from datetime import date

from receipt_integrity import check_integrity, NotEvaluable

SCHEMA = "lgd-lab-claim-outcome/0.1"
GATE_ORDER = ("receipt_integrity", "scope_match", "evidence_level", "independence", "freshness")
RANKS = {"E0": 0, "E1": 1, "E2": 2, "E3": 3, "E4": 4}
OUTCOMES = ("REFUSE", "NOT EVALUABLE", "STALE", "ALLOW")


def _parse_date(value):
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _gate(name, status, detail):
    return {"name": name, "status": status, "detail": detail}


def _scope_leaves(scope, prefix=()):
    if isinstance(scope, dict):
        for k, v in scope.items():
            yield from _scope_leaves(v, prefix + (k,))
    else:
        yield prefix, scope


def evaluate_claim(receipt: dict, requirement: dict) -> dict:
    """Evaluate a claim requirement against one receipt.

    requirement keys:
      required_evidence_level : E0..E4 (default E0)
      require_independent     : bool (default False)
      as_of, valid_until      : ISO dates; both required for a freshness PASS
      scope                   : optional nested dict; every leaf must exactly match the receipt
      claim_id, claim         : optional display fields

    Gate status is PASS / FAIL / NOT_EVALUATED. A blocking gate determines the
    outcome: integrity FAIL -> REFUSE; freshness FAIL -> STALE; any
    NOT_EVALUATED -> NOT EVALUABLE. No other gate is allowed to fail softly.
    """
    gates = []
    blocking = None
    outcome = None

    # 1. Receipt integrity: is this the receipt that was sealed?
    integ = receipt.get("integrity")
    if not isinstance(integ, dict) or "payload_sha256" not in integ:
        gates.append(_gate("receipt_integrity", "NOT_EVALUATED", "integrity block is missing"))
        blocking, outcome = "receipt_integrity", "NOT EVALUABLE"
    else:
        try:
            errs = check_integrity(receipt)
        except NotEvaluable as exc:
            # the Ed25519 backend is absent: nothing was verified, so nothing is decided
            gates.append(_gate("receipt_integrity", "NOT_EVALUATED", str(exc)))
            blocking, outcome = "receipt_integrity", "NOT EVALUABLE"
            errs = None
        if errs:
            gates.append(_gate("receipt_integrity", "FAIL", "; ".join(errs)))
            blocking, outcome = "receipt_integrity", "REFUSE"
        elif errs is not None:
            gates.append(_gate("receipt_integrity", "PASS", "payload_sha256 and Ed25519 signature verify; authorship is not truth"))

    # 2. Scope: is this receipt about the subject/version the requirement names?
    if blocking is None:
        scope = requirement.get("scope")
        if scope is None:
            gates.append(_gate("scope_match", "PASS", "no structured scope requirement declared"))
        elif not isinstance(scope, dict) or not scope:
            gates.append(_gate("scope_match", "NOT_EVALUATED", "scope must be a non-empty object"))
            blocking, outcome = "scope_match", "NOT EVALUABLE"
        else:
            scope_errors = []
            for path, wanted in _scope_leaves(scope):
                cur = receipt
                found = True
                for part in path:
                    if isinstance(cur, dict) and part in cur:
                        cur = cur[part]
                    else:
                        found = False
                        break
                label = ".".join(str(x) for x in path)
                if not found:
                    scope_errors.append("missing scope field %s" % label)
                elif cur != wanted:
                    scope_errors.append("scope field %s does not match" % label)
            if scope_errors:
                gates.append(_gate("scope_match", "NOT_EVALUATED", "; ".join(scope_errors)[:700]))
                blocking, outcome = "scope_match", "NOT EVALUABLE"
            else:
                gates.append(_gate("scope_match", "PASS", "all declared scope fields match the receipt"))

    # 3. Evidence level.
    if blocking is None:
        required = requirement.get("required_evidence_level", "E0")
        have = receipt.get("evidence_level")
        if required not in RANKS or have not in RANKS:
            gates.append(_gate("evidence_level", "NOT_EVALUATED", "unrecognised evidence level: have=%r required=%r" % (have, required)))
            blocking, outcome = "evidence_level", "NOT EVALUABLE"
        elif RANKS[have] < RANKS[required]:
            gates.append(_gate("evidence_level", "NOT_EVALUATED", "receipt has %s, requirement is %s; absence of evidence is not a pass" % (have, required)))
            blocking, outcome = "evidence_level", "NOT EVALUABLE"
        else:
            gates.append(_gate("evidence_level", "PASS", "receipt has %s, requirement is %s" % (have, required)))

    # 4. Independence requirement.
    if blocking is None:
        if not requirement.get("require_independent", False):
            gates.append(_gate("independence", "PASS", "independent reproduction was not required for this claim"))
        elif (receipt.get("independence") or {}).get("independent") is True:
            gates.append(_gate("independence", "PASS", "receipt declares an independent run"))
        else:
            gates.append(_gate("independence", "NOT_EVALUATED", "an independent run is required; the receipt does not declare one"))
            blocking, outcome = "independence", "NOT EVALUABLE"

    # 5. Freshness. The prototype has no receipt-level valid_until yet, so the
    # requirement carries the window explicitly.
    if blocking is None:
        as_of = _parse_date(requirement.get("as_of"))
        valid_until = _parse_date(requirement.get("valid_until"))
        if as_of is None or valid_until is None:
            gates.append(_gate("freshness", "NOT_EVALUATED", "as_of and valid_until must be ISO dates to assess freshness"))
            blocking, outcome = "freshness", "NOT EVALUABLE"
        elif as_of > valid_until:
            gates.append(_gate("freshness", "FAIL", "as_of %s is after valid_until %s" % (as_of, valid_until)))
            blocking, outcome = "freshness", "STALE"
        else:
            gates.append(_gate("freshness", "PASS", "as_of %s is on or before valid_until %s" % (as_of, valid_until)))

    # The fixed order is part of the contract: gates after a blocking one were
    # not reached and are reported as such (not as additional refusals).
    if blocking is not None:
        for name in GATE_ORDER[len(gates):]:
            gates.append(_gate(name, "NOT_EVALUATED", "not reached: blocked by %s" % blocking))

    if outcome is None:
        outcome = "ALLOW"

    if blocking is None:
        next_action = ("all declared gates passed for this requirement; obtain an explicit "
                       "authorisation before relying — an ALLOW outcome is not an entitlement")
    elif blocking == "receipt_integrity":
        next_action = ("provide an intact, correctly signed receipt; a changed body or an invalid "
                       "signature is not repaired by argument")
    elif blocking == "scope_match":
        next_action = ("obtain a receipt whose subject/version/scope matches the declared requirement; "
                       "a receipt about another subject or commit does not support this claim")
    elif blocking == "evidence_level":
        next_action = ("submit evidence at the required level (E3+ requires an independent rerun), "
                       "then evaluate this claim again")
    elif blocking == "independence":
        next_action = ("add a declaration of independent reproduction, or drop the independence "
                       "requirement if this use does not need it; otherwise the result stays NOT EVALUABLE")
    elif blocking == "freshness":
        next_action = ("re-evaluate with an as_of inside the declared validity window, or issue a "
                       "fresh requirement; do not present an expired result as ALLOW")
    else:
        next_action = "inspect first_blocking_gate and supply the missing evidence it names"

    return {
        "schema": SCHEMA,
        "claim_id": requirement.get("claim_id"),
        "claim": requirement.get("claim"),
        "receipt_id": receipt.get("report_id"),
        "outcome": outcome,
        "first_blocking_gate": blocking,
        "gates": gates,
        "next_action": next_action,
        "not_claimed": [
            "a check outcome is not an authorisation or a release decision",
            "this does not prove the claim beyond the gates named here",
            "a valid signature proves authorship of this digest only; it is not truth or authority",
            "not a certification, accreditation or independent third-party review",
        ],
    }
