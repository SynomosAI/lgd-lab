# Verdict gates — a runnable suite that sits beside the lab

Date: 2026-12-23. Status: proposal, for review by the lab maintainer.

## What it is

A separate public repository, [stevenzhao07/verdict-gates](https://github.com/stevenzhao07/verdict-gates),
holds fifteen checks over six Internet-Drafts: verdict records, state comparison binding,
point-in-time verdicts, lifecycle closure, the agent evidence profile, and — posted
2026-12-23 — authority to dispatch being established before the act rather than recovered
after it. It has no dependencies, needs no network after cloning, and finishes in about two
seconds.

    git clone https://github.com/stevenzhao07/verdict-gates
    python quant/run_all.py

Expected on a fresh clone: `15 gates, 248 assertions, 6 documented known gaps, VERDICT ALL
GREEN`. Six gaps rather than two because four archive-backed citation checks report
themselves as gaps when the external drafts they compare against are not bundled — they say
so instead of passing quietly.

## Why it belongs next to this lab

The lab already adjudicates a receipt into one of four values. The suite adjudicates a
draft into a verdict, and the two vocabularies are close enough that the same work grew
both of them, which is the sort of drift this whole line of work criticises elsewhere. One
of the fifteen gates exists only to hold the two apart in executable form:

| This lab (receiver adjudication) | The drafts (verdict vocabulary) | Binding rule the gate enforces |
|---|---|---|
| `ALLOW` | `pass`, coverage covered and sufficient | both fields must be present and single-valued |
| `REFUSE` | `covers` + `insufficient` | coverage is not sufficiency; a covered question can still be refused |
| `NOT_EVALUABLE` | `cannot_decide` | unreadable input is never read as permission |
| `STALE` | time-bounded verdict with an expired window | stale is not folded into *not evaluable* |

The mapping runs in `quant/gate_vocab_crosswalk.py` with eight cases and three mutants, all
killed.

## Two things this lab might want from it

1. **A gate as a station.** The lab's station metadata describes what each seat checks.
   Two of the fifteen gates — `gate_two_questions` and `gate_fresh_yes` — are shaped as
   stations already: named inputs, a named negative control that must go red, and a
   receipt. If the lab ever wants a station that rejects rather than measures, these are
   written that way.
2. **A mutation habit.** `quant/mutate_two_questions.py` and the mutation half of
   `gate_fresh_yes` delete one mechanism at a time and require the gate to fail. The first
   version of `gate_fresh_yes` had five cases and one mutant survived — deleting the nonce
   binding — which is how the sixth case was found. That is cheap and it catches the case
   where a gate claims a property it does not test.

## What this is not

Not a conformance suite, not a certification, not an accredited result, and no third party
has run it. It is the author's own suite, published so that its claims can be attacked.
Issues with a case that should pass and does not are the wanted kind of reply.
