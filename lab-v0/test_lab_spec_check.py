"""Tests for Lab Test Spec v0 validation/registration (still proposed, not executable)."""
from __future__ import annotations
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import lab_spec_check


def _spec():
    return json.loads((HERE / "lab-spec-example.json").read_text(encoding="utf-8"))


def test_example_spec_is_valid():
    assert lab_spec_check.validate_spec(_spec()) == []


def test_register_writes_a_proposed_spec_without_touching_the_catalog(tmp_path):
    catalog_before = (HERE / "lab-catalog.json").read_text(encoding="utf-8")
    p = lab_spec_check.register(HERE / "lab-spec-example.json", dest=tmp_path)
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["status"] == "proposed" and d["example_only"] is True
    assert (HERE / "lab-catalog.json").read_text(encoding="utf-8") == catalog_before


def test_missing_oracle_is_rejected():
    s = _spec(); s.pop("oracle")
    assert any("oracle" in e for e in lab_spec_check.validate_spec(s))


def test_command_like_fields_are_rejected(tmp_path):
    s = _spec(); s["cmd"] = "rm -rf /"
    errs = lab_spec_check.validate_spec(s)
    assert any("cmd" in e for e in errs)
    p = tmp_path / "spec-with-cmd.json"
    p.write_text(json.dumps(s), encoding="utf-8")
    with pytest.raises(ValueError):
        lab_spec_check.register(p, dest=tmp_path / "specs")
