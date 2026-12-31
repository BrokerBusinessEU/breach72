"""Regression tests for the Evidence Auditor fault injection results (docs/AUDITOR_TEST.md)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import auditor_fault_test as ft  # noqa: E402


@pytest.mark.parametrize("claim", ["aware_at", "data_categories", "affected_count", "disclosure", "data_unintelligible"])
def test_changed_value_is_restored_from_source(claim):
    seen, _ = ft.execute("case1_lost_encrypted_laptop", claim, "wrong_value")
    assert seen["status"] == "conflict"
    assert seen["final"] == seen["truth"][ft.KEY[claim]]


def test_missing_evidence_for_awareness_time_does_not_crash():
    seen, decision = ft.execute("case1_lost_encrypted_laptop", "aware_at", "no_evidence")
    assert seen["status"] == "vetoed"
    assert decision[0] == "document_internally"
