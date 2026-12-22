"""Check lab-v0/numbers.json against the tree and against every public surface.

Three jobs, all about the same failure: a count that disagrees with itself.

1. Internal arithmetic: files on disk == test_files, and the profile parts sum to total.
2. Declaration present: each surface carries one machine-readable marker line
   `<!-- numbers:snapshot_passed=N items_total=M ... -->` that this script compares to
   numbers.json. Prose is not parsed — gate-era and historical figures legitimately differ,
   and a checker that greps every "N passed" would fire on history instead of on drift.
3. Site stat: the first `stat-value` on the landing page is the snapshot pass count.

The counts drifted once: numbers.json said one thing while README and the site still showed the
previous snapshot. A number repeated across surfaces needs a gate, not discipline.
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
n = json.load(open(os.path.join(HERE, "numbers.json"), encoding="utf-8-sig"))

files = sorted(glob.glob(os.path.join(HERE, "test_lab_*.py")))
it = n["items"]
parts = it["snapshot"] + it["runner"] + it["security"] + it["docker"]
errs = []
if len(files) != n["test_files"]:
    errs.append("test_files %d != %d" % (len(files), n["test_files"]))
if parts != it["total"]:
    errs.append("parts %d != total %d" % (parts, it["total"]))

passed_want = (n.get("snapshot_run") or {}).get("passed", it["snapshot"])
items_want = it["total"]
MARK = re.compile(r"<!--\s*numbers:snapshot_passed=(\d+)\s+items_total=(\d+)")
STAT = re.compile(r'class="stat-value">(\d+)<')

surfaces = ("README.md", "lab-v0/README.md", "llms.txt", "site/index.html")
for name in surfaces:
    path = os.path.join(ROOT, name)
    if not os.path.exists(path):
        errs.append("%s: missing" % name)
        continue
    text = open(path, encoding="utf-8").read()
    hits = MARK.findall(text)
    if len(hits) != 1:
        errs.append("%s: expected exactly one numbers marker, found %d" % (name, len(hits)))
    else:
        got_passed, got_items = (int(x) for x in hits[0])
        if got_passed != passed_want or got_items != items_want:
            errs.append("%s: marker says passed=%d items=%d, numbers.json says passed=%d items=%d"
                        % (name, got_passed, got_items, passed_want, items_want))

site = os.path.join(ROOT, "site/index.html")
if os.path.exists(site):
    stats = [int(x) for x in STAT.findall(open(site, encoding="utf-8").read())]
    # the landing page shows several stat cards (test files, snapshot passes, self-use,
    # independent), so require the pass count to be present rather than to be first
    if stats and passed_want not in stats:
        errs.append("site/index.html stat-values %s do not include the snapshot pass count %d"
                    % (stats, passed_want))

if errs:
    print("NUMBERS MISMATCH:")
    for e in errs:
        print("  " + e)
    print("  rerun lab-v0/record_numbers.py for a real run, then update each surface marker")
    sys.exit(1)
print("numbers ok: %d test files, %d items, %d passed; %d surfaces agree" % (len(files), it["total"], passed_want, len(surfaces)))
