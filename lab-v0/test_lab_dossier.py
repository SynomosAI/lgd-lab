"""Tests for Lab Dossier v0. Run: python -m pytest test_lab_dossier.py -q."""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_dossier


def test_orb_dossier_has_sample_external_and_health_sections_separately():
    d = lab_dossier.build("SynomosAI/open-review-bench")
    assert len(d["sample_receipts"]) == 1
    assert d["sample_receipts"][0]["report_id"] == "LAB-20261219-0001"
    assert len(d["external_ledger_rows"]) == 4
    assert d["bench_health"] and d["bench_health"][0]["name"] == "ORB"
    page = lab_dossier.render(d)
    assert "No single score" in page
    assert "no certification" in page.lower()
    assert "not an independent review" in page.lower()
    assert "66/74" in page


def test_saved_orb_dossier_is_present_and_does_not_collapse_sections():
    p = HERE / "dossiers" / "SynomosAI-open-review-bench.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["subject"] == "SynomosAI/open-review-bench"
    assert len(d["sample_receipts"]) == 1
    assert len(d["external_ledger_rows"]) == 4
    # the sample receipt must not appear as an external ledger row
    assert d["sample_receipts"][0]["report_id"] not in json.dumps(d["external_ledger_rows"])


def test_unknown_subject_yields_empty_dossier_not_a_fake_result():
    d = lab_dossier.build("no-such-subject-xyz")
    assert d["sample_receipts"] == [] and d["external_ledger_rows"] == [] and d["bench_health"] == []
