# LGD Lab — public alpha snapshot (2026-12-19)

This is a snapshot of a local prototype for a small assurance lab: one receipt shape, one public report wall, a request intake, a nine-seat routing layer, and runners for ORB (claim probe) and AITB (instrument test bench).

**Status: alpha, preview only.** It is not a service, not an accredited testing laboratory, not a certification, and not externally reviewed. No seat or script may approve, sign for a human, or change expected values.

## Start here

- `lab-v0/wall.html` — the report wall prototype, including sample receipts and ORB's external ledger kept separate.
- `lab-v0/digests/20261219.md` — the one-page manual daily digest (no scheduler implied).
- `lab-v0/dossiers/SynomosAI-open-review-bench.html` — a sample standards-review dossier.
- `lab-v0/README.md` — the most detailed status, commands and boundaries.
- `docs/LAB-V0-HANDOVER-20261219.md` — one-page handover (Chinese).
- `docs/LAB-COMPETITOR-LANDSCAPE-20261219.md` — what we took from AI Verify / Inspect / AILuminate etc.
- `docs/LAB-NINE-VOICE-AUTONOMY-20261219.md` — seat duties and autonomy limits.
- `docs/ORB-ACCEPTANCE-WINDOWS-20261219.md` — our own ORB acceptance runs and upstream issue #108.
- `llms.txt` — an agent-readable map of the same entry points and limits.
- GitHub Issues → "Lab test request" — the alpha outside-request form (not auto-executed).

## What is actually here

- Lab Receipt v0 schema + three sample receipts (ORB 1, AITB 2; same-operator, not independent).
- Report wall, dossier builder, remedies from ORB uc30 (37 codes, text-only), bench health snapshot.
- Lab Request v0 (`claim`, `evidence`, optional `test_design` / `domain_hints`), with auto nine-seat routing.
- Closed execution catalogue (`orb.probe`, `aitb.demo`, `aitb.selftest`), plan builder, author ticket, proposed test spec schema/validator.
- Local runner + Docker (`--sandbox`) path for AITB demo/selftest; light guard and allowlist.

## What it does not do

- No live endpoint, account, queue daemon, quota, SLA or human reviewer yet.
- No independent external receipt has been issued by this lab yet.
- Free-text `test_design` is recorded, not compiled into code. A proposed spec does not edit the execution catalogue.
- Nine seats are deterministic routing over the roster, not nine autonomous LLM processes in production.
- The Docker path is a pilot, not a hardened multi-tenant sandbox.
- No claim of accreditation (ISO/IEC 17025 etc.), certification or "leading".

## Running the snapshot

Python 3.10+; install only what the selected tests need:

```
python -m pip install pytest jsonschema
python -m pytest lab-v0/test_lab_v0.py lab-v0/test_lab_submit.py lab-v0/test_lab_dossier.py lab-v0/test_lab_ninevoice.py lab-v0/test_lab_seat_protocols.py lab-v0/test_lab_plan.py lab-v0/test_lab_author_ticket.py lab-v0/test_lab_spec_check.py lab-v0/test_lab_digest.py -q
```

In this public snapshot that exact subset is **38 passed** after adding the digest test (36 passed before it). This snapshot excludes the ORB checkout and the local AITB bridge (`plugins/dsh-plugin-aitb/server.py`) plus Docker run artifacts; the runner/Docker tests need those. In the original workspace the full 11-file suite was **50 passed in 12.09s**. Do not read that as a property of this public snapshot alone.

The bench-health snapshot records several states of ORB, including our own observations: on `d6a2e9a` after preflight 69/74 (69 PASS, 4 FAIL, 1 NOT_APPLICABLE), after `pins_fetch --fetch` 70/74, and after the record-only main commit `a64b1f4` still 70/74. The old in-tree 73/73 is from a different commit. See `docs/ORB-ACCEPTANCE-WINDOWS-20261219.md` and ORB issue #108.

## Source and limits

- ORB: https://github.com/SynomosAI/open-review-bench
- AITB: https://github.com/AITB-Bench/aitb-bench
- The external ledgers in this snapshot are copied from ORB's public `claims/outside_receipts.jsonl` and kept separate from our sample receipts.
- No license file has been added to this draft. Treat as a review draft; do not assume reuse permission beyond whatever the source repositories allow.
