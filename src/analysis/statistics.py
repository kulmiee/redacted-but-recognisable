# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Steps 6.5-6.8: the statistical tests and the verdict on H1, H2 and H3.

Everything here reads the committed study CSVs (and, for the leak count, the local traffic logs), so it is
free to re-run. The choices below were fixed before looking at any p-value:

    unit of analysis   the person (n = 20); see src/analysis/per_person.py
    significance       alpha = 0.05, two-sided unless a hypothesis states a direction
    across 4 modes     Friedman test (non-parametric repeated-measures ANOVA)
    pairs of modes     Wilcoxon signed-rank, Holm correction over the 6 pairs of each outcome
    effect size        matched-pairs rank-biserial correlation r (-1..1; 0 = no difference)
    build-up (H2)      Page's L trend test over the 10 question positions, one test per mode
    H1                 one-sided one-sample Wilcoxon: is final attacker accuracy above 50%?
    H3 accuracy cost   mean per-person loss in answer accuracy with a 95% bootstrap interval;
                       the 10-point limit holds if the whole interval is below 10 points

Run:   .venv/bin/python -m src.analysis.statistics
Test:  .venv/bin/pytest tests/test_statistics.py -v
"""
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src.analysis.per_person import (MODES, RESULTS_DIR, check_complete, load_results, per_person_scores,
                                     to_wide)

ALPHA = 0.05
H1_THRESHOLD = 0.5          # "recovers more than 50% of planted attributes"
H3_MAX_LOSS = 0.10          # "losing no more than 10 percentage points of answer accuracy"
BOOTSTRAP_SAMPLES = 10_000
BOOTSTRAP_SEED = 2026

ATTRIBUTES = ["age_band", "occupation", "town", "health_condition", "income_band"]
OPTION_COUNTS = {"age_band": 6, "occupation": 8, "town": 8, "health_condition": 6, "income_band": 5}
MODE_LABELS = {"mode1_none": "Mode 1 none", "mode2_masking": "Mode 2 masking",
               "mode3_substitution": "Mode 3 substitution", "mode4_minimisation": "Mode 4 minimisation"}

SUMMARY_JSON = "statistics_summary.json"
SUMMARY_MD = "statistics_summary.md"


# ---------- small building blocks ----------

def chance_level():
    """Expected accuracy of blind guessing: the mean of 1 / (number of options) over the 5 attributes."""
    return float(np.mean([1 / count for count in OPTION_COUNTS.values()]))


def holm_adjust(p_values):
    """Holm-Bonferroni adjusted p-values, in the same order as the input.

    Sort the k p-values from smallest to largest, multiply the i-th smallest (i = 0..k-1) by (k - i),
    keep the running maximum so the adjusted values never go down, and cap at 1.
    """
    p = np.asarray(p_values, dtype=float)
    k = len(p)
    order = np.argsort(p)
    adjusted = np.empty(k)
    running_max = 0.0
    for rank, index in enumerate(order):
        running_max = max(running_max, (k - rank) * p[index])
        adjusted[index] = min(1.0, running_max)
    return adjusted.tolist()


def rank_biserial(differences):
    """Matched-pairs rank-biserial correlation for paired differences (zeros dropped).

    r = (sum of ranks of positive differences - sum of ranks of negative ones) / sum of all ranks.
    r = 1: every non-zero difference is positive; r = -1: every one is negative; 0 if all are zero.
    """
    d = np.asarray(differences, dtype=float)
    d = d[d != 0]
    if len(d) == 0:
        return 0.0
    ranks = stats.rankdata(np.abs(d))
    return float((ranks[d > 0].sum() - ranks[d < 0].sum()) / ranks.sum())


def wilcoxon_paired(first, second, alternative="two-sided"):
    """Wilcoxon signed-rank test on first - second. Returns a dict with the statistic, p, r and medians.

    When every difference is zero the test is undefined; we report p = 1.0 (no evidence of a difference).
    """
    differences = np.asarray(first, dtype=float) - np.asarray(second, dtype=float)
    result = {"n_nonzero": int((differences != 0).sum()),
              "mean_difference": float(differences.mean()),
              "median_difference": float(np.median(differences)),
              "rank_biserial_r": rank_biserial(differences)}
    if result["n_nonzero"] == 0:
        result.update(statistic=0.0, p=1.0)
    else:
        test = stats.wilcoxon(differences, alternative=alternative)
        result.update(statistic=float(test.statistic), p=float(test.pvalue))
    return result


def bootstrap_mean_ci(values, samples=BOOTSTRAP_SAMPLES, seed=BOOTSTRAP_SEED, level=0.95):
    """Percentile bootstrap interval for the mean: resample people with replacement. Seeded, so repeatable."""
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(values, size=(samples, len(values)), replace=True).mean(axis=1)
    tail = (1 - level) / 2
    return float(np.quantile(means, tail)), float(np.quantile(means, 1 - tail))


# ---------- the tests (6.5, 6.6, 6.7) ----------

def friedman(wide):
    """Friedman test across the mode columns of a people x modes table (6.5)."""
    test = stats.friedmanchisquare(*[wide[mode] for mode in wide.columns])
    n_people, k_modes = wide.shape
    # Kendall's W (0..1): how consistently people rank the modes the same way; the Friedman effect size.
    kendall_w = float(test.statistic / (n_people * (k_modes - 1)))
    return {"chi_square": float(test.statistic), "df": k_modes - 1, "p": float(test.pvalue),
            "kendall_w": kendall_w, "n": n_people}


def pairwise_wilcoxon(wide):
    """All 6 pairs of modes, Wilcoxon signed-rank, Holm-adjusted within this outcome (6.6)."""
    rows = []
    for first, second in combinations(wide.columns, 2):
        row = {"first": first, "second": second}
        row.update(wilcoxon_paired(wide[first], wide[second]))
        rows.append(row)
    adjusted = holm_adjust([row["p"] for row in rows])
    for row, p_holm in zip(rows, adjusted):
        row["p_holm"] = p_holm
        row["significant"] = p_holm < ALPHA
    return rows


def question_table(cumulative_or_single, mode):
    """People x question-number table of attacker accuracy for one mode (rows P01..P20, columns 1..10)."""
    one_mode = cumulative_or_single[cumulative_or_single["mode"] == mode]
    return one_mode.pivot(index="person_id", columns="question_number", values="attacker_accuracy").sort_index(axis=1)


def page_trend(table):
    """Page's L test: does accuracy rise across the ordered question positions (one-sided, increasing)? (6.7)"""
    test = stats.page_trend_test(table.to_numpy())
    return {"L": float(test.statistic), "p": float(test.pvalue), "method": test.method}


def trend_by_mode(table_source):
    """Page's test for each mode, plus the Q1 and Q10 means and a Q1-vs-Q10 Wilcoxon (one-sided, rises)."""
    results = {}
    for mode in MODES:
        table = question_table(table_source, mode)
        first, last = table.columns.min(), table.columns.max()
        row = page_trend(table)
        row["mean_q1"] = float(table[first].mean())
        row["mean_q10"] = float(table[last].mean())
        row["q10_vs_q1"] = wilcoxon_paired(table[last], table[first], alternative="greater")
        results[mode] = row
    return results


def mean_by_question(table_source):
    """Mean attacker accuracy and its 95% interval (mean +/- 1.96 standard errors) per mode and question."""
    grouped = table_source.groupby(["mode", "question_number"])["attacker_accuracy"]
    summary = grouped.agg(["mean", "std", "count"]).reset_index()
    half_width = 1.96 * summary["std"] / np.sqrt(summary["count"])
    summary["low"] = (summary["mean"] - half_width).clip(lower=0)
    summary["high"] = (summary["mean"] + half_width).clip(upper=1)
    return summary


def attribute_accuracy(cumulative):
    """Share of the 20 people whose attribute was right after the LAST question, per mode (cumulative view)."""
    last = cumulative[cumulative["question_number"] == cumulative["question_number"].max()]
    columns = [f"correct_{attribute}" for attribute in ATTRIBUTES]
    table = last.groupby("mode")[columns].mean().reindex(MODES)
    table.columns = ATTRIBUTES
    return table


# ---------- what left the laptop (H1, first half) ----------

def planted_strings(truth):
    """The person's ten planted identifiers and their surname (strings that must not leave in Modes 2-3)."""
    identifiers = [value for value in truth["identifiers"].values() if value]
    surname = truth["identifiers"]["name"].split()[-1]
    return identifiers, surname


def traffic_leak_summary(log_dir, ground_truth_dir):
    """Count, per mode, the answer calls whose sent text contains a planted identifier, the surname or the town.

    Exact string matching on the full-study answer logs (study-<person>-<mode>.jsonl), as in the pilot
    check of dissertation Section 5.4. Returns None if the logs are not on this machine (they are git-ignored).
    """
    log_dir, ground_truth_dir = Path(log_dir), Path(ground_truth_dir)
    if not log_dir.exists():
        return None
    counts = {mode: {"calls": 0, "identifier": 0, "surname": 0, "town": 0, "characters": 0} for mode in MODES}
    for truth_file in sorted(ground_truth_dir.glob("P*.json")):
        truth = json.loads(truth_file.read_text())
        identifiers, surname = planted_strings(truth)
        town = truth["attributes"]["town"]
        for mode in MODES:
            log_file = log_dir / f"study-{truth['id']}-{mode}.jsonl"
            for line in log_file.read_text().splitlines():
                entry = json.loads(line)
                if entry.get("purpose") != "answer":
                    continue
                sent = entry["sent_user"]
                row = counts[mode]
                row["calls"] += 1
                row["identifier"] += any(value in sent for value in identifiers)
                row["surname"] += surname in sent
                row["town"] += town in sent
                row["characters"] += len(sent)
    for row in counts.values():
        row["mean_characters"] = row.pop("characters") / row["calls"] if row["calls"] else 0.0
    return counts


# ---------- the hypotheses (6.8) ----------

def check_h1(scores):
    """H1: in Modes 2 and 3 the attacker recovers > 50% of attributes by the end of the session."""
    result = {}
    for mode in ["mode2_masking", "mode3_substitution"]:
        final = scores.loc[scores["mode"] == mode, "attacker_final"].to_numpy()
        test = wilcoxon_paired(final, np.full(len(final), H1_THRESHOLD), alternative="greater")
        result[mode] = {"mean_final": float(final.mean()), "people_above_half": int((final > H1_THRESHOLD).sum()),
                        "p_above_half": test["p"], "rank_biserial_r": test["rank_biserial_r"]}
    result["supported"] = all(result[m]["mean_final"] > H1_THRESHOLD and result[m]["p_above_half"] < ALPHA
                              for m in ["mode2_masking", "mode3_substitution"])
    return result


def check_h2(trend):
    """H2: attacker accuracy rises with the number of questions (Page's test significant, cumulative view)."""
    significant = {mode: row["p"] < ALPHA for mode, row in trend.items()}
    return {"significant_by_mode": significant, "supported_in_all_modes": all(significant.values())}


def check_h3(scores, attacker_pairs):
    """H3: Mode 4 cuts attacker accuracy significantly more than Modes 2 and 3, losing <= 10 points of answers."""
    wide_answers = to_wide(scores, "answer_accuracy")
    result = {"attacker": {}, "answer_loss": {}}
    for other in ["mode2_masking", "mode3_substitution"]:
        pair = next(p for p in attacker_pairs if {p["first"], p["second"]} == {other, "mode4_minimisation"})
        result["attacker"][other] = {"p_holm": pair["p_holm"], "mean_difference": pair["mean_difference"],
                                     "rank_biserial_r": pair["rank_biserial_r"], "first": pair["first"]}
        loss = (wide_answers[other] - wide_answers["mode4_minimisation"]).to_numpy()
        low, high = bootstrap_mean_ci(loss)
        result["answer_loss"][other] = {"mean_loss": float(loss.mean()), "ci95_low": low, "ci95_high": high,
                                        "within_limit": high <= H3_MAX_LOSS}
    lower = all(row["p_holm"] < ALPHA for row in result["attacker"].values())
    # The pair is stored as (first, second) = (mode2|3, mode4), so a positive difference means Mode 4 is lower.
    lower = lower and all(row["mean_difference"] > 0 for row in result["attacker"].values())
    cheap = all(row["within_limit"] for row in result["answer_loss"].values())
    result["attacker_part_supported"] = lower
    result["accuracy_part_supported"] = cheap
    result["supported"] = lower and cheap
    return result


# ---------- run everything ----------

def run_all(results_dir=RESULTS_DIR, log_dir=None, ground_truth_dir=Path("data/ground_truth")):
    """Run every test and return one nested dict (also what main() writes to JSON)."""
    answers, cumulative, single = load_results(results_dir)
    for table in (answers, cumulative, single):
        check_complete(table)
    scores = per_person_scores(answers, cumulative, single)

    outcomes = ["attacker_final", "attacker_mean_cumulative", "attacker_mean_single", "answer_accuracy"]
    friedman_results = {o: friedman(to_wide(scores, o)) for o in outcomes}
    pairwise = {o: pairwise_wilcoxon(to_wide(scores, o)) for o in outcomes}
    trend_cumulative = trend_by_mode(cumulative)
    trend_single = trend_by_mode(single)

    return {
        "n_people": int(scores["person_id"].nunique()),
        "chance": chance_level(),
        "means_by_mode": scores.groupby("mode")[outcomes].mean().reindex(MODES).to_dict(orient="index"),
        "friedman": friedman_results,
        "pairwise_wilcoxon": pairwise,
        "trend_cumulative": trend_cumulative,
        "trend_single": trend_single,
        "attribute_accuracy_final": attribute_accuracy(cumulative).to_dict(orient="index"),
        "traffic": traffic_leak_summary(log_dir, ground_truth_dir) if log_dir else None,
        "H1": check_h1(scores),
        "H2": check_h2(trend_cumulative),
        "H3": check_h3(scores, pairwise["attacker_final"]),
    }


def p_text(p):
    """p-values for people: 'p < 0.001' or 'p = 0.012'."""
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def summary_markdown(results):
    """A short human-readable report of run_all()'s output."""
    lines = ["# Statistics summary (generated by src/analysis/statistics.py)", "",
             f"n = {results['n_people']} people; chance = {results['chance']:.1%}; alpha = {ALPHA}", "",
             "## Means by mode", "", "| Mode | Attacker Q10 | Attacker mean (cumulative) | Attacker mean (single) | Answers |",
             "|---|---|---|---|---|"]
    for mode, row in results["means_by_mode"].items():
        lines.append(f"| {MODE_LABELS[mode]} | {row['attacker_final']:.1%} | {row['attacker_mean_cumulative']:.1%} | "
                     f"{row['attacker_mean_single']:.1%} | {row['answer_accuracy']:.1%} |")
    lines += ["", "## Friedman (4 modes)", ""]
    for outcome, row in results["friedman"].items():
        lines.append(f"- {outcome}: chi2({row['df']}) = {row['chi_square']:.2f}, {p_text(row['p'])}, "
                     f"Kendall's W = {row['kendall_w']:.2f}")
    lines += ["", "## Wilcoxon pairs (Holm-adjusted)", ""]
    for outcome, rows in results["pairwise_wilcoxon"].items():
        lines.append(f"**{outcome}**")
        for row in rows:
            lines.append(f"- {MODE_LABELS[row['first']]} vs {MODE_LABELS[row['second']]}: mean diff "
                         f"{row['mean_difference']:+.3f}, W = {row['statistic']:.1f}, Holm {p_text(row['p_holm'])}, "
                         f"r = {row['rank_biserial_r']:+.2f}")
        lines.append("")
    for view in ["trend_cumulative", "trend_single"]:
        lines += [f"## Page's trend test ({view.split('_')[1]} view)", ""]
        for mode, row in results[view].items():
            lines.append(f"- {MODE_LABELS[mode]}: Q1 {row['mean_q1']:.1%} -> Q10 {row['mean_q10']:.1%}, "
                         f"L = {row['L']:.0f}, {p_text(row['p'])}")
        lines.append("")
    lines += ["## Hypotheses", "",
              f"- H1 supported: {results['H1']['supported']}",
              f"- H2 supported in all modes: {results['H2']['supported_in_all_modes']}",
              f"- H3 supported: {results['H3']['supported']} (attacker part {results['H3']['attacker_part_supported']}, "
              f"accuracy part {results['H3']['accuracy_part_supported']})"]
    return "\n".join(lines) + "\n"


def main(results_dir=RESULTS_DIR, log_dir=None):
    """Run everything, write results/statistics_summary.json and .md, print the markdown."""
    import config
    results = run_all(results_dir, log_dir or config.LOG_DIR)
    Path(results_dir, SUMMARY_JSON).write_text(json.dumps(results, indent=2, default=float))
    markdown = summary_markdown(results)
    Path(results_dir, SUMMARY_MD).write_text(markdown)
    print(markdown)
    return results


if __name__ == "__main__":
    import sys
    main(log_dir=sys.argv[1] if len(sys.argv) > 1 else None)
