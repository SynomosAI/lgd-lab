# Lab Receipt v0 · prototype (2026-12-19)

This is a small prototype of the first missing piece in the ORB/AITB "lab": **one receipt shape and one report wall**.
It is not a service, not a certification, and not an independent review.

**Numbers (2026-12-22).** Current headline counts live in `numbers.json`: **13 test files, 125 items** (snapshot 109, all passing; runner 5, security 5, docker 6). `items` is a collection count and `passed` is what actually ran; the two are not the same measurement and are never to be quoted interchangeably. Figures in the Gate sections below (85/99, 9/12 files) are historical Gate-era numbers and not the current state.
<!-- numbers:snapshot_passed=109 items_total=125 generated_by=lab-v0/record_numbers.py -->

> **Historical scope note (Gate 0, 2026-12-19):** the 50/52 passed figures in the dated report below are original local-workspace observations (11/12 files, with ORB/AITB checkouts and Docker artifacts). The public snapshot baseline at commit `2b1edaf` is 38 passed on the self-contained 9-file subset; see root README and the CI test-run manifest.

What it does:

- Normalises two real local run artefacts into `lgd-lab-receipt/0.1`:
  - ORB report `reports/ORB-REPORT-0001.json` → `LAB-20261219-0001`
  - AITB `runs/20261218T221157_demo` → `LAB-20261219-0002`
  - AITB `runs/20261218T221200_selftest` → `LAB-20261219-0003`
- `lab_v0.py --check` checks required fields/duplicate IDs and one important rule: a maintainer run must not be marked independent.
- `lab_v0.py render` writes `wall.html` and `lab-index.json` with per-origin/per-verdict counts and independent vs same-operator counts.

Current sample stats (all are **same-operator sample** runs; independent = 0):

```
total 3 | ORB 1 | AITB 2 | PASS 2 | EXPECTED_RED 1 | independent 0 | same_operator 3
```

Run:

```
cd work/lab-v0-20261219
python lab_v0.py --check
python lab_v0.py render
```

Boundary:

- These are examples only. Origin ORB has evidence_level E2/maintainer, NOT_GRANTED; AITB samples are E1 maintainer local.
- The AITB selftest is `EXPECTED_RED` (3 negative controls expected to FAIL), not PASS.
- The wall does not yet include the external receipts already in ORB `REPORTS.md`; those must be read from that ledger and kept separate.
- A remediation registry checker exists (`remediation_check.py`, P2): 37 reason codes, 5 `actionable_v1`, 32 `text_only_v0`; it never auto-edits records or turns one cleared code into PASS.

Files: `lab-receipt.schema.json`, `lab_v0.py`, `receipts/*.json`, `wall.html`, `lab-index.json`.


## v0.2 additions (2026-12-19)

- `external-receipts.json`: ORB `claims/outside_receipts.jsonl` snapshot (23 rows) — bench_outside_run 6, sister_repo_outside_run 16, pending_classification 1. The wall renders only the 6 bench runs in a separate "ORB external receipts — ledger, kept separate" section. Sister runs are not counted as runs of this bench; pending isn't counted.
- `remedies-v0.json`: export of ORB's `uc30/remedies.json` — 37 reason codes, en + zh text. Five high-value codes are `actionable_v1` with a real checker command, JSON field path and bounded expected result; 32 remain `text_only_v0` with nulls. See root README for the five codes. Spot check: STAGE_EVIDENCE_MISSING and INCLUSION_MISMATCH both resolve to real remedy text.

The sample stats (3 receipts) and the external ledger are deliberately separate. Do not add them together to claim an "independent" count for our own receipts.


## Tests (2026-12-19)

`python -m pytest test_lab_v0.py -q` → **7 passed in 0.15s**（test-only deps: pytest, jsonschema）。首跑 1 失败：ORB 的 evidence_refs 是对象不是字符串，schema 已按真实输入修。详见 `TEST-REPORT-20261219.md`。

`remedies-v0.json` also carries `has_fixture_reach` / `requires_key` from ORB `uc30/fixtures/reason-coverage.json`: all 37 have a reach path; only STH_INVALID and STH_KEY_ID_MISMATCH need a key.


## Lab Request v0 — local intake front door (2026-12-19)

- `lab-request.schema.json`: required `claim` (≥20 chars), `evidence` (non-empty URL/path list), `requested_instrument` (`ORB` | `AITB`); optional `subject`, `negative_control`, `contact`, `notes`.
- `lab_submit.py --request <json>` validates and writes `requests/REQ-<date>-NNNN.json` with `state: queued`, `answer_report_id: null`. **A queued request is not a verdict.** Manual runs use `lab_runner.py`; the separate maintainer-triggered `lab-run` workflow can run one allowlisted instrument and post a prototype response (below).
- `requests/REQ-20261219-0001.json` is the example request; `lab_submit.py --check` validates queued requests.
- Tests: `python -m pytest test_lab_v0.py test_lab_submit.py -q` → **13 passed in 0.16s** (6 new for the intake: valid example, queued state, distinct ids, reject empty evidence, reject short claim/wrong instrument, existing requests valid).

Next gap: a runner that consumes a queued request into the correct bench + returns a report id. Not built yet.


## Lab Runner v0 (2026-12-19)

- `lab_runner.py REQUEST.json` reads a queued request and dispatches it:
  - ORB → runs `probe.py --text <claim> --out ...`; writes the heading (HUMAN/…) and probe_kind to `responses/<request_id>.json`. Example claim is unknown → HUMAN. Not a verdict.
  - AITB → runs `aitb_run(preset)` via our local DSH bridge (offline default); writes counts/items/exit_code. Request needs `preset` (e.g. demo).
- Example: `requests/REQ-20261219-0002.json` → `responses/REQ-20261219-0002.json` (AITB demo: exit 0, PASS 3, 0 negative controls).
- Runner tests are in `test_lab_runner.py`.
- Still a local prototype: no queue daemon, no auth, no sandbox for untrusted presets, no public endpoint. The input request file is not modified; the response file is separate.

**Guard added 2026-12-19**: `lab_runner.py` by default only allows AITB presets `demo` and `selftest` (both safe local presets). Other presets need explicit `--allow-any` (local trusted use). This is an allowlist, NOT a sandbox: do not open arbitrary presets to strangers. Test `test_aitb_preset_outside_the_v0_allowlist_is_refused` covers the refusal.


## Bench health snapshot (2026-12-19)

`bench-health.json` records dated facts with sources, not one global number:

- ORB main now a64b1f4 (record issue #108; only REPORTS.md +1 line) — still 70/74 after our Windows rerun; earlier d6a2e9a was 69/74 then 70/74 after pins fetch. acceptance_report.json (12-13, tested 3aeca12) 73/73 PASS; STATUS.md (12-16) says 73 of 73 stations; Muse 12-18 repair branch 86ccb324/bc6be882 is **66/74 PASS, 7 FAIL, 1 SKIP**, unmerged; **our runs on main (12-19, after preflight pass) are 69/74 PASS, 4 FAIL, 1 NOT_APPLICABLE on Windows AND in a Linux container with requirements installed; after `pins_fetch.py --fetch` the Windows rerun is 70/74, 4 FAIL, 0 N/A (same four FAILs)** — reports/ORB-ACCEPTANCE-WINDOWS-20261219.md; issue #108 follow-up.
- AITB main eec2fd28; 4 public presets, CLI only; local selftest sample is EXPECTED_RED.

The wall now shows this "Bench health" section; test added in `test_lab_v0.py`.


## Lab Dossier v0 — the standards-review view (2026-12-19)

`lab_dossier.py --subject "SynomosAI/open-review-bench"` builds `dossiers/SynomosAI-open-review-bench.html` + `.json` from three separate sections: our 1 normalised sample receipt (LAB-20261219-0001), the 4 ORB external-ledger rows that mention this subject, and ORB bench health (3 dated states including the 66/74 branch). It is a reading aid: "No single score. No certification. Not an independent review." Unknown subject gives empty, not a fake row. Tests: 3 new in `test_lab_dossier.py`.


## Light execution guard (2026-12-19)

`lab_runner.py` now runs an AITB preset in a fresh working directory `artifacts/<request_id>-aitb`, with `timeout_s` 30 by default (clamped 1–60, from the request), `offline: true` by default. The response records `workdir`, `timeout_s`, `offline`. This is only a **light guard**, not a sandbox: it does not isolate the filesystem/network or prove safety; the demo/selftest allowlist remains.


## Red-team pass on the prototype (2026-12-19)

Found and fixed: `run_request` only checked that `request_id` started with "REQ-", so an ID like `REQ-../../escape` could escape the artifacts/responses directories. Now `lab_submit.validate` enforces `REQ-YYYYMMDD-NNNN` (digits only) and `lab_runner.run_request` calls that same validator before dispatch. Also added caps: claim ≤4000 chars, evidence 1–50 strings ≤2048 chars; preset regex rejects `../`; timeout clamped 1–60; a request-provided `cwd` is ignored. Tests: `test_lab_security.py`, 5 tests.

This is still an allowlist/light guard, not a security sandbox.


## Nine-voice routing + test_design intake (2026-12-19)

- Request schema now accepts optional `test_design` (<=8000 chars) and `domain_hints` (<=10). `lab_submit.submit` auto-writes `routing/<REQ>.json/.md` via `nine_voice_lab.py` (reads the 9-seat roster snapshot `nine-voices.json`, from ORB `ambassadors.json`).
- Base seats: 诺学 Didaskalos (question->case), 诺衡 Krites (run + red/green), 诺律 Lex (wording gate). Domain seats on keyword/hint: 诺康/诺桥/诺声/诺卫/诺丰/诺源. Each route includes the seat's duty, may, may_not; no seat approves/signs/changes expected.
- Example REQ-20261219-0003 routed to 诺学, 诺衡, 诺律, 诺康, 诺卫; lex pass. `test_design` is only a routing input — runner still executes only ORB probe or allowlisted AITB demo/selftest presets. No arbitrary command.
- Tests: `test_lab_ninevoice.py` 6 new. See reports/LAB-NINE-VOICE-AUTONOMY-20261219.md.

## Docker sandbox pilot (2026-12-19)

`SANDBOX-20261219.md`: Docker 29.7.2 + python:3.13-slim, `--network none --read-only`, tmpfs `/work`, nonroot 65534, cap-drop ALL, no-new-privileges, pids/memory/cpu limits. Demo result inside container: PASS 3/3. First attempt was red because AITB's default cmd cwd is its read-only package dir; fixed by copying repo into tmpfs. This was the initial pilot; later integrated into lab_runner (next section). Still not a hardened public sandbox.


## Docker sandbox path integrated into runner (2026-12-19)

`lab_runner.py --sandbox` (or `run_request(..., sandbox=True)`) now dispatches AITB `demo`/`selftest` to `run_aitb_docker()`: Docker 29.7.2 + local `python:3.13-slim`, `--network none --read-only`, tmpfs `/work`, uid 65534, cap-drop ALL, no-new-privileges, pids 64, memory 256m, cpus 1. It copies the read-only AITB source into tmpfs and runs the allowlisted preset. Demo: PASS 3; selftest: FAIL 3 expected negative controls + FAIL 3, PASS 1, exit 0 (current upstream); `negative_control_items=3`. 4 new tests in `test_lab_docker.py` (skip if no Docker). Full suite at that point: 37 passed in 86.20s. Still a pilot, not a hardened service.

## Docker sandbox hardening register (2026-12-21)

[`THREAT-MODEL.md`](THREAT-MODEL.md) is the threat model and explicit non-claims. `lab_runner.docker_command()` now pins the content-addressed image ID `sha256:0e638a7b…aedbc`: official Python Alpine base `python:3.13-alpine@sha256:2daf…a06e` plus busybox/busybox-binsh 1.38.0-r13. Release asset `sandbox-image-busybox-r13-20261221`/`LGD-LAB-SANDBOX-IMAGE-busybox-r13-20261221.tar.gz` has sha256 `15e601…fe56`; CI downloads, verifies and loads it. `--pull=never`, IPC/network disabled, tmpfs + file/process limits; unpinned tags are refused. OSV querybatch on its 28 apk packages: **0 hits** (official Alpine base had 4 busybox; earlier Debian slim pins 35→21). Actual AITB demo/selftest and probes rerun. Still **pilot**: no production multi-tenant claim, no custom seccomp audit, no full signed SBOM/exploitability triage, Docker daemon trusted/root-level.

`sandbox_probes.py` (2026-12-21) runs eight bounded container-side probes with the same `docker_base_args()`: external TCP connect fails, rootfs write blocked, `/work` writable, uid/gid 65534, NoNewPrivs=1, CapEff=0, Seccomp=2 (filter mode, default profile), nofile=256. All passed; cgroup memory=268435456, pids=64, cpu.max=100000 100000. It is a narrow probe, not independent packet capture / stress / escape testing. `THREAT-MODEL.md` records these probes and the patched-image OSV 0 result; full signed SBOM, exploitability triage, sustained stress and custom seccomp remain not done.

`sandbox_resource_probes.py` (2026-12-21) tests three one-shot limits: disk write hit ENOSPC after exactly 67,108,864 bytes; pids spawned 63 then EAGAIN; 300MB touched memory was OOM-killed (exit 137) after we added `--memory-swap 256m`. That last flag was a real bugfix — with `--memory 256m` alone, default swap allowed 256m RAM + 256m swap (512m total), and the 300MB probe had fit. Still one-shot, not sustained stress.

`sandbox_stress_probes.py` (2026-12-21) adds a short repeated soak: 50 cycles of 32MB touched allocation + GC, 4MB write/delete and 750 total forked children inside one container → 0 errors, elapsed 2.219s, max memory.current 10,944,512 bytes, memory.peak 44,490,752 bytes, zero OOM kills. A separate 1000-cycle run (15,000 forks, 44.427s) also passed with 0 errors and 0 OOM kills; it remains a finite soak, not an hours-long stress test.


## Seat start/output/stop protocols (2026-12-19)

`seat-protocols.json` gives each of the nine seats a trigger, inputs, what it does, must_return, stop condition, and handoff. Tests in `test_lab_seat_protocols.py` check exact 9-seat coverage, required fields, and that no protocol grants approval or human signature. At that stage full 8-file suite: 40 passed in 94.81s (Docker integration tests are the slow part).


## Lab Plan v0 + closed execution catalogue (2026-12-19)

- `lab-catalog.json` is the closed list of what Lab v0 can actually run: `orb.probe`, `aitb.demo`, `aitb.selftest`, `rfc9162.inclusion`. Each records its scope. AITB demo/selftest are smoke/negative-control runs, not evaluations of the requester's claim.
- `lab_plan.py REQUEST.json` produces `plans/<REQ>.json/.md`: seats, lex gate, one registered execution or a clear reason it is unavailable. If `test_design` is free text it stays `recorded_not_executed` — v0 does not compile prose into code. If the lex gate blocks, `available` is false.
- Example: `plans/REQ-20261219-0003.json` has execution `aitb.selftest` (available) and explicitly says its scope does NOT evaluate that claim; test design is a draft.
- 4 tests in `test_lab_plan.py`. At that stage (9 test files): 44 passed in 74.17s.


## Author Ticket v0 — where free-text test_design goes next (2026-12-19)

`lab_author_ticket.py REQUEST.json` writes `author-tickets/AT-<date>-NNNN.json/.md`: a **draft_needs_author** ticket, not a test. It preserves the claim + test_design + route seats, points at the current execution and its scope, and lists the six questions an author must answer (positive case, negative control, oracle, scope, stop condition, registration). It does not edit `lab-catalog.json`. Example: `AT-20261219-0003`, current execution `aitb.selftest` with its "does NOT evaluate" scope. Tests: `test_lab_author_ticket.py` 2 new. At that stage (10 test files): 46 passed in 12.51s.


## Lab Test Spec v0 — proposed specs from author tickets (2026-12-19)

- `lab-spec.schema.json`: requires spec_id `SPEC-YYYYMMDD-NNNN`, request_id, title, instrument, claim_scope, positive_case, negative_control, oracle, stop_condition, does_not_cover, author, status `proposed`; `additionalProperties: false`.
- `lab_spec_check.py --register lab-spec-example.json` writes `specs/SPEC-20261219-0001.json` (status proposed, example_only true). It does NOT edit `lab-catalog.json`, so it does NOT become executable.
- Validation rejects missing oracle and command-like fields such as `cmd` — a spec is prose facts, not a shell recipe.
- Tests: `test_lab_spec_check.py` 4 new; current full suite (11 test files): **50 passed in 12.09s**.


**Public alpha snapshot (2026-12-19):** https://github.com/SynomosAI/lgd-lab — snapshot only, not a service/certification; 36 self-contained snapshot tests passed, 50 in the full original workspace.


## Manual Lab Digest v0 (2026-12-19)

`lab_digest.py --write` writes `digests/20261219.md/.json` from the local ledgers: sample receipt counts, external ledger counts, requests total/answered/pending, latest ORB health, and the three human gates (new scope/permission, outward post/certification language, human counter-sign/owner approval). Current digest: 2 requests total, 1 answered, 1 pending (`REQ-20261219-0001`); latest ORB health `a64b1f4` 70/74, 4 FAIL. It explicitly says no scheduler/daemon implied. 2 tests; current suite (12 files): **52 passed in 12.77s**.


## Gate 1 — receipt integrity + public snapshot hygiene (2026-12-20)

- **Signature state superseded by Gate 3 below.** Gate 1 added a digest and an explicit unsigned signature; that was the correct state before a real signing key existed. Current samples are signed over **RFC 8785** payload digests with the public demo key (`key_id: lab-demo-20261220`).
- Public snapshot hygiene: sample receipts, `lab-index.json`, dossier JSON, `nine-voices.json` and the response example no longer expose absolute local paths or the personal hostname; the values are relative references or explicit redaction markers. A test scans non-hidden JSON/MD/HTML/TXT files under `lab-v0/` for local drive paths and the old hostname. Runtime runner output is still a local working record — do not commit it without the same redaction check.
- `python lab_v0.py render` is accepted again (the documented subcommand had been missing; no-argument render still works).


## Gate 3 — RFC 8785, Ed25519 signatures, Merkle receipt log (2026-12-20)

- `jcs8785.py` is a full RFC 8785 canonicalizer (vendored from the workspace `tools/jcs.py`). It passed 6/6 official json-canonicalization vectors locally, including UTF-16 key ordering. `payload_sha256` is sha256 over the RFC 8785 bytes of every top-level field except `integrity`; `canonicalization: "RFC8785"`. It is no longer a "sorted compact JSON" lookalike.
- `receipt_signing.py` + `signers.json` + `keys/lab-demo-20261220.seed`: Ed25519 signature over the 32-byte payload digest. A signed block has `state:"signed"`, `alg:"Ed25519"`, `key_id`, `signature`; it must NOT carry a self-asserted `verified`. `check_integrity` computes verification through the public signer registry. The seed is intentionally public test material: **not an identity, not a trust anchor, not external validation**.
- `sign_receipt.py sign|verify` signs/verifies one receipt. Tampered signature bytes, unknown `key_id`, a changed body and a self-asserted `verified:true` all fail.
- `receipt_log.py build|verify` writes `receipt-log.json`: leaves are sha256(0x00 || payload_sha256), nodes sha256(0x01 || left || right); it includes per-receipt inclusion proofs and an Ed25519-signed checkpoint over the declared tree size/root. Current 3-leaf root: `91d0542c6c475c4350374c34cb7fb2dd6d58401ae584fa8b4902fd2add4ced53`. Changed proof, changed root, or changed checkpoint fail verification.
- **LGD boundary (why this is not "authority"):** a valid signature or Merkle root does not upgrade `evidence_level`/independence or change any verdict. A signed E2 same-operator sample evaluated against an E3 requirement is still `NOT EVALUABLE` (test). Signature is authorship, not truth, not permission. No external witness, no independent validation, no identity proof.
- Tests: 9-file suite **85 passed**; the 55 in `test_lab_v0.py` include RFC8785 key-order/number tests, signature tamper/unknown-key/self-assert checks, and inclusion-proof/root/checkpoint negatives. Test-only dependency: `cryptography==50.0.1` (Ed25519).


## LGD claim-outcome layer — a receipt is not yet a claim decision (2026-12-20 prototype)

`lab-v0/claim_outcome.py` adds a small, deliberately separate layer above a receipt. It does **not** change any measurement verdict (`PASS`/`FAIL`/`EXPECTED_RED`) and does not issue an authorisation. It answers one stated claim requirement with one of the four LGD check outcomes: `REFUSE > NOT EVALUABLE > STALE > ALLOW`.

Gates, checked in this fixed order and stopped at the first non-PASS gate:

1. `receipt_integrity` — `receipt_integrity.check_integrity`; digest mismatch / invalid signature → **REFUSE**; missing integrity → NOT EVALUABLE.
2. `scope_match` — optional nested `scope` requirement: every leaf must exist in the receipt and exactly match (e.g. `{"subject":{"project_id": "..."}}`); a missing or different subject/version is NOT EVALUABLE, not REFUSE. No `scope` requirement → PASS.
3. `evidence_level` — receipt level must be at least `required_evidence_level`; otherwise NOT EVALUABLE (missing evidence is not a pass).
4. `independence` — if `require_independent` is true, the receipt must declare an independent run; otherwise NOT EVALUABLE.
5. `freshness` — `as_of <= valid_until` required; after the window → **STALE**; no window declared → NOT EVALUABLE.

The result carries `outcome`, `first_blocking_gate`, five gate rows (`PASS`/`FAIL`/`NOT_EVALUATED`), an actionable `next_action` (what would change a blocked result) and `not_claimed`. Gates after the blocking gate are recorded `NOT_EVALUATED` (“not reached”), not a second refusal. `as_of`/`valid_until` live in the claim requirement because the prototype receipts do not yet carry a validity window.

Worked expectations (tests in `test_lab_v0.py`): receipt `LAB-20261219-0001` is E2 same-operator; E2 + not requiring independence + in-window → ALLOW; E3 → NOT EVALUABLE; require_independent → NOT EVALUABLE; `as_of 2027-01-02` (valid_until 2026-12-31) → STALE; tampered body → REFUSE; tamper+low-level+expired → REFUSE (priority holds). The self-contained 9-file suite is **85 passed**.

This is a proposed **claim evaluation** prototype, not an accreditation, not an entitlement, and not a formal proof.


## Maintainer-triggered automatic path (2026-12-20)

`.github/workflows/lab-auto.yml` runs on `issues: labeled` only when the label is **`lab-run`**. A maintainer applies the label after reading the request; a submitter cannot trigger the jobs alone. `lab-v0/lab_auto.py` parses the GitHub issue-form markdown (`claim`, `evidence`, `requested_instrument`, optional `preset` / `test_design` / `domain_hints`), builds a request_id `REQ-<UTC date>-<issue number padded>` and runs `lab_submit.validate` before executing anything.

It can run only the existing allowlist: **ORB probe** (pinned `SynomosAI/open-review-bench` at `a64b1f4…`) or **AITB demo/selftest in the Docker pilot** (pinned `AITB-Bench/aitb-bench` at `eec2fd28…`). The workflow writes `lab-auto-out/<request>.json`, `comment.md` and `lab-auto-result.json`, uploads the artifact and comments a short result on the issue. It never runs `test_design` as code, never accepts another preset, and never posts an approval/certification. Validation/run failure yields a comment saying no result was produced, not PASS.

Boundary: the label path is a maintainer-triggered alpha prototype, not a public service; it depends on the two pinned external checkouts and the Docker pilot. `lab_runner.py` accepts `LAB_ORB_DIR`, `LAB_AITB_SRC`, `LAB_AITB_SERVER` overrides for local testing.


## Gate 4 — SD-JWT selective disclosure (2026-12-20 demo)

- `sdjwt_receipt.py` uses the `sd-jwt` 0.10.4 reference implementation (P-256/EdDSA; `jwcrypto`, `PyYAML` pinned) to issue an SD-JWT from a signed receipt and present only chosen fields (`SDJWTIssuer` / `SDJWTHolder` / `SDJWTVerifier`).
- Anchor claims stay visible: `iss`, `receipt_id`, `receipt_payload_sha256`, `receipt_signature_key_id`; the signed receipt itself is still verified with `receipt_integrity`. `check_verified_against_receipt` rejects any disclosed value that differs from the signed receipt.
- `sdjwt-example.json` discloses only `claim`, `verdict`, `evidence_level` from LAB-20261219-0001; fields such as `limitations`, `evidence_refs`, `counts`, `independence` are not in the presentation. Verification + tamper tests in `test_lab_v0.py`.
- **Boundary:** this is a demonstration presentation layer on top of the signed receipt, using the 2024 reference implementation. We do not claim final SD-JWT standard adoption; there is no holder key binding (nonce/aud) in this demo; the SD-JWT issuer reuses the public demo Ed25519 key and is not external validation. `sd-jwt==0.10.4` plus pinned deps are test/demo-only dependencies.
- 9-file suite: **85 passed**; `test_lab_v0.py` 55.


## Gate 5 — Reliance Record, precommit, sample audit, witness protocol (2026-12-20)

- `reliance_record.py`: signs one claim-level decision (requirement + receipt anchor + outcome + first_blocking_gate + gates + next_action). `reliance-example-allow.json` (ALLOW) and `reliance-example-blocked.json` (NOT EVALUABLE); `verify(record, receipt)` recomputes from the signed receipt and rejects changed outcome/receipt. A signed reliance record is not an entitlement.
- `precommitment.py`: RFC 8785 fingerprint of the defining request fields before execution, signed by demo key; `verify(precommit, request)` detects later claim/test-design change. Timestamp ordering still needs an external anchor. No historical precommit is claimed.
- `sample_audit.py` + `sample-audit-example.json`: deterministic sample selection from the signed receipt-log root (`sha256(root||uint32be(index))`), status `selected_not_reviewed`. It is a sampling plan, not an audit result.
- `witness.py` + `witness-registry.json` + `witness-example-demo.json`: Ed25519 witness statement over tree_size/root; local demo witness key, explicitly **not an external witness**. A real witness must be the external party's own key. No external witness exists yet.
- Tests: **85 passed**, `test_lab_v0.py` 55, including reliance/precommit/sample-audit/witness positive and negative controls.


## Gate 6 — signed withdrawal / supersession lifecycle (2026-12-20)

- `lifecycle.py`: signed events (`withdraw` or `supersede`, target_report_id, effective_at, reason, optional replacement_report_id); history is never deleted. Signature binds the statement; **signer authority is checked at `effective_at`** via the shared `signer_authority` gate (updated 2026-12-21, PR #48). The public demo key is policy mechanics, not a real identity.
- `state_of(report_id, events, as_of)` returns active/withdrawn/superseded at the date; `apply(outcome, report_id, events, as_of)` attaches lifecycle state and downgrades an ALLOW to **STALE** with `first_blocking_gate="lifecycle"` + next_action (use replacement or re-evaluate). REFUSE / NOT EVALUABLE keep priority.
- Tests: withdrawing after an ALLOW yields STALE; before effective_at still active; supersede points at replacement; missing E3 remains NOT EVALUABLE; tampered event fails. No active event is applied to the current sample receipts.
- 9-file suite: **85 passed** (`test_lab_v0.py` 55).

**Still not done (Gate 6 snapshot; later gates added some of these):** structured scope matching, dispute/appeal, instrument qualification registry, larger evaluation catalogue, real external witness/adoption.


## Gate 7 — structured scope matching + signed dispute (2026-12-20)

- `claim_outcome` now has a `scope_match` gate second in order: the optional nested `scope` requirement must match the receipt exactly on every leaf; missing/mismatched scope gives NOT EVALUABLE (not REFUSE), with a next_action naming the subject/version problem. `reliance-example-allow.json` / `reliance-example-blocked.json` were re-signed to include the scope gate and a sample scope.
- `dispute.py` + `dispute-example.json`: signed challenge record pointing at a reliance id, challenged gate, counterexample sha256, reason; `verify`/`open_disputes`. Status is `open`. A dispute is an allegation, **not a finding**, and does not by itself downgrade a decision; a separate adjudicator response is not implemented yet.
- Tests: 9-file suite **85 passed**; `test_lab_v0.py` 55.
- Still open: instrument qualification registry, larger evaluation catalogue, real external witness/adoption. No external adjudication exists.


## Gate 8 — instrument qualification registry (negative-control evidence first, 2026-12-20)

- `instrument_qualification.py` builds a signed qualification record for the narrow scope **`negative_control_sensitivity`** only, from an AITB selftest receipt: `negative_control.required=true`, `observed>0`, `FAIL>=observed`.
- `instrument-qualification-example.json` (from LAB-20261219-0003: 3 expected-FAIL negative controls, evidence E1) and `instrument-qualification-registry.json` (demo registry). `verify(record, receipt)` recomputes and rejects tampered record / wrong receipt; `assess(demo)` / `assess(ORB receipt)` return no qualification.
- Boundary: this is *not* a general instrument certification, not independent validation, not proof of truth. It only records demonstrated negative-control sensitivity for the AITB selftest; evidence remains same-operator E1.
- Tests: **85 passed**; `test_lab_v0.py` 55.
- Still open: larger evaluation catalogue, real external witness/adoption, adjudication of disputes.


## Gate 9 — signed dispute adjudication / appeal response (2026-12-20)

- `adjudication.py` + `adjudication-example.json`: signed response to a dispute (`upheld` or `rejected`, rationale, decided_at). `verify`, `latest_for`, `dispute_status`, `apply`.
- A **rejected** dispute leaves the original ALLOW unchanged (example). An **upheld** one downgrades ALLOW/STALE to **STALE**, sets `first_blocking_gate="dispute"` and next_action to re-evaluate. No original record or dispute is deleted.
- Boundary: the adjudicator's authority is not verified; no real external adjudicator exists. The example adjudication is a demo `rejected` response, not a real appeal.
- Tests: **85 passed**; `test_lab_v0.py` 55.
- Still open: larger evaluation catalogue and real external witness/adoption.


## Gate 10 — evaluation catalogue coverage snapshot (2026-12-20)

- `evaluation-catalogue.json` is a **coverage map, not a capacity claim**. It records 4 Lab-executable entries, 73 ORB acceptance stations (ids/stations/source statuses only), and 23 ORB gap cards: total **100 catalogue entries**. Sources: pinned ORB `a64b1f4` snapshot (acceptance station metadata tested_commit `3aeca12`) + `lab-catalog.json`; source file sha256 recorded.
- Only the 4 under `executable` are runnable by Lab today (`orb.probe`, `aitb.demo`, `aitb.selftest`, `rfc9162.inclusion`). The 73 station entries are copied source-report metadata and were NOT re-run by Lab; the 23 gap cards are known gaps, not checks the Lab can decide. Gap status mix: 3 covered / 11 analogous / 9 out_of_scope.
- `catalogue.py` validates schema, group counts, total, ids and source hashes; tests catch wrong total/duplicate id. Tests: **85 passed**; `test_lab_v0.py` 55.
- Do not describe this as “Inspect-scale 73 new tests” or as “Lab covers 100 checks”.
- Still open: real external witness / real external adoption only.


## Audit remediation P0 — full-repository test coverage (2026-12-20)

- `test-inventory.json` enumerates **12** `test_lab_*.py` files: snapshot (9 files), runner (1), security (1), docker (1); no test file is outside a profile.
- `record_test_run.py --profile snapshot|runner|security|docker` records profile, scope, requires, inventory sha256, file hashes, environment, exit code/result. Local run on 2026-12-20: **snapshot 85, runner 5, security 5, docker 4 = 99 passed across all 12 files**. Running the snapshot profile again after the others stays 85 passed (artifact cleanup).
- `.github/workflows/tests.yml` keeps the snapshot job and adds a `profile-tests` matrix (runner/security/docker) that checks out pinned ORB `a64b1f4…` and AITB `eec2fd28…`, makes the pinned AITB importable, sets `LAB_ORB_DIR`/`LAB_AITB_SRC`/`LAB_AITB_SERVER`/`PYTHONPATH`, and uploads a manifest for each profile. `lab-v0/aitb_cli_bridge.py` is the CI bridge (same allowlist semantics as the DSH plugin); `test_lab_docker.py` skips if Docker is unavailable (SKIP, never PASS).
- `conftest.py` removes artifact dirs created by a test so one checkout can run all profiles without breaking the public-snapshot privacy scan.
- Boundary: 94 is the local all-file result; CI evidence is per-profile artifacts. It does not prove production security or third-party independence.


## Audit remediation P1 — signer authority mechanics (2026-12-20; owner directive: demo key active; operator retired)

- `signers.json` is schema 0.2: each signer has `identity`, `key_class`, `status`, `valid_from`/`valid_until`, `permissions`; registry has `revision` and `history`. Per the owner directive, the public demo key `lab-demo-20261220` is **active** again with all sign_* permissions for the prototype phase (it remains a public test key, not a real identity). The operator key `lgd-lab-operator-20261220` remains in the registry as **retired/unused**; its private seed is outside the repo and is not used for signing.
- `signer_authority.py`: `check_authority(key_id, action, as_of)`, `check_object_authority(obj, as_of)` (schema→action map), `revoke_signer(registry, key_id, at, reason)`, `rotate_signer(registry, old_key_id, new_signer, at, reason)`.
- Tests prove: the active demo key passes authority for a signed receipt on 2026-12-20; the retired operator key is rejected; expired, revoked and missing-permission demo-key states fail; rotation retires old + appends successor/history; revoking twice raises. Snapshot **85 passed** / 52 in `test_lab_v0.py`; all 12 files **96 passed**.
- **Boundaries / updated 2026-12-21 (PR #48 + signer ledger):** signature verification is still distinct from authority, but authority is now enforced before signing on the six object builders, `sign_receipt.sign_file`, and `receipt_log.build_log` via `signer_authority.sign_object` / `require_authority`. `witness.make_statement` uses its separate witness registry. Public demo seed still signs current sample fixtures and is NOT a real identity. The operator private seed is outside the repo. `signer_ledger.py` adds a separate JSONL signer-lifecycle ledger: each entry carries seq / prev_sha256 / at / event and an Ed25519 signature through the shared `sign_object` gate; `append_file` verifies then appends one line; `verify_ledger` recomputes the chain and signatures. It detects local edits or truncation of earlier entries via the chain; `make_anchor` + `verify_anchor` add a signed checkpoint of entry count/tail so a separately retained anchor can detect truncation/extension. If one operator controls both ledger and anchor they can still replace both; this is not a transparency service. Authority is checked at append/anchor time, not replayed from history. Registry `history` remains mutable display data. Shipped demo files `signer-ledger.jsonl` (2 entries seeded from current registry history) and `signer-ledger-anchor.json` (tail `3f300f87…6f05`) verify locally with `python signer_ledger.py signer-ledger.jsonl --anchor signer-ledger-anchor.json`.


## Self-use — dogfooding the Lab on our own AITB selftest request (2026-12-20)

- We opened our own Lab test request: issue #21 “self-use: AITB selftest negative-control evidence”, applied `lab-run`, and the lab-auto workflow ran at main e5a6026 (run 50568605741, success). github-actions comment (issuecomment-7878754416) reports REQ-20261220-0021: AITB selftest, exit_code 0, counts FAIL 3 / PASS 1, negative_control_items 3. The response is the allowlisted instrument output, not a verdict.
- We then signed `reliance-self-use.json` (Reliance Record REL-20261220-0010): receipt LAB-20261219-0003 + scope (project/commit/preset) + requirement E1/same-operator/valid_until 2026-12-31 → ALLOW, `first_blocking_gate` null; verify() passes and authority check passes for the active demo key.
- This is **internal, same-operator E1 use** — not independent verification, not an external claim, and not a certification. It shows our own request→response→Reliance Record path in use.
- The workflow response confirms the selftest's 3 negative-control items; it does not validate unrelated claims about LGD Lab.


## Nine-voice routing in the automated workflow (2026-12-20)

- Before this fix, only manual `lab_submit.submit()` wrote a `routing/` file; the `lab-auto` issue path called `lab_submit.validate()` and `run_request()` directly, so the nine-voice router was **not** active there. (The previous self-use issue #21 had no routing file.)
- `lab_auto.build_request` result now goes through `nine_voice_lab.route(req)` **before** any instrument runs. The workflow artifact contains `route.json` / `route.md`; `comment.md` shows routed seats and lex gate; `lab-auto-result.json` includes `routed_seats` and `lex_blocked`.
- If `lex_gate.blocked` is true, **no instrument runs**: the run ends with an error comment that names the blocked wording; route is retained in the artifact.
- The nine seats (didaskalos, ops, lex base + domain seats medical/itu/w3c/witness/nomos/core) are a deterministic roster-based **routing rule**, not nine autonomous LLM reviewers; no seat may approve, sign for a human, change expected values, or count an AI as a third-party witness.
- Tests: snapshot **85 passed**; all 12 files **99 passed**. The route for the previous self-use request text is didaskalos/ops/lex.


## Audit remediation P2 — remediation registry checker (2026-12-21)

- `remediation_check.py` joins an observed reason code to `remedies-v0.json` and returns `ready` (actionable, command + field + expected text), `manual` (`text_only_v0`), or `not_evaluable` (missing/unknown code or malformed entry).
- `--audit-registry` verifies the registry itself: 37 codes = 5 `actionable_v1` + 32 `text_only_v0`, each with change text, and every actionable entry has command/where/expected.
- `--findings CODE1,CODE2 [--after CODE3]` reports whether the same reason code is still present after a supplied recheck list: `still_present` or `cleared_on_recheck`. The latter says explicitly **this is not a PASS**; it does not run the checker or certify the overall record.
- Tests: 4 new tests (registry audit, ready/manual/not_evaluable classification, after-state not a pass, malformed actionable → not_evaluable). Snapshot tests now 106 in `test_lab_v0.py` = 64 passed; total 120.
- Boundary: registry semantic coverage, not a truthful-verdict engine. It never auto-applies a fix; executable commands were not executed by this checker. No external claims.
