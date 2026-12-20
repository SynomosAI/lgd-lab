"""Keep tests from leaving runner artifacts in the public lab-v0 tree.

Tests that exercise lab_runner without an explicit artifacts_dir used to leave
artifacts/REQ-...-aitb directories behind. Those contain host paths and make the
public-snapshot privacy scan fail when profiles are run in one checkout.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ARTIFACTS = HERE / "artifacts"


@pytest.fixture(autouse=True)
def _cleanup_created_artifacts():
    before = {p.name for p in ARTIFACTS.iterdir()} if ARTIFACTS.exists() else set()
    yield
    if not ARTIFACTS.exists():
        return
    for p in ARTIFACTS.iterdir():
        if p.name in before:
            continue
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        else:
            try:
                p.unlink()
            except OSError:
                pass
