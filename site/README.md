# LGD Lab public site

Static, dependency-free public preview. Served from this directory by GitHub Pages.

## Preview locally

From the repository root:

```bash
python -m http.server 8000 --directory site
# open http://127.0.0.1:8000/
```

`index.html` also works from `file://` because the scenario data is in `data.js`, not fetched.

## Files

- `index.html` — the page and all visible copy.
- `styles.css` — visual system, responsive layout, reduced-motion rules.
- `data.js` — precomputed `claim_outcome` scenarios for `LAB-20261219-0001` (ALLOW / NOT EVALUABLE / STALE / REFUSE), generated from `lab-v0/claim_outcome.py`.
- `app.js` — four-outcome explorer, report search/filter, copy buttons.
- `assets/logo-mark.svg` — vector mark based on the owner-provided shield/flask/check/orbit reference; used by header, footer, favicon.

## Accuracy boundary

- The numeric snapshot (12 test files / 97 tests / 1 internal self-use / 0 independent) is as of 2026-12-20, lab main `40242ac`. It is self-reported local/CI evidence, not an external audit.
- The demo signing key is public (seed in `lab-v0/keys/lab-demo-20261220.seed`). It is a prototype key, not a real identity.
- Re-check those numbers before reusing the page after new commits. `lab-v0/README.md` is the source of truth for behavior.
- The design research is in `docs/LGD-LAB-SITE-DESIGN-BRIEF-20261220.md`.
