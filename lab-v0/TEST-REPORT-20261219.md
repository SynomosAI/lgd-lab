# Lab Receipt v0 test report (2026-12-19)

> **Historical scope note (Gate 0):** this is the dated local-workspace record (50/52 passed needs ORB/AITB checkouts and Docker artifacts). It is not a result of the public snapshot at commit `2b1edaf`; that baseline is 38 passed on the self-contained 9-file subset, recorded in the CI test-run manifest.

Command: `python -m pytest test_lab_v0.py -q` (from `work/lab-v0-20261219`)
Result: **7 passed, 1 warning in 0.15s**.

Tests:

1. All 3 sample receipts validate against `lab-receipt.schema.json`; required fields and unique IDs pass (`lab_v0.check`).
2. The wall keeps ORB's external ledger separate from our 3 sample receipts: bench 6 / sister 16 / pending 1 appear as separate counts; sample stats stay total 3, independent 0, same_operator 3.
3. `remedies-v0.json` has 37 reason codes; `STAGE_EVIDENCE_MISSING` and `INCLUSION_MISMATCH` each have en/zh remedy text; the fields we have not derived remain `null`, `kind: text_only_v0`.
4. Negative control: flipping a maintainer run to `independent: true` makes `lab_v0.check` fail — the field is guarded, not decorative.
5. Negative control: a PASS receipt with `not_passed: 1` is rejected by `lab_v0.check`.
6. AITB selftest stays `EXPECTED_RED` (3 FAIL, 1 PASS), not folded into PASS.

The first run of test 1 failed: `evidence_refs` from ORB are objects (`{"id","sha256","state"}`), not strings. The test caught a real schema mistake; the schema now allows string or object refs.

Requires: pytest 9.2.0, jsonschema 4.26.0 (test-only; `lab_v0.py` itself is stdlib).

7. Every one of the 37 remedy codes has `has_fixture_reach: true` from ORB's reason-coverage snapshot; the two that require an STH key are exactly `STH_INVALID` and `STH_KEY_ID_MISMATCH`.


## Runner addendum (2026-12-19)

`python -m pytest test_lab_v0.py test_lab_submit.py test_lab_runner.py -q` → **17 passed in 0.52s** (one warning).

New runner tests:
- AITB demo request (REQ-20261219-0002) → response state answered; exit 0; counts PASS 3; negative_control_items 0.
- ORB probe request with the example claim → heading HUMAN, probe_kind unknown, matched_cards []; note says not a review.
- Unknown requested_instrument is rejected.
- Saved response REQ-20261219-0002 still says "Not a certification…".

First runner test run: 1 failed only because the test's string compare was case-sensitive against "Not a certification"; test fixed to .lower(). No product logic changed.
The ORB branch really ran probe.py and returned HUMAN for an unknown claim; it is not a pass.

Runner guard: an AITB preset outside {demo, selftest} is refused by default; only --allow-any allows it. This is an allowlist, not a sandbox. Added test → total **18 passed**.

Bench-health section: both ORB 73/73 report facts and the unmerged 66/74 branch appear on the wall; test added → total 19 passed.

Dossier v0: ORB sample 1 + external ledger 4 + health 3 states in separate sections; unknown subject empty. 3 tests added → total 22 passed.

Light execution guard: AITB runs in fresh `artifacts/<request_id>-aitb` with `timeout_s` default 30 (1–60), offline default true; response records these. Not a sandbox. Test checks workdir exists/timeout_s=30 → still 22 passed in 0.58s.

Red-team: fixed request_id path traversal (startswith REQ- was insufficient; now strict REQ-YYYYMMDD-NNNN and runner also validates), claim/evidence caps, preset traversal, timeout clamp, request cwd ignored. 5 tests → total 27 passed.

Nine-voice: 6 tests for roster (9 unique seats), base/domain routing, lex banned-phrase block, auto-routing on submit, test_design recorded but not executed. Six test files → 33 passed in 0.93s.

Docker path integrated: `lab_runner --sandbox` → run_aitb_docker; 4 docker tests (demo PASS3, selftest FAIL3/PASS1/negctl3, preset allowlist, run_request sandbox response). Full suite 37 passed in 86.20s (docker startup is the slow part).

Seat protocols: `seat-protocols.json` covers all 9 roster ids; 3 tests in `test_lab_seat_protocols.py`; full 8-file suite → 40 passed in 94.81s.

Lab Plan v0: lab-catalog.json closed executions (orb.probe / aitb.demo / aitb.selftest), plans/REQ-...json; free-text test_design stays recorded_not_executed; unknown preset -> executable false; lex block -> not available. 4 tests in test_lab_plan.py; final 9-file suite 44 passed in 74.17s.

Author Ticket v0: draft_needs_author ticket from test_design; 6 author questions; does not change lab-catalog. test_lab_author_ticket.py 2 tests → full 10-file suite 46 passed in 12.51s.

Lab Test Spec v0: lab-spec.schema.json + lab_spec_check.py; example SPEC-20261219-0001 is registered as proposed; does not touch lab-catalog; missing oracle and cmd rejected. 4 tests → full 11-file suite 50 passed in 12.09s.

Lab Digest v0: manual one-page digest from local ledgers; pending requests, latest ORB health, human gates; explicitly no scheduler. 2 tests → 12-file suite 52 passed in 12.77s.
