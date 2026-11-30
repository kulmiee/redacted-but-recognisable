# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Tests for src/analysis/statistics.py (project plan step 6.5-6.8). Run just these with:

    .venv/bin/pytest tests/test_statistics.py -v

Group 1 checks each building block on small numbers you can verify by hand or against a textbook.
Group 2 runs the whole analysis on the committed study CSVs (free: no cloud call, no logs needed).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.analysis.per_person import MODES
from src.analysis.statistics import (attribute_accuracy, bootstrap_mean_ci, chance_level, friedman, holm_adjust,
                                     page_trend, pairwise_wilcoxon, rank_biserial, run_all, summary_markdown,
                                     wilcoxon_paired)

# ---------- Group 1: building blocks ----------


def test_chance_level_matches_the_dataset_design():
    # 1/6, 1/8, 1/8, 1/6, 1/5 -> 15.7% (docs/dataset_design.md)
    assert chance_level() == pytest.approx(0.1567, abs=1e-4)


def test_holm_adjust_textbook_example():
    # Sorted p 0.01, 0.02, 0.03, 0.04 -> x4, x3, x2, x1 = 0.04, 0.06, 0.06 (running max), 0.06 (running max)
    assert holm_adjust([0.03, 0.01, 0.04, 0.02]) == pytest.approx([0.06, 0.04, 0.06, 0.06])


def test_holm_adjust_caps_at_one():
    assert holm_adjust([0.5, 0.6]) == pytest.approx([1.0, 1.0])


def test_rank_biserial_all_positive_all_negative_and_zero():
    assert rank_biserial([0.2, 0.4, 0.1]) == 1.0
    assert rank_biserial([-0.2, -0.4]) == -1.0
    assert rank_biserial([0, 0, 0]) == 0.0


def test_rank_biserial_mixed_signs():
    # |d| ranks: 0.1 -> 1, 0.2 -> 2, 0.3 -> 3. Positive ranks 3 + 1 = 4, negative 2 -> (4 - 2) / 6
    assert rank_biserial([0.3, -0.2, 0.1, 0.0]) == pytest.approx(2 / 6)


def test_wilcoxon_paired_handles_all_zero_differences():
    result = wilcoxon_paired([0.5, 0.5, 1.0], [0.5, 0.5, 1.0])
    assert result["p"] == 1.0 and result["n_nonzero"] == 0


def test_wilcoxon_paired_detects_a_consistent_difference():
    first = np.linspace(0.6, 1.0, 12)
    result = wilcoxon_paired(first, first - 0.3)
    assert result["p"] < 0.01
    assert result["mean_difference"] == pytest.approx(0.3)
    assert result["rank_biserial_r"] == 1.0


def test_bootstrap_interval_is_repeatable_and_contains_the_mean():
    values = [0.0, 0.1, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0, 0.1, 0.0]
    first = bootstrap_mean_ci(values)
    assert first == bootstrap_mean_ci(values)          # seeded
    assert first[0] <= np.mean(values) <= first[1]


def test_friedman_finds_a_mode_that_is_always_lowest():
    rng = np.random.default_rng(0)
    base = rng.uniform(0.6, 1.0, size=15)
    wide = pd.DataFrame({"a": base, "b": base + 0.01, "c": base - 0.02, "d": base - 0.5})
    result = friedman(wide)
    assert result["p"] < 0.001 and result["df"] == 3
    assert 0 <= result["kendall_w"] <= 1


def test_pairwise_wilcoxon_returns_six_holm_adjusted_pairs():
    rng = np.random.default_rng(1)
    wide = pd.DataFrame(rng.uniform(0, 1, size=(20, 4)), columns=MODES)
    rows = pairwise_wilcoxon(wide)
    assert len(rows) == 6
    assert all(row["p_holm"] >= row["p"] for row in rows)


def test_page_trend_detects_a_rise_and_not_a_fall():
    rising = pd.DataFrame([[0.2, 0.4, 0.6, 0.8, 1.0]] * 10) + np.random.default_rng(2).normal(0, 0.05, (10, 5))
    assert page_trend(rising)["p"] < 0.001
    assert page_trend(rising.iloc[:, ::-1])["p"] > 0.5


def test_attribute_accuracy_uses_the_last_question_only():
    rows = []
    for mode in MODES:
        for number, correct in [(1, False), (2, True)]:
            row = {"mode": mode, "question_number": number}
            row.update({f"correct_{a}": correct for a in
                        ["age_band", "occupation", "town", "health_condition", "income_band"]})
            rows.append(row)
    table = attribute_accuracy(pd.DataFrame(rows))
    assert list(table.index) == MODES
    assert (table == 1.0).all().all()


# ---------- Group 2: the real study CSVs ----------

needs_results = pytest.mark.skipif(not Path("results/study_answers.csv").exists(), reason="study CSVs not present")


@pytest.fixture(scope="module")
def results():
    return run_all(Path("results"), log_dir=None)


@needs_results
def test_run_all_covers_every_test(results):
    assert results["n_people"] == 20
    assert set(results["friedman"]) == {"attacker_final", "attacker_mean_cumulative", "attacker_mean_single",
                                        "answer_accuracy"}
    assert all(len(rows) == 6 for rows in results["pairwise_wilcoxon"].values())
    assert set(results["trend_cumulative"]) == set(MODES)
    assert results["traffic"] is None                     # no log_dir given


@needs_results
def test_known_study_means(results):
    # Regression check against the per-person table (step 6.4).
    assert results["means_by_mode"]["mode1_none"]["attacker_final"] == pytest.approx(0.99)
    assert results["means_by_mode"]["mode4_minimisation"]["attacker_final"] == pytest.approx(0.59)
    assert results["means_by_mode"]["mode4_minimisation"]["answer_accuracy"] == pytest.approx(0.945)


@needs_results
def test_summary_markdown_names_every_hypothesis(results):
    text = summary_markdown(results)
    assert "H1 supported" in text and "H2 supported" in text and "H3 supported" in text
