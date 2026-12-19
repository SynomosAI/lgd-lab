Follow-up: I tried the other likely missing step, `python pins_fetch.py --fetch`. It downloaded 5 texts and `pinned theory texts` now passes.

On the same Windows checkout / same d6a2e9a, `acceptance.py --out-dir ...` is now **70 PASS, 4 FAIL, 0 NOT_APPLICABLE / 74**, exit 1, tree_dirty=false. The four FAIL names are unchanged:

1. `the bench finds its own contradictions`
2. `two machines agree, or someone says why`
3. `a claim of being better must run`
4. `the order the derived files are rendered in is written down, not remembered`

JSON: https://gist.github.com/zhaoxinghua09-cell/675e629e52800762af13365ee0d331f7

So the N/A was just the missing `_remote/`; the four failures remain on main here. I did not run `--ci` separately.

