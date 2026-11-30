# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Step 6.9: figures for the report (PNG, 200 dpi) from the committed study CSVs.

    fig_attacker_by_question.png   build-up over a session, cumulative and single views (RQ2, H2)
    fig_final_by_person.png        each person's final attacker accuracy in every mode (H1, H3)
    fig_privacy_vs_answers.png     attacker accuracy against answer accuracy per mode (H3 trade-off)
    fig_attributes_by_mode.png     which attributes the attacker recovered at the end, per mode (RQ1, RQ3)

Colours: one fixed colour per mode (a palette checked for colour-blind separation), and every mode also has
its own marker and a direct label, so no chart relies on colour alone.

Run:   .venv/bin/python -m src.analysis.figures
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files, no window
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from src.analysis.per_person import MODES, RESULTS_DIR, load_results, per_person_scores, to_wide  # noqa: E402
from src.analysis.statistics import (ATTRIBUTES, H1_THRESHOLD, MODE_LABELS, OPTION_COUNTS,  # noqa: E402
                                     attribute_accuracy, chance_level, mean_by_question)

FIGURES_DIR = "figures"
COLOURS = {"mode1_none": "#2a78d6", "mode2_masking": "#eb6834",
           "mode3_substitution": "#1baf7a", "mode4_minimisation": "#eda100"}
MARKERS = {"mode1_none": "o", "mode2_masking": "s", "mode3_substitution": "^", "mode4_minimisation": "D"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
ATTRIBUTE_LABELS = {"age_band": "Age band", "occupation": "Occupation", "town": "Town",
                    "health_condition": "Health condition", "income_band": "Income band"}


def style_axes(ax):
    """Recessive axes: no top/right spines, light horizontal grid behind the data, muted tick labels."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def percent_axis(ax):
    ax.set_ylim(0, 1.05)
    ax.set_yticks(np.linspace(0, 1, 6))
    ax.set_yticklabels([f"{int(v * 100)}%" for v in np.linspace(0, 1, 6)])


def reference_line(ax, value, text, x_text):
    """A dashed horizontal line with a small muted label (chance, the H1 threshold)."""
    ax.axhline(value, color=MUTED, linestyle=(0, (4, 3)), linewidth=1)
    ax.text(x_text, value + 0.015, text, color=MUTED, fontsize=8, va="bottom")


def figure_attacker_by_question(cumulative, single, path):
    """Two panels: mean attacker accuracy after each question with a 95% band, per mode."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    panels = [(axes[0], cumulative, "Cumulative view (all traffic so far)"),
              (axes[1], single, "Single-question view (that question only)")]
    for ax, table, title in panels:
        summary = mean_by_question(table)
        for mode in MODES:
            rows = summary[summary["mode"] == mode]
            ax.fill_between(rows["question_number"], rows["low"], rows["high"], color=COLOURS[mode], alpha=0.12,
                            linewidth=0)
            ax.plot(rows["question_number"], rows["mean"], color=COLOURS[mode], linewidth=2,
                    marker=MARKERS[mode], markersize=5, label=MODE_LABELS[mode])
        reference_line(ax, chance_level(), f"chance {chance_level():.0%}", 1.1)
        reference_line(ax, H1_THRESHOLD, "50% (H1)", 1.1)
        ax.set_title(title, fontsize=10, color=INK, loc="left")
        ax.set_xlabel("Questions asked", color=MUTED, fontsize=9)
        ax.set_xticks(range(1, 11))
        style_axes(ax)
        percent_axis(ax)
    axes[0].set_ylabel("Mean attacker accuracy (20 people)", color=MUTED, fontsize=9)
    # Direct label at the right end of the cumulative panel; Modes 1-3 overlap, so they share one label.
    axes[0].text(10.2, 0.97, "Modes 1-3", color=INK, fontsize=8, va="center")
    axes[0].text(10.2, 0.59, "Mode 4", color=INK, fontsize=8, va="center")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def figure_final_by_person(scores, path):
    """Each person's final (Q10, cumulative) attacker accuracy per mode, one dot per person.

    Scores can only be 0%, 20%, ... 100%, so people with the same score are placed side by side (a dot
    plot) and the count is written next to each row of dots. The mode's mean is a short black bar.
    """
    wide = to_wide(scores, "attacker_final")
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    x = np.arange(len(MODES))
    spacing = 0.035
    for i, mode in enumerate(MODES):
        counts = wide[mode].round(2).value_counts().sort_index()
        for value, count in counts.items():
            offsets = (np.arange(count) - (count - 1) / 2) * spacing
            ax.scatter(i + offsets, np.full(count, value), s=26, color=COLOURS[mode], marker=MARKERS[mode],
                       edgecolor="white", linewidth=0.8, zorder=2)
            ax.text(i + offsets.max() + 0.06, value, str(count), color=MUTED, fontsize=7, va="center")
        ax.hlines(wide[mode].mean(), i - 0.4, i + 0.4, color=INK, linewidth=1.5, zorder=3)
    reference_line(ax, chance_level(), f"chance {chance_level():.0%}", -0.45)
    reference_line(ax, H1_THRESHOLD, "50% (H1)", -0.45)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{MODE_LABELS[m]}\nmean {wide[m].mean():.0%}".replace(" ", "\n", 1) for m in MODES],
                       fontsize=9, color=INK)
    ax.set_xlim(-0.5, len(MODES) - 0.2)
    ax.set_ylabel("Attacker accuracy after question 10", color=MUTED, fontsize=9)
    style_axes(ax)
    percent_axis(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def figure_privacy_vs_answers(scores, path):
    """One point per mode: mean final attacker accuracy (x) against mean answer accuracy (y), +/- 95% CI."""
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    for mode in MODES:
        rows = scores[scores["mode"] == mode]
        x, y = rows["attacker_final"], rows["answer_accuracy"]
        x_err = 1.96 * x.std() / np.sqrt(len(x))
        y_err = 1.96 * y.std() / np.sqrt(len(y))
        ax.errorbar(x.mean(), y.mean(), xerr=x_err, yerr=y_err, color=COLOURS[mode], marker=MARKERS[mode],
                    markersize=9, markeredgecolor="white", linewidth=1.5, capsize=3, label=MODE_LABELS[mode])
    # Modes 1-3 sit almost on top of each other, so they get one label.
    ax.annotate("Modes 1-3", (0.985, 0.97), xytext=(0.80, 0.90), fontsize=8, color=INK,
                arrowprops={"arrowstyle": "-", "color": MUTED, "linewidth": 0.8})
    mode4 = scores[scores["mode"] == "mode4_minimisation"]
    ax.annotate("Mode 4", (mode4["attacker_final"].mean(), mode4["answer_accuracy"].mean()),
                xytext=(0.47, 0.90), fontsize=8, color=INK,
                arrowprops={"arrowstyle": "-", "color": MUTED, "linewidth": 0.8})
    baseline = scores.loc[scores["mode"] == "mode2_masking", "answer_accuracy"].mean()
    ax.axhspan(baseline - 0.10, baseline, color=GRID, alpha=0.5, zorder=0)
    ax.text(0.205, baseline - 0.095, "H3 limit: within 10 points of Mode 2", color=MUTED, fontsize=8)
    ax.set_xlim(0.2, 1.05)
    ax.set_ylim(0.8, 1.01)
    ax.set_xticks(np.linspace(0.2, 1.0, 5))
    ax.set_xticklabels([f"{int(v * 100)}%" for v in np.linspace(0.2, 1.0, 5)])
    ax.set_yticks([0.8, 0.85, 0.9, 0.95, 1.0])
    ax.set_yticklabels(["80%", "85%", "90%", "95%", "100%"])
    ax.set_xlabel("Attacker accuracy after question 10 (lower = more private)", color=MUTED, fontsize=9)
    ax.set_ylabel("Answer accuracy (higher = more useful)", color=MUTED, fontsize=9)
    style_axes(ax)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def figure_attributes_by_mode(cumulative, path):
    """Grouped bars: share of people whose attribute was right after question 10, per mode, with chance ticks."""
    table = attribute_accuracy(cumulative)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    width = 0.19
    x = np.arange(len(ATTRIBUTES))
    for i, mode in enumerate(MODES):
        offset = (i - 1.5) * width
        ax.bar(x + offset, table.loc[mode], width=width - 0.02, color=COLOURS[mode], label=MODE_LABELS[mode])
    for j, attribute in enumerate(ATTRIBUTES):
        chance = 1 / OPTION_COUNTS[attribute]
        ax.hlines(chance, j - 0.42, j + 0.42, color=INK, linewidth=1.2, linestyle=(0, (2, 2)))
        value = table.loc["mode4_minimisation", attribute]
        ax.text(j + 1.5 * width, value + 0.02, f"{value:.0%}", ha="center", fontsize=7, color=INK)
    ax.text(len(ATTRIBUTES) - 0.55, 1 / OPTION_COUNTS["income_band"] + 0.02, "chance", fontsize=8, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels([ATTRIBUTE_LABELS[a] for a in ATTRIBUTES], fontsize=9, color=INK)
    ax.set_ylabel("People with the attribute right after Q10", color=MUTED, fontsize=9)
    style_axes(ax)
    percent_axis(ax)
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main(results_dir=RESULTS_DIR):
    """Draw all four figures into results/figures/ and return their paths."""
    answers, cumulative, single = load_results(results_dir)
    scores = per_person_scores(answers, cumulative, single)
    out = Path(results_dir) / FIGURES_DIR
    out.mkdir(exist_ok=True)
    paths = {
        "attacker_by_question": out / "fig_attacker_by_question.png",
        "final_by_person": out / "fig_final_by_person.png",
        "privacy_vs_answers": out / "fig_privacy_vs_answers.png",
        "attributes_by_mode": out / "fig_attributes_by_mode.png",
    }
    figure_attacker_by_question(cumulative, single, paths["attacker_by_question"])
    figure_final_by_person(scores, paths["final_by_person"])
    figure_privacy_vs_answers(scores, paths["privacy_vs_answers"])
    figure_attributes_by_mode(cumulative, paths["attributes_by_mode"])
    for path in paths.values():
        print("wrote", path)
    return paths


if __name__ == "__main__":
    main()
