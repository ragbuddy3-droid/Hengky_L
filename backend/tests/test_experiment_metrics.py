"""Research-evaluation metrics in scripts/experiment/metrics.py."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "experiment"))

from metrics import rouge_l, rouge_l_multi, summarize, sus_grade, sus_score  # noqa: E402


def test_rouge_l_matches_manual_lcs():
    # LCS = "jelaskan makanan secara mekanik di dalam mulut" (7 tokens); candidate 10 tokens, reference 9
    s = rouge_l("Jelaskan bagaimana makanan dicerna secara mekanik di dalam mulut kita!",
                "Jelaskan proses pencernaan makanan secara mekanik di dalam mulut")
    assert s["precision"] == pytest.approx(7 / 10)
    assert s["recall"] == pytest.approx(7 / 9)
    assert s["f1"] == pytest.approx(2 * 0.7 * (7 / 9) / (0.7 + 7 / 9))


def test_rouge_l_multi_takes_best_reference():
    assert rouge_l_multi("apa itu fotosintesis", ["siapa kamu", "apa itu fotosintesis"])["f1"] == 1.0
    assert rouge_l_multi("apa", [])["f1"] == 0.0


def test_summarize_means_per_group():
    rows = [{"kondisi": "K2", "supported": 1}, {"kondisi": "K2", "supported": 0}, {"kondisi": "K3", "supported": 1}]
    assert summarize(rows, ["kondisi"], ["supported"]) == [
        {"kondisi": "K2", "n": 2, "supported": 0.5},
        {"kondisi": "K3", "n": 1, "supported": 1.0},
    ]


def test_sus_example_from_appendix():
    assert sus_score([4, 2, 5, 1, 4, 2, 5, 2, 4, 2]) == 82.5
    assert sus_grade(82.5) == "A"
    assert sus_grade(50) == "F"
    with pytest.raises(ValueError):
        sus_score([6] * 10)
