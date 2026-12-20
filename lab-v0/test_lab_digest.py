"""Tests for the manual one-page Lab Digest."""
from __future__ import annotations
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_digest


def test_digest_shows_pending_and_answered_requests_separately():
    d = lab_digest.build()
    assert d["requests"]["total"] == 4
    assert d["requests"]["answered"] == 1
    assert d["requests"]["pending"] == ["REQ-20261219-0001", "REQ-20261220-0005", "REQ-20261221-0001"]


def test_digest_carries_latest_orb_health_and_human_gates():
    d = lab_digest.build()
    assert d["latest_orb_health"]["tested_commit"].startswith("a64b1f4")
    assert "4 FAIL" in d["latest_orb_health"]["result"]
    assert any("human" in x for x in d["human_gates"])
    page = lab_digest.render(d)
    assert "Manual digest only" in page
    assert "no scheduler" in page.lower()
