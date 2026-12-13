# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib==3.10.8"]
# ///
"""Draw the discovery curves, Astra ablations, and cross-run overlap."""

from itertools import product
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from summarize import BLOCKS, BUDGETS, MODELS, ROOT, SEEDS, load_results, read_table

STYLES = {
    "feedback": ("Feedback-guided fuzzing", "#006B63", "-", "o"),
    "random": ("Random testing", "#AF4F10", (0, (5, 2)), "s"),
    "static_only": ("Static ranking", "#4D5C81", (0, (1.6, 1.5)), "^"),
}
ABLATION_LABELS = {
    "feedback": "Full feedback",
    "without_mechanism_feedback": "Without similar-change feedback",
    "without_api_relation_feedback": "Without API-relation feedback",
    "without_local_feedback": "Without same-pair feedback",
    "without_resolvability": "Without verdict weighting",
}
INK = "#162C42"
MUTED = "#44596F"
GRID = "#DCE4EC"


def plot_discovery_curves(curves):
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.25), dpi=160, sharey=True)
    fig.subplots_adjust(left=0.072, right=0.98, top=0.73, bottom=0.18, wspace=0.18)
    ink = "#162C42"
    for ax, (model, name) in zip(axes, MODELS.items()):
        ax.set_title(name, loc="left", fontsize=13, color=ink, weight="bold", pad=10)
        ax.set(xlim=(0, 980), ylim=(0, 180), xticks=range(0, 801, 200),
               yticks=range(0, 161, 40))
        ax.spines[:].set_visible(False)
        ax.spines["bottom"].set_visible(True)
        ax.spines["bottom"].set_bounds(0, 800)
        ax.spines["bottom"].set_color("#AAB9C6")
        ax.tick_params(length=0, pad=8, labelsize=10, colors="#44596F")
        ax.hlines(range(40, 161, 40), 0, 800, colors="#DCE4EC", lw=0.85)
        for arm, (label, color, style, marker) in STYLES.items():
            values = [mean(curves[model, seed, b][arm] for seed in SEEDS) for b in BUDGETS]
            ax.plot([0, *BUDGETS], [0, *values], label=label, color=color, ls=style,
                    marker=marker, ms=5.5, markevery=[4, 8, 12, 16], lw=2.4)
            dy = {"feedback": 0, "random": 4, "static_only": -4}[arm]
            ax.annotate(f"{values[-1]:.1f}", (800, values[-1]), xytext=(7, dy),
                        textcoords="offset points", color=color, weight="bold",
                        va="center", fontsize=11)
    axes[0].set_ylabel("Mean distinct findings", labelpad=9, color=ink)
    fig.supxlabel("Test-pair budget per run", y=0.035, fontsize=11, color=ink)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", frameon=False,
               ncol=3, handlelength=3.1, labelcolor=ink, fontsize=12, columnspacing=2.6,
               bbox_to_anchor=(0.5, 0.995))
    save_figure(fig, "comparison.png")


def save_figure(fig, name):
    output = ROOT / "figures" / name
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, facecolor="white")
    plt.close(fig)
    print(f"Wrote {output.relative_to(ROOT)}")


def plot_astra_ablations(ends):
    variants = tuple(ABLATION_LABELS)[1:]
    ablations = read_table("astra-ablations.csv", ("seed", "strategy"),
                           product(SEEDS, variants))
    if any(row["budget"] != BUDGETS[-1] or row["unresolved_actions"] > row["budget"]
           for row in ablations.values()):
        raise ValueError("Inconsistent Astra ablation budget")

    full = [ends["gpt-6.2-astra", seed, "feedback"] for seed in SEEDS]
    groups = [full] + [[ablations[seed, arm] for seed in SEEDS] for arm in variants]
    findings = [mean(row["findings"] for row in group) for group in groups]
    unresolved = [
        100 * sum(row["unresolved_actions"] for row in group)
        / sum(row["budget"] for row in group)
        for group in groups
    ]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), dpi=160, sharey=True)
    fig.subplots_adjust(left=0.29, right=0.965, top=0.75, bottom=0.13, wspace=0.27)
    fig.text(0.035, 0.93, "Astra ablations", fontsize=17, weight="bold", color=INK)
    fig.text(0.035, 0.86, "Three seeds · 800 test pairs per run", color=MUTED)

    positions = range(len(groups))
    for ax, values, title, standout, limit, ticks in (
        (axes[0], findings, "Mean findings per run", "without_mechanism_feedback", 195, range(0, 181, 40)),
        (axes[1], unresolved, "Share unresolved", "without_resolvability", 54, range(0, 51, 10)),
    ):
        colors = [
            STYLES["feedback"][1] if arm == "feedback"
            else STYLES["random"][1] if arm == standout
            else "#94A7B7"
            for arm in ABLATION_LABELS
        ]
        ax.set_title(title, loc="left", color=INK, fontsize=12, weight="bold")
        ax.set(xlim=(0, limit), xticks=ticks, yticks=positions,
               yticklabels=ABLATION_LABELS.values())
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=8, labelsize=10, colors=MUTED)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRID, linewidth=0.85)
        ax.barh(positions, values, color=colors, height=0.52)
        for y, value in zip(positions, values):
            suffix = "%" if ax is axes[1] else ""
            ax.annotate(f"{value:.1f}{suffix}", (value, y), xytext=(5, 0),
                        textcoords="offset points", va="center", color=INK, weight="bold")

    axes[0].invert_yaxis()
    axes[1].tick_params(labelleft=False)
    axes[1].xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    save_figure(fig, "astra-ablations.png")


def plot_cross_run_overlap(pooled):
    overlap = read_table("overlap.csv", ("strategy", "runs_per_item"),
                         product(STYLES, range(1, len(BLOCKS) + 1)))
    once = [overlap[arm, 1]["findings"] for arm in STYLES]
    total = [pooled[arm, "findings"] for arm in STYLES]
    repeated = [all_runs - one_run for all_runs, one_run in zip(total, once)]

    fig, ax = plt.subplots(figsize=(10.6, 3.4), dpi=160)
    fig.subplots_adjust(left=0.23, right=0.965, top=0.69, bottom=0.22)
    fig.text(0.035, 0.92, "How often findings recur", fontsize=17, weight="bold", color=INK)
    positions = range(len(STYLES))
    ax.barh(positions, once, color="#AFDAD5", height=0.52, label="Found in one run")
    ax.barh(positions, repeated, left=once, color=STYLES["feedback"][1],
            height=0.52, label="Found in multiple runs")
    for y, one, repeat, all_runs in zip(positions, once, repeated, total):
        ax.text(one / 2, y, str(one), ha="center", va="center", color=INK, weight="bold")
        ax.text(one + repeat / 2, y, str(repeat), ha="center", va="center",
                color="white", weight="bold")
        ax.annotate(f"{all_runs} total", (all_runs, y), xytext=(6, 0),
                    textcoords="offset points", va="center", color=INK, weight="bold")

    ax.set(xlim=(0, 570), xticks=range(0, 501, 100), yticks=positions,
           yticklabels=[style[0] for style in STYLES.values()])
    ax.set_xlabel("Distinct findings across nine runs per strategy", color=MUTED, labelpad=9)
    ax.invert_yaxis()
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8, colors=MUTED)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=GRID, linewidth=0.85)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", ncol=2,
               bbox_to_anchor=(0.028, 0.865), frameon=False, labelcolor=INK)
    save_figure(fig, "cross-run-overlap.png")


def main():
    ends, curves, pooled = load_results()
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    plot_discovery_curves(curves)
    plot_astra_ablations(ends)
    plot_cross_run_overlap(pooled)


if __name__ == "__main__":
    main()
