"""Tests for the Lab Receipt v0 prototype. Run: python -m pytest test_lab_v0.py -q."""
from __future__ import annotations
import copy
import json
import re
import sys
from datetime import date
from pathlib import Path

import jsonschema
import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_v0
import claim_outcome
import lab_auto
import receipt_integrity
import receipt_signing
import receipt_log
import sdjwt_receipt
import reliance_record
import precommitment
import sample_audit
import witness
import lifecycle
import dispute
import instrument_qualification
import adjudication
import catalogue
import record_test_run
import signer_authority
import nine_voice_lab


def _rs():
    return json.loads(json.dumps(lab_v0.load(), ensure_ascii=False))


def test_receipts_are_valid_against_schema():
    schema = json.loads((HERE / "lab-receipt.schema.json").read_text(encoding="utf-8"))
    rs = lab_v0.load()
    assert len(rs) == 3
    for r in rs:
        jsonschema.validate(r, schema)
    assert lab_v0.check(rs) == []
    assert [r["origin"] for r in rs].count("ORB") == 1
    assert [r["origin"] for r in rs].count("AITB") == 2
    assert any(r["verdict"] == "EXPECTED_RED" for r in rs)


def test_the_wall_keeps_external_receipts_separate_from_samples():
    wall_path = HERE / "wall.html"
    idx_path = HERE / "lab-index.json"
    original = (wall_path.read_bytes(), idx_path.read_bytes())
    try:
        lab_v0.render(lab_v0.load())
        wall = wall_path.read_text(encoding="utf-8")
        assert "Sample receipts only" in wall
        assert "ORB external receipts" in wall
        assert "bench outside runs: 6" in wall
        assert "sister-repo outside runs: 16" in wall
        assert "pending classification: 1" in wall
        idx = json.loads(idx_path.read_text(encoding="utf-8"))
        assert idx["stats"]["total"] == 3
        assert idx["external_registry"]["counts"]["bench_outside_run"] == 6
        assert idx["external_registry"]["counts"]["sister_repo_outside_run"] == 16
        assert idx["external_registry"]["counts"]["pending_classification"] == 1
        # stats for the sample remain the sample; external rows are not folded into them
        assert idx["stats"]["same_operator"] == 3
    finally:
        # Render uses the platform's newline style; the committed files are CRLF.
        # Keep this test read-only with respect to tracked files across Linux/Windows.
        wall_path.write_bytes(original[0])
        idx_path.write_bytes(original[1])


def test_remedies_exist_for_the_two_observed_uc30_reason_codes():
    r = json.loads((HERE / "remedies-v0.json").read_text(encoding="utf-8"))
    assert len(r["codes"]) == 37
    for code in ("STAGE_EVIDENCE_MISSING", "INCLUSION_MISMATCH"):
        assert r["codes"][code]["what_to_change"]["en"]
        assert r["codes"][code]["what_to_change"]["zh"]
    # Five high-value codes are actionable_v1 with a verified ORB command,
    # a JSON field path, and a bounded expected result; the rest stay text-only.
    actionable = sorted(k for k, v in r["codes"].items() if v["kind"] == "actionable_v1")
    assert actionable == sorted([
        "BATCH_ROOT_ABSENT", "BATCH_ROOT_MISMATCH", "CLAIM_TOO_THIN",
        "INCLUSION_PROOF_INVALID", "STAGE_EVIDENCE_MISSING",
    ])
    for code in actionable:
        v = r["codes"][code]
        assert v["next_command"] == "cd <orb-checkout> && python uc30/check_uc30.py <record.json>"
        assert v["where_to_fix"] and v["expected_when_fixed"]
        assert "this only clears this reason" in v["expected_when_fixed"]
    for code, v in r["codes"].items():
        if v["kind"] != "actionable_v1":
            assert v["kind"] == "text_only_v0"
            assert v["next_command"] is None


def test_every_remedy_has_a_fixture_reach_flag():
    r = json.loads((HERE / "remedies-v0.json").read_text(encoding="utf-8"))
    assert all(v.get("has_fixture_reach") is True for v in r["codes"].values())
    need_key = sorted(k for k, v in r["codes"].items() if v.get("requires_key"))
    assert need_key == ["STH_INVALID", "STH_KEY_ID_MISMATCH"]


def test_bench_health_shows_dated_states_including_the_red_branch():
    idx = json.loads((HERE / "lab-index.json").read_text(encoding="utf-8"))
    h = idx.get("bench_health") or {}
    benches = {b["name"]: b for b in h.get("benches", [])}
    assert "ORB" in benches and "AITB" in benches
    orb_results = " | ".join(str(s.get("result")) for s in benches["ORB"]["states"])
    assert "73/73" in orb_results
    assert "66/74" in orb_results
    wall = (HERE / "wall.html").read_text(encoding="utf-8")
    assert "Bench health" in wall and "66/74" in wall


def test_check_rejects_a_maintainer_run_marked_independent():
    rs = _rs()
    rs[0]["independence"]["independent"] = True
    errs = lab_v0.check(rs)
    assert any("independence" in e or "independent" in e for e in errs)


def test_check_rejects_pass_with_nonzero_not_passed():
    rs = _rs()
    rs[0]["counts"]["not_passed"] = 1
    errs = lab_v0.check(rs)
    assert any("not_passed" in e for e in errs)


def test_expected_red_is_not_pass():
    rs = lab_v0.load()
    selftest = [r for r in rs if r["report_id"] == "LAB-20261219-0003"][0]
    assert selftest["verdict"] == "EXPECTED_RED"
    assert selftest["counts"]["FAIL"] == 3
    assert selftest["counts"]["PASS"] == 1


def test_receipts_have_an_rfc8785_digest_and_verify_with_the_registered_demo_signer():
    rs = lab_v0.load()
    for r in rs:
        integ = r["integrity"]
        assert integ["canonicalization"] == receipt_integrity.CANONICALIZATION
        assert integ["canonicalization"] == "RFC8785"
        assert re.fullmatch(r"[0-9a-f]{64}", integ["payload_sha256"])
        assert integ["payload_sha256"] == receipt_integrity.payload_sha256(r)
        sig = integ["signature"]
        assert sig["state"] == "signed"
        assert sig["alg"] == "Ed25519"
        assert sig["key_id"] == "lab-demo-20261220"
        assert "verified" not in sig  # the verifier computes it; the receipt must not assert it
        assert receipt_integrity.check_integrity(r) == []


def test_rfc8785_canonical_json_uses_utf16_key_order_and_short_numbers():
    # U+1F602 sorts before U+FB33 in UTF-16 code units, unlike code-point order.
    got = receipt_integrity.canonical_json({"\ufb33": 1, "\U0001f602": 2})
    assert got == '{"\U0001f602":2,"\ufb33":1}'
    assert receipt_integrity.canonical_json({"x": 1e30}) == '{"x":1e+30}'


def test_tampering_with_a_receipt_is_detected_by_the_digest():
    rs = _rs()
    rs[0]["claim"] += " [tampered after seal]"
    errs = lab_v0.check(rs)
    assert any("payload_sha256 mismatch" in e for e in errs)


def test_signature_tampering_unknown_key_and_self_asserted_verified_are_rejected():
    rs = _rs()
    rs[0]["integrity"]["signature"]["signature"] = "AA=="
    errs = lab_v0.check(rs)
    assert any("Ed25519 signature verification failed" in e for e in errs)

    rs = _rs()
    rs[0]["integrity"]["signature"]["key_id"] = "unknown-key"
    errs = lab_v0.check(rs)
    assert any("not in the signer registry" in e for e in errs)

    rs = _rs()
    rs[0]["integrity"]["signature"]["verified"] = True
    errs = lab_v0.check(rs)
    assert any("must not self-assert verified" in e for e in errs)

    rs = _rs()
    rs[0]["integrity"]["signature"]["state"] = "verified"
    errs = lab_v0.check(rs)
    assert any("signature state" in e for e in errs)


def test_a_valid_signature_does_not_upgrade_evidence_level_or_independence():
    r = lab_v0.load()[0]
    assert receipt_integrity.check_integrity(r) == []
    assert r["evidence_level"] == "E2" and r["independence"]["independent"] is False
    out = claim_outcome.evaluate_claim(r, _claim_req(required_evidence_level="E3"))
    assert out["outcome"] == "NOT EVALUABLE"
    assert out["first_blocking_gate"] == "evidence_level"


def test_a_receipt_without_an_integrity_block_is_rejected():
    rs = _rs()
    del rs[0]["integrity"]
    errs = lab_v0.check(rs)
    assert any("integrity" in e for e in errs)
    schema = json.loads((HERE / "lab-receipt.schema.json").read_text(encoding="utf-8"))
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(rs[0], schema)


def test_public_snapshot_contains_no_local_absolute_paths_or_personal_hostname():
    drive_path = re.compile(r'(?m)(?:^|[="\'( ])[A-Za-z]:[\\/]')
    hits = []
    for path in HERE.rglob("*"):
        if not path.is_file() or any(p.startswith(".") for p in path.relative_to(HERE).parts):
            continue
        if path.suffix not in {".json", ".md", ".html", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if drive_path.search(text) or "赵兴华的台式机" in text or "deepseek-harness" in text:
            hits.append(str(path.relative_to(HERE)))
    assert hits == []


def test_wall_shows_signature_state_for_every_sample():
    wall = (HERE / "wall.html").read_text(encoding="utf-8")
    assert "<th>signature</th>" in wall
    assert wall.count("<td>signed</td>") == 3


def _claim_req(**kw):
    req = {"required_evidence_level": "E2", "require_independent": False,
           "as_of": "2026-12-20", "valid_until": "2026-12-31",
           "claim_id": "CLAIM-TEST", "claim": "a test claim"}
    req.update(kw)
    return req


def test_claim_outcome_allow_when_every_declared_gate_passes():
    r = lab_v0.load()[0]
    out = claim_outcome.evaluate_claim(r, _claim_req())
    assert out["outcome"] == "ALLOW"
    assert out["first_blocking_gate"] is None
    assert [g["name"] for g in out["gates"]] == list(claim_outcome.GATE_ORDER)
    assert all(g["status"] == "PASS" for g in out["gates"])


def test_claim_outcome_not_evaluable_when_evidence_level_is_too_low():
    r = lab_v0.load()[0]
    out = claim_outcome.evaluate_claim(r, _claim_req(required_evidence_level="E3"))
    assert out["outcome"] == "NOT EVALUABLE"
    assert out["first_blocking_gate"] == "evidence_level"
    assert out["gates"][2]["status"] == "NOT_EVALUATED"
    assert all(g["status"] == "NOT_EVALUATED" for g in out["gates"][3:])


def test_scope_match_gate_allows_matching_subject_and_blocks_a_different_commit():
    r = lab_v0.load()[0]
    scope = {"subject": {"project_id": "SynomosAI/open-review-bench"}}
    matched = claim_outcome.evaluate_claim(r, _claim_req(scope=scope))
    assert matched["outcome"] == "ALLOW"
    assert [g["name"] for g in matched["gates"]] == list(claim_outcome.GATE_ORDER)
    assert [g["status"] for g in matched["gates"]][1] == "PASS"

    wrong_scope = {"subject": {"project_id": "SynomosAI/open-review-bench",
                              "commit_sha": "0" * 40}}
    blocked = claim_outcome.evaluate_claim(r, _claim_req(scope=wrong_scope))
    assert blocked["outcome"] == "NOT EVALUABLE"
    assert blocked["first_blocking_gate"] == "scope_match"
    assert "does not match" in blocked["gates"][1]["detail"]
    assert "subject/version/scope" in blocked["next_action"]


def test_claim_outcome_not_evaluable_when_independence_is_required_but_absent():
    r = lab_v0.load()[0]
    out = claim_outcome.evaluate_claim(r, _claim_req(require_independent=True))
    assert out["outcome"] == "NOT EVALUABLE"
    assert out["first_blocking_gate"] == "independence"


def test_claim_outcome_stale_after_the_validity_window():
    r = lab_v0.load()[0]
    out = claim_outcome.evaluate_claim(r, _claim_req(as_of="2027-01-02"))
    assert out["outcome"] == "STALE"
    assert out["first_blocking_gate"] == "freshness"


def test_missing_ed25519_backend_is_not_evaluable_not_pass_not_refuse(monkeypatch):
    """Without cryptography nothing was verified: the verdict must say so.

    A missing backend is the silent-failure case this lab exists to name. It is
    not a pass (no signature was checked) and not a refusal (no author was
    contradicted), so it must land on NOT EVALUABLE with receipt_integrity named
    as the blocking gate.
    """
    import receipt_signing

    monkeypatch.setattr(receipt_signing, "CRYPTO_AVAILABLE", False)
    monkeypatch.setattr(receipt_signing, "BACKEND_MISSING", "signature check NOT EVALUABLE: backend absent (test)")

    out = claim_outcome.evaluate_claim(lab_v0.load()[0], _claim_req())
    assert out["outcome"] == "NOT EVALUABLE"
    assert out["first_blocking_gate"] == "receipt_integrity"
    gate = out["gates"][0]
    assert gate["status"] == "NOT_EVALUATED"
    assert "NOT EVALUABLE" in gate["detail"]

    # the same absence must not be reported as a finding by the sample checker
    errs = lab_v0.check(lab_v0.load())
    assert any("NOT_EVALUABLE" in e for e in errs)
    assert not any("signature verification failed" in e for e in errs)


def test_claim_outcome_refuse_on_a_tampered_receipt():
    r = _rs()[0]
    r["claim"] += " [tampered]"
    out = claim_outcome.evaluate_claim(r, _claim_req())
    assert out["outcome"] == "REFUSE"
    assert out["first_blocking_gate"] == "receipt_integrity"
    assert all(g["status"] == "NOT_EVALUATED" for g in out["gates"][1:])


def test_claim_outcome_priority_refuse_beats_stale_and_not_evaluable():
    r = _rs()[0]
    r["claim"] += " [tampered]"
    out = claim_outcome.evaluate_claim(r, _claim_req(required_evidence_level="E4", as_of="2027-01-02"))
    assert out["outcome"] == "REFUSE"
    assert out["first_blocking_gate"] == "receipt_integrity"

    r = lab_v0.load()[0]
    out = claim_outcome.evaluate_claim(r, _claim_req(required_evidence_level="E4", as_of="2027-01-02"))
    assert out["outcome"] == "NOT EVALUABLE"
    assert out["first_blocking_gate"] == "evidence_level"


def test_claim_outcome_without_a_declared_validity_window_is_not_evaluable():
    r = lab_v0.load()[0]
    req = _claim_req()
    del req["valid_until"]
    out = claim_outcome.evaluate_claim(r, req)
    assert out["outcome"] == "NOT EVALUABLE"
    assert out["first_blocking_gate"] == "freshness"


def test_claim_outcome_says_what_would_change_a_blocked_result():
    r = lab_v0.load()[0]
    blocked = claim_outcome.evaluate_claim(r, _claim_req(required_evidence_level="E3"))
    assert "submit evidence at the required level" in blocked["next_action"]
    allowed = claim_outcome.evaluate_claim(r, _claim_req())
    assert "not an entitlement" in allowed["next_action"]


_ISSUE_BODY = """### claim

The AITB demo preset at the recorded commit has three checks that pass.

### evidence

https://github.com/AITB-Bench/aitb-bench

### requested_instrument

AITB

### AITB preset (optional)

demo

### test_design (optional)

_No response_

### domain_hints (optional)

medical, itu
"""


def test_issue_form_parser_builds_a_valid_request_and_request_id():
    req = lab_auto.build_request(_ISSUE_BODY, 42, today=date(2026, 12, 20))
    assert req["request_id"] == "REQ-20261220-0042"
    assert req["requested_instrument"] == "AITB"
    assert req["preset"] == "demo"
    assert req["evidence"] == ["https://github.com/AITB-Bench/aitb-bench"]
    assert req["domain_hints"] == ["medical", "itu"]
    assert "test_design" not in req
    assert lab_auto.lab_submit.validate(req) == []


def test_issue_form_parser_crlf_and_bad_request():
    req = lab_auto.parse_issue_body(_ISSUE_BODY.replace("\n", "\r\n"))
    assert req["claim"].startswith("The AITB demo preset")
    with pytest.raises(ValueError):
        lab_auto.build_request("### claim\n\nshort\n", 42, today=date(2026, 12, 20))


def test_auto_process_writes_a_response_comment_without_claiming_a_verdict(monkeypatch, tmp_path):
    def fake_run(req, responses=None, orb_out=None, sandbox=False):
        assert sandbox is True
        assert Path(responses).is_absolute() and Path(orb_out).is_absolute()
        p = Path(responses) / (req["request_id"] + ".json")
        p.write_text(json.dumps({"instrument": "AITB", "preset": "demo", "exit_code": 0,
                                 "counts": {"PASS": 3}, "negative_control_items": 0}), encoding="utf-8")
        return p

    monkeypatch.setattr(lab_auto.lab_runner, "run_request", fake_run)
    code, doc = lab_auto.process_issue(_ISSUE_BODY, 42, tmp_path, today=date(2026, 12, 20))
    assert code == 0
    assert doc["status"] == "answered" and doc["instrument"] == "AITB"
    comment = (tmp_path / "comment.md").read_text(encoding="utf-8")
    assert "LGD Lab auto response" in comment
    assert "not a verdict" in comment.lower()
    assert "PASS" in comment
    route = json.loads((tmp_path / "route.json").read_text(encoding="utf-8"))
    assert route["schema"] == "lgd-lab-routing/0.1"
    assert [s["id"] for s in route["seats"]][:3] == ["didaskalos", "ops", "lex"]
    assert "medical" in [s["id"] for s in route["seats"]]
    assert doc["routed_seats"] == [s["id"] for s in route["seats"]]
    assert "routed seats" in comment.lower()


def test_auto_lex_gate_blocks_execution_but_keeps_the_route(tmp_path, monkeypatch):
    banned = nine_voice_lab.roster()["voice_rules"]["banned_phrases"][0]
    body = _ISSUE_BODY.replace(
        "The AITB demo preset at the recorded commit has three checks that pass.",
        "The AITB demo preset at the recorded commit has three checks that pass; " + banned + ".")
    called = []
    monkeypatch.setattr(lab_auto.lab_runner, "run_request", lambda *a, **k: called.append(1))
    code, doc = lab_auto.process_issue(body, 42, tmp_path, today=date(2026, 12, 20))
    assert code == 1 and doc["status"] == "error"
    assert called == []
    route = json.loads((tmp_path / "route.json").read_text(encoding="utf-8"))
    assert route["lex_gate"]["blocked"] is True
    assert "lex gate blocked" in (tmp_path / "comment.md").read_text(encoding="utf-8")


def test_auto_process_writes_an_error_comment_for_a_bad_request(tmp_path):
    code, doc = lab_auto.process_issue("### claim\n\nshort\n", 42, tmp_path, today=date(2026, 12, 20))
    assert code == 1 and doc["status"] == "error"
    comment = (tmp_path / "comment.md").read_text(encoding="utf-8")
    assert "did not produce a result" in comment
    assert "not an ALLOW" in comment


def test_merkle_receipt_log_inclusion_proofs_and_signed_checkpoint_verify():
    log = json.loads((HERE / "receipt-log.json").read_text(encoding="utf-8"))
    receipts = lab_v0.load()
    assert receipt_log.verify_log(log, receipts) == []
    assert log["tree_size"] == len(log["entries"]) == 3
    for i, e in enumerate(log["entries"]):
        proof = log["inclusion_proofs"][e["report_id"]]["audit_path"]
        assert receipt_log.verify_inclusion(e["leaf_hash"], i, log["tree_size"], proof, log["root_sha256"])
        assert not receipt_log.verify_inclusion("00" * 32, i, log["tree_size"], proof, log["root_sha256"])


def test_merkle_receipt_log_detects_a_changed_proof_or_root():
    log = json.loads((HERE / "receipt-log.json").read_text(encoding="utf-8"))
    receipts = lab_v0.load()

    log["inclusion_proofs"]["LAB-20261219-0001"]["audit_path"][0] = "00" * 32
    assert any("inclusion proof failed" in e for e in receipt_log.verify_log(log, receipts))

    log = json.loads((HERE / "receipt-log.json").read_text(encoding="utf-8"))
    log["root_sha256"] = "00" * 32
    errs = receipt_log.verify_log(log, receipts)
    assert any("root_sha256 does not match" in e for e in errs)
    assert any("checkpoint signature failed" in e for e in errs)


def test_sdjwt_example_discloses_only_selected_fields_and_anchors_to_the_signed_receipt():
    example = json.loads((HERE / "sdjwt-example.json").read_text(encoding="utf-8"))
    verified = sdjwt_receipt.verify_presentation(example["presentation"])
    receipt = lab_v0.load()[0]
    assert sdjwt_receipt.check_verified_against_receipt(verified, receipt) == []
    assert {"claim", "verdict", "evidence_level"} <= set(verified)
    assert "limitations" not in verified and "evidence_refs" not in verified
    assert verified["receipt_payload_sha256"] == receipt["integrity"]["payload_sha256"]
    assert verified["receipt_id"] == receipt["report_id"]


def test_sdjwt_tamper_and_receipt_mismatch_are_detected():
    example = json.loads((HERE / "sdjwt-example.json").read_text(encoding="utf-8"))
    receipt = lab_v0.load()[0]
    verified = sdjwt_receipt.verify_presentation(example["presentation"])

    bad = copy.deepcopy(receipt)
    bad["claim"] += " [changed after signature]"
    assert any("differs from the signed receipt" in e
               for e in sdjwt_receipt.check_verified_against_receipt(verified, bad))

    presentation = example["presentation"]
    first = presentation.split("~")[0]  # JWS segment, not the trailing holder-binding separator
    mid = len(first) // 2
    changed = first[:mid] + ("A" if first[mid] != "A" else "B") + first[mid + 1:] + presentation[len(first):]
    with pytest.raises(Exception):
        sdjwt_receipt.verify_presentation(changed)


def test_signed_reliance_records_verify_with_the_signed_receipt():
    receipt = lab_v0.load()[0]
    allow = json.loads((HERE / "reliance-example-allow.json").read_text(encoding="utf-8"))
    blocked = json.loads((HERE / "reliance-example-blocked.json").read_text(encoding="utf-8"))
    assert reliance_record.verify(allow, receipt) == []
    assert reliance_record.verify(blocked, receipt) == []
    assert allow["outcome"] == "ALLOW"
    assert blocked["outcome"] == "NOT EVALUABLE"
    assert blocked["first_blocking_gate"] == "evidence_level"
    assert "submit evidence at the required level" in blocked["next_action"]

    selftest = lab_v0.load()[2]
    selfuse = json.loads((HERE / "reliance-self-use.json").read_text(encoding="utf-8"))
    assert reliance_record.verify(selfuse, selftest) == []
    assert selfuse["outcome"] == "ALLOW"
    assert selfuse["first_blocking_gate"] is None


def test_reliance_record_rejects_changed_outcome_or_changed_receipt():
    receipt = lab_v0.load()[0]
    allow = json.loads((HERE / "reliance-example-allow.json").read_text(encoding="utf-8"))
    bad = copy.deepcopy(allow)
    bad["outcome"] = "REFUSE"
    assert any("payload_sha256 mismatch" in e for e in reliance_record.verify(bad, receipt))

    changed_receipt = copy.deepcopy(receipt)
    changed_receipt["claim"] += " [changed after signing]"
    errs = reliance_record.verify(allow, changed_receipt)
    assert any("recomputed outcome" in e for e in errs)


def test_precommit_binds_the_defining_request_fields():
    req = json.loads((HERE / "requests/REQ-20261219-0002.json").read_text(encoding="utf-8"))
    pre = precommitment.build(req, "PRE-TEST-0001", "2026-12-20")
    assert precommitment.verify(pre, req) == []
    changed = copy.deepcopy(req)
    changed["claim"] += " [changed after precommit]"
    errs = precommitment.verify(pre, changed)
    assert any("request fingerprint differs" in e for e in errs)


def test_sample_audit_plan_is_reproducible_and_tamper_evident():
    log = json.loads((HERE / "receipt-log.json").read_text(encoding="utf-8"))
    audit = json.loads((HERE / "sample-audit-example.json").read_text(encoding="utf-8"))
    assert sample_audit.verify(audit, log) == []
    assert audit == sample_audit.build(log, audit["sample_size"])
    assert audit["status"] == "selected_not_reviewed"
    bad = copy.deepcopy(audit)
    bad["selected_indices"] = [(audit["selected_indices"][0] + 1) % log["tree_size"]]
    assert any("declared rule" in e for e in sample_audit.verify(bad, log))


def test_witness_statement_verifies_against_checkpoint_and_demo_registry():
    log = json.loads((HERE / "receipt-log.json").read_text(encoding="utf-8"))
    statement = json.loads((HERE / "witness-example-demo.json").read_text(encoding="utf-8"))
    registry = witness.load_witness_registry()
    assert witness.verify_statement(statement, log, registry) == []
    assert statement["key_id"] == "witness-demo-20261220"
    assert "not external" in statement["witness"].lower()
    bad = copy.deepcopy(statement)
    bad["witness"] = "a changed claim"
    assert any("signature failed" in e for e in witness.verify_statement(bad, log, registry))


def test_witness_statement_rejects_another_root_or_unknown_key():
    log = json.loads((HERE / "receipt-log.json").read_text(encoding="utf-8"))
    statement = json.loads((HERE / "witness-example-demo.json").read_text(encoding="utf-8"))
    registry = witness.load_witness_registry()
    other = copy.deepcopy(log)
    other["root_sha256"] = "00" * 32
    assert any("does not match" in e for e in witness.verify_statement(statement, other, registry))
    bad = copy.deepcopy(statement)
    bad["key_id"] = "not-registered"
    assert any("not in the witness registry" in e for e in witness.verify_statement(bad, log, registry))


def test_lifecycle_withdraw_and_supersede_downgrade_allow_to_stale():
    receipt = lab_v0.load()[0]
    out = claim_outcome.evaluate_claim(receipt, _claim_req())
    assert out["outcome"] == "ALLOW"
    withdraw = lifecycle.build("LIF-TEST-0001", "withdraw", receipt["report_id"], "2026-12-20",
                               "test withdrawal of the sample")
    assert lifecycle.verify_event(withdraw) == []
    assert lifecycle.state_of(receipt["report_id"], [withdraw], "2026-12-19")["status"] == "active"
    assert lifecycle.state_of(receipt["report_id"], [withdraw], "2026-12-20")["status"] == "withdrawn"
    stale = lifecycle.apply(out, receipt["report_id"], [withdraw], "2026-12-20")
    assert stale["outcome"] == "STALE" and stale["first_blocking_gate"] == "lifecycle"
    assert "withdrawn/superseded receipt" in stale["next_action"]

    supersede = lifecycle.build("LIF-TEST-0002", "supersede", receipt["report_id"], "2026-12-20",
                                "test supersession", "LAB-20261219-0002")
    after = lifecycle.apply(out, receipt["report_id"], [supersede], "2026-12-20")
    assert after["outcome"] == "STALE"
    assert "LAB-20261219-0002" in after["next_action"]


def test_lifecycle_does_not_override_higher_priority_and_rejects_tamper():
    receipt = lab_v0.load()[0]
    blocked = claim_outcome.evaluate_claim(receipt, _claim_req(required_evidence_level="E3"))
    withdraw = lifecycle.build("LIF-TEST-0003", "withdraw", receipt["report_id"], "2026-12-20",
                               "test priority")
    after = lifecycle.apply(blocked, receipt["report_id"], [withdraw], "2026-12-20")
    assert after["outcome"] == "NOT EVALUABLE"

    bad = copy.deepcopy(withdraw)
    bad["reason"] = "changed after signature"
    assert any("payload_sha256 mismatch" in e for e in lifecycle.verify_event(bad))


def test_dispute_example_is_a_signed_open_challenge_not_a_finding():
    dispute_record = json.loads((HERE / "dispute-example.json").read_text(encoding="utf-8"))
    assert dispute.verify(dispute_record) == []
    assert dispute_record["status"] == "open"
    assert len(dispute.open_disputes(dispute_record["target_reliance_id"], [dispute_record])) == 1
    assert dispute.open_disputes("REL-some-other-record", [dispute_record]) == []


def test_dispute_tamper_and_invalid_counterexample_digest_are_rejected():
    dispute_record = json.loads((HERE / "dispute-example.json").read_text(encoding="utf-8"))
    bad = copy.deepcopy(dispute_record)
    bad["reason"] = "changed after signing"
    assert any("payload_sha256 mismatch" in e for e in dispute.verify(bad))
    with pytest.raises(ValueError):
        dispute.build("DISP-TEST", "REL-TEST", "evidence_level", "not-a-hash", "bad hash", "2026-12-20")


def test_instrument_qualification_is_narrow_negative_control_evidence_not_a_certification():
    receipts = lab_v0.load()
    selftest = [r for r in receipts if r["report_id"] == "LAB-20261219-0003"][0]
    demo = [r for r in receipts if r["report_id"] == "LAB-20261219-0002"][0]
    record = json.loads((HERE / "instrument-qualification-example.json").read_text(encoding="utf-8"))
    assert instrument_qualification.verify(record, selftest) == []
    assert record["qualified_scope"] == "negative_control_sensitivity"
    assert record["observed_negative_controls"] == 3
    assert record["evidence_level"] == "E1"
    assert instrument_qualification.assess(selftest)["qualified_scope"] == "negative_control_sensitivity"
    assert instrument_qualification.assess(demo)["qualified_scope"] is None
    with pytest.raises(ValueError):
        instrument_qualification.build(demo, "QUAL-TEST", "2026-12-20")


def test_instrument_qualification_rejects_tamper_and_wrong_receipt():
    receipts = lab_v0.load()
    selftest = receipts[2]
    demo = receipts[1]
    record = json.loads((HERE / "instrument-qualification-example.json").read_text(encoding="utf-8"))
    bad = copy.deepcopy(record)
    bad["observed_negative_controls"] = 99
    assert any("payload_sha256 mismatch" in e for e in instrument_qualification.verify(bad, selftest))
    errs = instrument_qualification.verify(record, demo)
    assert any("evidence payload_sha256 mismatch" in e for e in errs)


def test_adjudication_example_rejects_dispute_and_keeps_allow():
    dispute_record = json.loads((HERE / "dispute-example.json").read_text(encoding="utf-8"))
    adjudication_record = json.loads((HERE / "adjudication-example.json").read_text(encoding="utf-8"))
    reliance = json.loads((HERE / "reliance-example-allow.json").read_text(encoding="utf-8"))
    assert adjudication.verify(adjudication_record) == []
    assert adjudication.dispute_status(dispute_record, [adjudication_record]) == "rejected"
    result = adjudication.apply(reliance, reliance["reliance_id"], [dispute_record], [adjudication_record])
    assert result["outcome"] == "ALLOW"


def test_upheld_adjudication_downgrades_allow_to_stale():
    dispute_record = json.loads((HERE / "dispute-example.json").read_text(encoding="utf-8"))
    reliance = json.loads((HERE / "reliance-example-allow.json").read_text(encoding="utf-8"))
    upheld = adjudication.build("ADJ-TEST-UPHELD", dispute_record["dispute_id"], "upheld",
                                "test: the counterexample was accepted", "2026-12-20")
    assert adjudication.verify(upheld) == []
    assert adjudication.dispute_status(dispute_record, [upheld]) == "upheld"
    result = adjudication.apply(reliance, reliance["reliance_id"], [dispute_record], [upheld])
    assert result["outcome"] == "STALE"
    assert result["first_blocking_gate"] == "dispute"
    assert "re-evaluate" in result["next_action"]
    bad = copy.deepcopy(upheld)
    bad["rationale"] = "changed after signature"
    assert any("payload_sha256 mismatch" in e for e in adjudication.verify(bad))


def test_evaluation_catalogue_is_a_coverage_map_not_a_capacity_claim():
    cat = catalogue.load()
    assert catalogue.verify(cat) == []
    assert cat["counts"] == {"executable": 4, "orb_acceptance_stations": 73,
                             "orb_gap_cards": 23, "total": 100}
    assert {e["id"] for e in cat["executable"]} == {"orb.probe", "aitb.demo", "aitb.selftest", "rfc9162.inclusion"}
    statuses = {}
    for g in cat["orb_gap_cards"]:
        statuses[g["status"]] = statuses.get(g["status"], 0) + 1
    assert statuses == {"covered": 3, "analogous": 11, "out_of_scope": 9}
    assert "not a claim that the Lab can run all entries" in cat["note"]


def test_catalogue_verify_detects_a_wrong_count_or_duplicate_id():
    cat = catalogue.load()
    bad = copy.deepcopy(cat)
    bad["counts"]["total"] += 1
    assert any("total does not equal" in e for e in catalogue.verify(bad))
    bad = copy.deepcopy(cat)
    bad["orb_acceptance_stations"][1]["id"] = bad["orb_acceptance_stations"][0]["id"]
    assert any("duplicate ids" in e for e in catalogue.verify(bad))


def test_test_inventory_covers_every_test_lab_file_exactly_once():
    inv = json.loads((HERE / "test-inventory.json").read_text(encoding="utf-8"))
    listed = []
    for name, profile in inv["profiles"].items():
        assert profile.get("scope") and profile.get("requires") is not None, name
        listed.extend(profile["files"])
    on_disk = sorted("lab-v0/" + p.name for p in HERE.glob("test_lab_*.py"))
    assert sorted(listed) == on_disk
    assert len(listed) == len(set(listed)) == len(on_disk)
    assert set(record_test_run.PROFILES) == {"snapshot", "runner", "security", "docker"}


def test_signer_authority_requires_active_permitted_key_in_validity_window():
    receipt = lab_v0.load()[0]
    signers = receipt_signing.load_signers()
    # Per owner directive, the public demo key is the active prototype signing key.
    assert signer_authority.check_object_authority(receipt, "2026-12-20", signers) == []
    # The operator key is retired after the owner chose the demo key.
    assert any("status is 'retired'" in e for e in signer_authority.check_authority(
        "lgd-lab-operator-20261220", "sign_receipt", "2026-12-20", signers))

    expired = copy.deepcopy(signers)
    expired["lab-demo-20261220"]["valid_until"] = "2026-12-19"
    assert any("expired" in e for e in
               signer_authority.check_authority(
                   "lab-demo-20261220", "sign_receipt", "2026-12-20", expired))

    revoked = copy.deepcopy(signers)
    revoked["lab-demo-20261220"]["status"] = "revoked"
    assert any("status is 'revoked'" in e for e in
               signer_authority.check_authority(
                   "lab-demo-20261220", "sign_receipt", "2026-12-20", revoked))

    narrow = copy.deepcopy(signers)
    narrow["lab-demo-20261220"]["permissions"] = ["sign_reliance"]
    assert any("not permitted to sign_receipt" in e for e in
               signer_authority.check_authority(
                   "lab-demo-20261220", "sign_receipt", "2026-12-20", narrow))


def test_signer_authority_blocks_the_sign_atom_not_only_the_checker():
    signers = receipt_signing.load_signers()
    private_key = receipt_signing.load_private_key(HERE / "keys" / "lab-demo-20261220.seed")
    doc = {"schema": "lgd-lab-lifecycle-event/0.1", "event_id": "LIF-AUTH-TEST"}

    # Public demo key is active and permitted on 2026-12-20 -> signs.
    good = signer_authority.sign_object(doc, "lab-demo-20261220", private_key,
                                        "2026-12-20", signers)
    assert good["integrity"]["signature"]["state"] == "signed"

    # The same private key cannot sign before its valid_from date.
    with pytest.raises(signer_authority.SignerAuthorityError, match="not valid until"):
        signer_authority.sign_object(doc, "lab-demo-20261220", private_key,
                                     "2026-12-19", signers)

    # Nor after retirement/revocation or when the action is not in permissions.
    retired = copy.deepcopy(signers)
    retired["lab-demo-20261220"]["status"] = "retired"
    with pytest.raises(signer_authority.SignerAuthorityError, match="not active"):
        signer_authority.sign_object(doc, "lab-demo-20261220", private_key,
                                     "2026-12-20", retired)

    narrow = copy.deepcopy(signers)
    narrow["lab-demo-20261220"]["permissions"] = ["sign_receipt"]
    with pytest.raises(signer_authority.SignerAuthorityError, match="not permitted"):
        signer_authority.sign_object(doc, "lab-demo-20261220", private_key,
                                     "2026-12-20", narrow)


def test_every_object_builder_uses_the_sign_gate_not_the_raw_primitive():
    import inspect
    builders = (lifecycle, reliance_record, precommitment, dispute,
                adjudication, instrument_qualification)
    for mod in builders:
        source = inspect.getsource(mod)
        assert "signer_authority.sign_object(" in source, mod.__name__
        assert "receipt_integrity.sign_receipt(" not in source, mod.__name__


def test_receipt_cli_and_checkpoint_log_also_use_the_authority_gate():
    import inspect
    import sign_receipt as sign_cli
    assert "signer_authority.sign_object(" in inspect.getsource(sign_cli.sign_file)
    assert "signer_authority.require_authority(" in inspect.getsource(receipt_log.build_log)


def test_docker_command_is_digest_pinned_and_has_hardening_limits():
    import lab_runner
    cmd = lab_runner.docker_command("demo")
    assert any(a.startswith("sha256:") and re.fullmatch(r"sha256:[0-9a-f]{64}", a) for a in cmd), "image must be content-addressed"
    assert lab_runner.image_is_pinned(lab_runner.SANDBOX_IMAGE_ID)
    assert lab_runner.image_is_pinned("python:3.13-alpine@" + lab_runner.SANDBOX_IMAGE_ID)
    assert not lab_runner.image_is_pinned("python:3.13-alpine")
    assert "--pull=never" in cmd and "--privileged" not in cmd
    assert "--network=none" in cmd and "--ipc=none" in cmd and "--read-only" in cmd
    assert "--cap-drop" in cmd and cmd[cmd.index("--cap-drop") + 1] == "ALL"
    assert "no-new-privileges:true" in cmd and "65534:65534" in cmd
    pairs = {cmd[i]: cmd[i + 1] for i, a in enumerate(cmd[:-1]) if a in
             ("--pids-limit", "--memory", "--cpus", "--ulimit", "-v")}
    assert "--pids-limit" in cmd and "--memory" in cmd and cmd[cmd.index("--memory") + 1] == "256m"
    assert "--memory-swap" in cmd and cmd[cmd.index("--memory-swap") + 1] == "256m"
    assert "--cpus" in cmd
    assert cmd.count("--ulimit") == 2
    mounts = [cmd[i + 1] for i, a in enumerate(cmd[:-1]) if a == "-v"]
    assert mounts and all(m.endswith(":ro") for m in mounts), "source mount must be read-only"
    assert any(x.startswith("/work:") for x in cmd) and any(x.startswith("/tmp:") for x in cmd)
    assert any("mode=1777" in x for x in cmd if x.startswith("/work:")), "workdir must be writable by uid 65534"


def test_unpinned_docker_image_is_refused_before_any_run(monkeypatch):
    import lab_runner
    monkeypatch.setattr(lab_runner, "AITB_SRC", HERE)
    monkeypatch.setattr(lab_runner, "DOCKER_IMAGE", "python:3.13-alpine")
    with pytest.raises(RuntimeError, match="content-addressed"):
        lab_runner.run_aitb_docker("demo", "REQ-UNPINNED")


def test_signer_rotation_and_revocation_append_history_and_retire_old_key():
    registry = json.loads((HERE / "signers.json").read_text(encoding="utf-8"))
    old_id = "lab-demo-20261220"
    new_signer = copy.deepcopy([s for s in registry["signers"] if s["key_id"] == old_id][0])
    new_signer["key_id"] = "lab-demo-rotated"
    rotated = signer_authority.rotate_signer(registry, old_id, new_signer,
                                             "2026-12-20", "test rotation")
    old = [s for s in rotated["signers"] if s["key_id"] == old_id][0]
    assert old["status"] == "retired" and old["successor"] == "lab-demo-rotated"
    assert rotated["history"][-1]["event"] == "rotate"
    assert rotated["revision"] == registry.get("revision", 1) + 1

    revoked = signer_authority.revoke_signer(registry, old_id, "2026-12-20", "test revoke")
    assert [s for s in revoked["signers"] if s["key_id"] == old_id][0]["status"] == "revoked"
    assert revoked["history"][-1]["event"] == "revoke"
    with pytest.raises(ValueError):
        signer_authority.revoke_signer(revoked, old_id, "2026-12-20", "twice")


def test_signer_ledger_is_signed_chained_append_only_and_rejects_tamper(tmp_path):
    import signer_ledger
    signers = receipt_signing.load_signers()
    private_key = receipt_signing.load_private_key(HERE / "keys" / "lab-demo-20261220.seed")
    e1 = {"event": "rotate", "from": "old", "to": "new", "at": "2026-12-20", "reason": "example"}
    ledger = signer_ledger.append_entry([], e1, "lab-demo-20261220", private_key, signers)
    assert signer_ledger.verify_ledger(ledger, signers) == []
    assert ledger[0]["integrity"]["signature"]["state"] == "signed"
    assert ledger[0]["prev_sha256"] == signer_ledger.GENESIS

    e2 = {"event": "revoke", "key_id": "new", "at": "2026-12-21", "reason": "example"}
    ledger2 = signer_ledger.append_entry(ledger, e2, "lab-demo-20261220", private_key, signers)
    assert len(ledger) == 1, "append_entry must not mutate its input"
    assert ledger2[1]["seq"] == 2
    assert ledger2[1]["prev_sha256"] == receipt_integrity.payload_sha256(ledger2[0])
    assert signer_ledger.verify_ledger(ledger2, signers) == []

    tampered = copy.deepcopy(ledger2)
    tampered[0]["event"]["reason"] = "changed"
    assert any("mismatch" in e for e in signer_ledger.verify_ledger(tampered, signers))
    assert any("prev_sha256" in e or "seq" in e
               for e in signer_ledger.verify_ledger(ledger2[1:], signers))

    with pytest.raises(signer_authority.SignerAuthorityError, match="not valid until"):
        signer_ledger.append_entry([], {"event": "x", "at": "2026-12-19"},
                                   "lab-demo-20261220", private_key, signers)

    path = tmp_path / "signer-ledger.jsonl"
    signer_ledger.append_file(path, e1, "lab-demo-20261220", private_key, signers)
    signer_ledger.append_file(path, e2, "lab-demo-20261220", private_key, signers)
    assert signer_ledger.verify_ledger(signer_ledger.read_ledger(path), signers) == []
    assert path.read_text(encoding="utf-8").count("\n") == 2
    entries = signer_ledger.read_ledger(path)
    anchor = signer_ledger.make_anchor(entries, "lab-demo-20261220", private_key,
                                       "2026-12-21", signers)
    assert signer_ledger.verify_anchor(anchor, entries, signers) == []
    assert any("tail_sha256" in e or "entries" in e
               for e in signer_ledger.verify_anchor(anchor, entries[:-1], signers))
    bad_anchor = copy.deepcopy(anchor)
    bad_anchor["tail_sha256"] = "0" * 64
    assert signer_ledger.verify_anchor(bad_anchor, entries, signers)


def test_shipped_signer_ledger_and_signed_anchor_verify():
    import signer_ledger
    entries = signer_ledger.read_ledger(HERE / "signer-ledger.jsonl")
    anchor = json.loads((HERE / "signer-ledger-anchor.json").read_text(encoding="utf-8"))
    assert len(entries) == 2
    assert signer_ledger.verify_ledger(entries) == []
    assert signer_ledger.verify_anchor(anchor, entries) == []
    assert anchor["entries"] == len(entries)
    assert anchor["tail_sha256"] == signer_ledger.tail_sha256(entries)


def test_public_site_uses_local_safe_assets_and_keeps_boundaries_visible():
    site = HERE.parent / "site"
    html = (site / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in html
    assert 'class="skip-link"' in html
    assert 'id="main-content"' in html
    assert "not a certification" in html.lower()
    assert '<span class="stat-label">external independent validation / adoption</span>' in html
    assert 'lang="zh-CN"' in html and ">中文</a>" in html
    assert "Human &amp; AI" in html and "Living and Evolving Together." in html
    assert "共生 · 共治 · 共进化" in html
    for ref in re.findall(r'(?:src|href)="([^"#:?]+\.(?:css|js|svg|png))"', html):
        assert (site / ref).is_file(), ref
    assert (site / ".nojekyll").is_file()
    js = (site / "app.js").read_text(encoding="utf-8")
    for element_id in re.findall(r'el\("([^"]+)"\)', js):
        assert 'id="%s"' % element_id in html, element_id


def test_site_explorer_scenarios_are_the_real_claim_outcome_results():
    raw = (HERE.parent / "site" / "data.js").read_text(encoding="utf-8")
    prefix = "window.LGD_DATA = "
    assert prefix in raw
    data = json.loads(raw.split(prefix, 1)[1].strip().rstrip(";"))
    assert data["labMain"] == "40242ac"
    assert [s["outcome"] for s in data["scenarios"]] == [
        "ALLOW", "NOT EVALUABLE", "STALE", "REFUSE"]
    receipt = lab_v0.load()[0]
    for scenario in data["scenarios"]:
        tested = copy.deepcopy(receipt)
        if scenario["outcome"] == "REFUSE":
            tested["claim"] += " (tampered demo)"
        got = claim_outcome.evaluate_claim(tested, scenario["requirement"])
        assert got["outcome"] == scenario["outcome"]
        assert got["first_blocking_gate"] == scenario["result"]["first_blocking_gate"]
        assert [(g["name"], g["status"]) for g in got["gates"]] == [
            (g["name"], g["status"]) for g in scenario["result"]["gates"]]


def test_remediation_registry_audit_finds_37_codes_and_5_actionable():
    import remediation_check
    reg = remediation_check.load_registry()
    r = remediation_check.audit_registry(reg)
    assert r["ok"] and r["errors"] == []
    assert r["counts"]["codes"] == 37
    assert r["counts"]["actionable_v1"] == 5
    assert r["counts"]["text_only_v0"] == 32


def test_remediation_check_classifies_ready_manual_and_not_evaluable():
    import remediation_check
    reg = remediation_check.load_registry()
    ready = remediation_check.classify_finding("BATCH_ROOT_ABSENT", reg)
    assert ready["state"] == "ready"
    assert ready["next_command"] and ready["where_to_fix"] and ready["expected_when_fixed"]
    manual = remediation_check.classify_finding("CLAIM_UNMAPPED", reg)
    assert manual["state"] == "manual"
    unknown = remediation_check.classify_finding("NOT_A_REASON_CODE", reg)
    assert unknown["state"] == "not_evaluable"


def test_remediation_after_state_never_turns_one_cleared_code_into_pass():
    import remediation_check
    reg = remediation_check.load_registry()
    cleared = remediation_check.check("BATCH_ROOT_ABSENT", reg, after=[])
    assert cleared["findings"][0]["state"] == "cleared_on_recheck"
    assert "not a PASS" in cleared["findings"][0]["why"]
    assert cleared["scope"].endswith("not a safety claim")
    still = remediation_check.check("BATCH_ROOT_ABSENT", reg, after=["BATCH_ROOT_ABSENT"])
    assert still["findings"][0]["state"] == "still_present"


def test_malformed_actionable_entry_is_not_evaluable_not_ready():
    import remediation_check
    reg = {"codes": {"X": {"kind": "actionable_v1", "what_to_change": {"en": "do X"},
                            "next_command": "run x", "where_to_fix": "x"}}}
    r = remediation_check.classify_finding("X", reg)
    assert r["state"] == "not_evaluable"
    assert "expected_when_fixed" in r["why"]
