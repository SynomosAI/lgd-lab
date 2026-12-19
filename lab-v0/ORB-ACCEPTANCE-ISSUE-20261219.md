I tried to check the in-tree 73/73 on current main, and got 69/74 in two environments. I may be missing a step; preflight passed before each run. Is `d6a2e9a` expected to be green?

Clean checkout of `d6a2e9a64886b298f5d01e989c28f170a3cb7a80`, `tree_dirty=false`, `python acceptance.py --out-dir ...`, exit 1:

- Windows, CPython 3.13.15 (win32), after `tools/preflight_outsider.py --repo .` returned all checks passed: **69 PASS, 4 FAIL, 1 NOT_APPLICABLE / 74**.
- Linux container (`python:3.13-slim`, CPython 3.13.18, x86_64), with git, nodejs and `pip install -r requirements.txt` installed, preflight passed: **same 69 / 4 / 1 and same four FAIL names**.

The one N/A is `pinned theory texts`: `_remote/ is not in this checkout`. I did not count it as PASS.

The four FAILs:

1. `the bench finds its own contradictions` — `10 checks, 2 gaps; 4 problem; ... BROKEN pages agree with scripts: report says PASS, now FAIL; BROKEN the gap registry no longer matches the checks; BROKEN self_diagnosis_report.md is stale`
2. `two machines agree, or someone says why` — `independent runner rc=1`; also prints `2 runs, 36 stations, 36 agree, 0 differ`
3. `a claim of being better must run` — `on 'two machines agree, or someone says why', which is not passing in the last run (False)`
4. `the order the derived files are rendered in is written down, not remembered` — `not run: diagnose, complexity, trust, ip, dataset, engines, merge, quality, number_check, loop, explain, reread, recompute, dispute, manifest -- the plan stops at the first disagreement`

The in-tree `acceptance_report.json` says 73/73 but its binding is for `3aeca12...`, and `STATUS.md` says last measured 2026-12-16 at commit `1a452729` plus the repair branch that carries the page. So I am not sure current main was claimed green.

Full JSON (both runs):

- https://gist.github.com/zhaoxinghua09-cell/00315d495b657ea896ddcc830997a2f9

Did I run it wrong (e.g. should this use `--ci`, or should `_remote` be fetched first), or is this a known red state on main right now?

