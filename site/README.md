# LGD Lab public site

Static, dependency-free public preview. Served from this directory by GitHub Pages. **English is the default page language; the “中文” button in the top nav links to the Chinese handover document.**

## Preview locally

From the repository root:

```bash
python -m http.server 8000 --directory site
# open http://127.0.0.1:8000/
```

The precomputed explorer works from `file://`; the local **Verify a receipt** checker loads `sample-receipt.json`, `demo-requirement.json` and `signers.json` with `fetch()`, so serve the site over HTTP(S) (or localhost) for that feature. Chrome/Edge with WebCrypto Ed25519 on a secure context is required for signature verification; otherwise the result is NOT EVALUABLE.

## Files

- `index.html` — the page and all visible copy.
- `styles.css` — visual system, responsive layout, reduced-motion rules.
- `data.js` — precomputed `claim_outcome` scenarios for `LAB-20261219-0001` (ALLOW / NOT EVALUABLE / STALE / REFUSE), generated from `lab-v0/claim_outcome.py`.
- `app.js` — four-outcome explorer, report search/filter, copy buttons, local verifier UI.
- `verify.js` — dependency-free browser port of `lab-v0/claim_outcome.py` + digest/Ed25519 checks via WebCrypto.
- `sample-receipt.json`, `demo-requirement.json`, `signers.json` — static copies for the no-upload verifier (tests assert they match the source files).
- `assets/lgd-lab-logo.png` — the final owner-supplied lockup: shield/flask/orbit mark + LGD Lab + “Open AI Trust Laboratory” + **Test · Verify · Trust**. Used in the header and as `og:image`.
- `assets/logo-mark.svg` — derived vector mark (same shield/flask/check/orbit idea), used in the footer and as favicon.

## Brand line

“Test · Verify · Trust” is an aspirational brand line, not a certification or an independent-review claim. The FAQ says this explicitly; the page always states “not a certification”.

## Accuracy boundary

- The numeric snapshot (13 test files across profiles · 97 snapshot tests passed · previous full-profile baseline 99 across 12 files · 1 internal self-use · 0 independent) is as of 2026-12-20. It is self-reported local/CI evidence, not an external audit.
- The demo signing key is public (seed in `lab-v0/keys/lab-demo-20261220.seed`). It is a prototype key, not a real identity.
- Re-check those numbers before reusing the page after new commits. `lab-v0/README.md` is the source of truth for behavior.
- The design research is in `docs/LGD-LAB-SITE-DESIGN-BRIEF-20261220.md`.
