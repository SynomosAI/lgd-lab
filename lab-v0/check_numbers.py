"""Check lab-v0/numbers.json against the tree — count of test files and sum of items."""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
n = json.load(open(os.path.join(HERE, "numbers.json"), encoding="utf-8-sig"))
files = sorted(glob.glob(os.path.join(HERE, "test_lab_*.py")))
it = n["items"]
parts = it["snapshot"] + it["runner"] + it["security"] + it["docker"]
errs = []
if len(files) != n["test_files"]:
    errs.append("test_files %d != %d" % (len(files), n["test_files"]))
if parts != it["total"]:
    errs.append("parts %d != total %d" % (parts, it["total"]))
if errs:
    print("NUMBERS MISMATCH:", "; ".join(errs)); sys.exit(1)
print("numbers ok: %d test files, %d items" % (len(files), it["total"]))
