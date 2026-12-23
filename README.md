# LGD Lab — public alpha snapshot (2026-12-19)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="site/assets/lgd-lab-logo-dark.png">
  <img alt="LGD Lab — Open AI Trust Laboratory — Test · Verify · Trust" src="site/assets/lgd-lab-logo.png">
</picture>

This is a snapshot of a local prototype for a small assurance lab: one receipt shape, one public report wall, a request intake, a nine-seat routing layer, and runners for ORB (claim probe) and AITB (instrument test bench).

**Status: alpha, preview only.** It is not a service, not an accredited testing laboratory, not a certification, and not externally reviewed. No seat or script may approve, sign for a human, or change expected values.

LGD Lab is part of the **SynomosAI** ecosystem. Mother-brand core: *Human & AI, Living and Evolving Together.* (人与 AI，共生共进。) Brand philosophy: **Symbiosis · Governance · Co-evolution**.

## Fastest path (updated 2026-12-20)

| What you want | Do this |
|---|---|
| Try it in ten seconds, no install | Open **https://synomosai.github.io/lgd-lab/#verify**, paste a receipt + requirement (or click a preset). Digest + Ed25519 verification and the five gates run in the browser; nothing is uploaded. |
| One developer command | `uvx --from git+https://github.com/SynomosAI/lgd-lab lgd-lab demo` then `lgd-lab check receipt.json --requirement requirement.json`. Python 3.10+. |
| Use it from an agent | Run the MCP server `lgd-lab-mcp` (stdio). It exposes `lgd_lab_explain`, `lgd_lab_check_receipt` and `lgd_lab_make_request`. The DSH bundle is in `dsh-plugin/` (requires `uvx`). |
| Ask us to run one claim | Use the GitHub “Lab test request” form. A maintainer must apply `lab-run`; a request is not a verdict. |

All paths share the same prototype `claim_outcome` semantics. The browser path
uses WebCrypto Ed25519 and reports `NOT EVALUABLE` when the browser cannot check
the signature. The MCP `make_request` tool only validates/drafts; it never submits
or signs. The plugin metadata is in `dsh-plugin/README.md`.

![LGD Lab local receipt verifier, ALLOW example](docs/assets/lgd-lab-verify-20261220.png)

## How a test result is reported — the card

| | |
|---|---|
| **What I ran** | `tests/test_auditability_examples.py` @ `w3c-cg/ai-agent-protocol` `8427202d28` |
| **Command** | `python -m unittest test_auditability_examples -v` |
| **Observed** | `Ran 14 tests in 0.002s — OK` (exit 0) |
| **Shows** | the four result classes; negative vectors (tampered, out of scope, replayed, malformed) reject |
| **Does not show** | my own run, same-operator (E1); not an independent verdict |
| **Re-run it** | [PR #54](https://github.com/w3c-cg/ai-agent-protocol/pull/54) · lab: https://github.com/SynomosAI/lgd-lab |

Template (Chinese, six-row card / table): [docs/TEMPLATES-REPLY-20261220.md](docs/TEMPLATES-REPLY-20261220.md)
· rendered card: https://synomosai.github.io/lgd-lab/test-report-card.html

## Start here

- **Public site** — https://synomosai.github.io/lgd-lab/ — interactive overview: what LGD adds, four-outcome explorer, reports, boundaries and how to try (`site/`; design notes: `docs/LGD-LAB-SITE-DESIGN-BRIEF-20261220.md`).
- **Culture charter v0.1 (draft)** — `docs/LGD-LAB-ORGANIZATIONAL-CULTURE-20261220.md` — SynomosAI brand core + LGD Lab's seven values, roles, red lines, rituals and a 30/60/90 plan.
- `lab-v0/wall.html` — the report wall prototype, including sample receipts and ORB's external ledger kept separate.
- `lab-v0/digests/20261219.md` — the one-page manual daily digest (no scheduler implied).
- `lab-v0/dossiers/SynomosAI-open-review-bench.html` — a sample standards-review dossier.
- `lab-v0/README.md` — the most detailed status, commands and boundaries.
- `docs/LAB-V0-HANDOVER-20261219.md` — one-page handover (Chinese).
- `docs/LAB-COMPETITOR-LANDSCAPE-20261219.md` — what we took from AI Verify / Inspect / AILuminate etc.
- `docs/LAB-NINE-VOICE-AUTONOMY-20261219.md` — seat duties and autonomy limits.
- `docs/ORB-ACCEPTANCE-WINDOWS-20261219.md` — our own ORB acceptance runs and upstream issue #108.
- `llms.txt` — an agent-readable map of the same entry points and limits.
- GitHub Issues → "Lab test request" — the alpha outside-request form. A maintainer may apply the `lab-run` label to run one allowlisted instrument and post a prototype auto-response (`lab-auto.yml`); submitting alone does not execute anything.

## What is actually here

- Lab Receipt v0 schema + three sample receipts (ORB 1, AITB 2; same-operator, not independent).
- Report wall, dossier builder, remedies from ORB uc30 (37 codes; 5 `actionable_v1` with a real checker command and field path, 32 `text_only_v0`), bench health snapshot.
- Lab Request v0 (`claim`, `evidence`, optional `test_design` / `domain_hints`), with auto nine-seat routing.
- Closed execution catalogue (`orb.probe`, `aitb.demo`, `aitb.selftest`, `rfc9162.inclusion`), plan builder, author ticket, proposed test spec schema/validator.
- Local runner + Docker (`--sandbox`) path for AITB demo/selftest; light guard and allowlist.

## What it does not do

- No live endpoint, account, queue daemon, quota, SLA or human reviewer yet. The `lab-run` label path is a maintainer-triggered prototype, not a public service.
- No independent external receipt has been issued by this lab yet.
- Free-text `test_design` is recorded, not compiled into code. A proposed spec does not edit the execution catalogue.
- Nine seats are deterministic routing over the roster, not nine autonomous LLM processes in production.
- The Docker path is a pilot, not a hardened multi-tenant sandbox.
- No claim of accreditation (ISO/IEC 17025 etc.), certification or "leading".

## Sealed artefacts this lab points at (records, not services)

The lab runs instruments; it does not own the record of what an instrument produced. One sealed
artefact is public today. It is **cited here, not copied here**: no file of it is mirrored into this
repository, and the citation is not a finding by this lab about that artefact.

| | |
|---|---|
| **Presentation** | [Attestrail / 证迹链](https://zhaoxinghua09-cell.github.io/attestrail/) — a presentation layer, not the record |
| **Shelf** | [LGD Shelf](https://zhaoxinghua09-cell.github.io/attestrail/shelf/) — six ports, five gates, six verdict values |
| **The record** | [`zhaoxinghua09-cell/lgd-evaluation-report-v1`](https://github.com/zhaoxinghua09-cell/lgd-evaluation-report-v1), pinned at `3b47764189543b46ad3458bfeb4fd8d043368408` |
| **Seal** | `MANIFEST.sha256` — 22 sealed files, self-digest `356daf24bfa622f3324f658d2eeedfe2ef601b3c68707c8d1132a8d7d103235a` |
| **Chain** | 46 of 46 links, root `9f7f3d8865bfe6bbc152fe7001aee2e79033ada2ffd520741467e77e5c949c6f` |
| **Gate it went through** | AITB strict run `20261222T175929_attestrail-site`: 9 of 9 gates, plus 7 of 7 negative controls required to go red. The served bytes were then compared against the gated bytes: identical. |
| **Machine entry** | [llms.txt](https://zhaoxinghua09-cell.github.io/attestrail/llms.txt) — alias resolution and reading order |

The citation carries the same three limits the artefact states about itself:

- not a service, not an accredited laboratory, not a certification, and not externally reviewed;
- not adopted, endorsed or approved by any organization, and not a standard;
- not independent: every run recorded there was performed by the same operator (E1), with no
  signature and no external witness.

If this README and that package's `CLAIMS.json` ever disagree, `CLAIMS.json` wins.

## Running the snapshot

Python 3.10+; test dependencies are pinned in `requirements-test.txt` (runtime modules are stdlib-only except the Ed25519 path, which imports `cryptography`):

```
python -m pip install -r requirements-test.txt
python lab-v0/record_test_run.py --out test-run-manifest.json
```

That one entry point runs the documented self-contained 9-file subset and writes one manifest: commit/tree, clean-tree state, start/finish UTC, duration, Python/platform, dependency-lock hash and installed versions, per-file hashes, command, exit code and result summary. It is uploaded as a CI artifact; a local author run is not independent validation.

**Current public baseline (commit `2b1edaf`):** the 9-file subset is **38 passed** (verified twice on 2026-12-19: Windows, Python 3.13.15, pytest 9.2.0, jsonschema 4.26.0). **36 passed** is the earlier snapshot before the digest test was added. **50** (original local workspace 11-file suite) and **52** (later original workspace 12-file suite) are historical local-workspace observations, not results of this public snapshot: they need the ORB/AITB checkouts and Docker artifacts that are excluded here. The runner/Docker/security test files remain in the snapshot but are not part of this self-contained subset. Do not quote 50 or 52 as a property of public HEAD.

The bench-health snapshot records several states of ORB, including our own observations: on `d6a2e9a` after preflight 69/74 (69 PASS, 4 FAIL, 1 NOT_APPLICABLE), after `pins_fetch --fetch` 70/74, and after the record-only main commit `a64b1f4` still 70/74. The old in-tree 73/73 is from a different commit. See `docs/ORB-ACCEPTANCE-WINDOWS-20261219.md` and ORB issue #108.

## Source and limits

- ORB: https://github.com/SynomosAI/open-review-bench
- AITB: https://github.com/AITB-Bench/aitb-bench
- The external ledgers in this snapshot are copied from ORB's public `claims/outside_receipts.jsonl` and kept separate from our sample receipts.
- **Licence:** code and executable scripts are Apache-2.0 (`LICENSE`); documentation, reports, data, fixtures and receipts are CC BY 4.0 (`LICENSE-TEXT`); brand names and logos are not licensed. See `NOTICE.md` for the file-type layering. This remains an alpha/review draft: a licence governs reuse and is not a certification, endorsement, or independent validation.


## Receipt integrity and signed authorship (2026-12-20)

The sample receipts now use **RFC 8785** canonical JSON over every field except `integrity` for `payload_sha256`, and carry an **Ed25519** signature from the public demo signer (`key_id: lab-demo-20261220`). The seed is public test material in `lab-v0/keys/`; this is not a real identity, a trust anchor, or independent validation. `lab_v0.check` recomputes the digest and verifies the signature; tampered bytes, unknown keys, and self-asserted `verified: true` are rejected. A signed digest only proves who signed bytes: it does not upgrade the evidence level, independence or verdict. A separate Merkle log (`lab-v0/receipt-log.json`) includes each sample's inclusion proof and a signed checkpoint. **SD-JWT selective disclosure** is demonstrated in `lab-v0/sdjwt-example.json` (`sdjwt_receipt.py`): only `claim`, `verdict`, `evidence_level` are disclosed; the receipt digest/key anchor remains visible. This is a presentation layer using the sd-jwt 0.10.4 reference implementation, not a new proof. Gate 5 adds signed Reliance Records, pre-registration, a reproducible sample-audit plan and a witness-statement protocol (local demo witness only — not external validation). Gate 6 adds signed lifecycle events: withdrawing/superseding a receipt downgrades a still-ALLOW claim to STALE without deleting history. Gate 7 adds structured scope matching and signed dispute records (allegations, not findings). Gate 8 adds a signed instrument qualification registry (narrow negative-control sensitivity scope only). Gate 9 adds signed dispute adjudication responses (upheld downgrades ALLOW to STALE; rejected leaves it). Gate 10 adds a 99-entry evaluation-catalogue coverage snapshot (3 executable + 73 ORB station metadata + 23 ORB gap cards; not a capacity claim). Audit remediation P0 adds a 12-file test inventory and runner/security/docker CI matrix. Audit P1 adds signer status/validity/permission checks plus rotate/revoke helpers; an the owner directive makes the public demo key the active prototype signer; the operator key remains retired/unused. Self-use: issue #21 AITB selftest auto-run + reliance-self-use.json (internal E1 only). Nine-voice routing now runs in lab-auto with route.json/md artifact and lex gate. Updated snapshot after adding the browser/CLI/MCP entry-point tests: **109 passed** across 10 snapshot files (2026-12-22). The previous full-profile baseline was 99 passed across 12 files; the full profile matrix still runs in CI. The public sample paths were also redacted. Self-contained 9-file suite: **85 passed** (Gate 0 baseline 38). Details and limits: `lab-v0/README.md` Gate 1/Gate 3 sections.

## Verdict gates (external, runnable)

[stevenzhao07/verdict-gates](https://github.com/stevenzhao07/verdict-gates) holds fifteen
checks over the five drafts that describe verdict records. Two seconds, no dependencies:
`python quant/run_all.py`. Six known gaps are printed on every run; four of them appear
only because the external drafts they compare against are not bundled. It is a self-run
suite, not a conformance claim. Why it sits here, and the mapping between its verdicts
and this lab's four values: `docs/LAB-VERDICT-GATES-20261223.md`.

## Maintainer-triggered auto-response (2026-12-20)

`.github/workflows/lab-auto.yml` listens for an issue label **`lab-run`** (a maintainer must apply it; submitting the form alone does nothing). It parses the issue form with `lab-v0/lab_auto.py`, runs the same `lab_submit.validate` checks, then runs **one allowlisted instrument**: ORB probe at the pinned snapshot, or AITB demo/selftest via the existing Docker pilot. It writes a response JSON + comment.md, uploads them as the workflow artifact, and comments a short result on the issue.

Not automatic: arbitrary claims, arbitrary AITB presets, `test_design` execution, approval/certification. A failed or invalid request produces a comment that says the run did not produce a result (not a PASS). The workflow pins ORB `a64b1f4…` and AITB `eec2fd28…`; if either checkout is unavailable the run errors visibly. The `lab-run` label must exist in the repo.

## Numbers — single source (2026-12-20)

Headline counts for this snapshot live in [lab-v0/numbers.json](lab-v0/numbers.json): **13 test files**, **125 items** — snapshot 109 (all passing), runner 5, security 5, docker 6. Old figures (9/12 files, 85/99 passed) are historical only and are not the current state. Change the JSON together with the run that produced it.
<!-- numbers:snapshot_passed=109 items_total=125 generated_by=lab-v0/record_numbers.py -->

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
