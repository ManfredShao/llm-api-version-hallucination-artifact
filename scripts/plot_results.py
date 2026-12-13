# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib==3.10.8"]
# ///
"""Plot mean cumulative findings across the three seeds for each model."""

from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from summarize import BUDGETS, MODELS, ROOT, SEEDS, load_results

STYLES = {
    "feedback": ("Feedback-guided fuzzing", "#006B63", "-", "o"),
    "random": ("Random testing", "#AF4F10", (0, (5, 2)), "s"),
    "static_only": ("Static ranking", "#4D5C81", (0, (1.6, 1.5)), "^"),
}


def main():
    _, curves, _ = load_results()
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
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
    output = ROOT / "figures/comparison.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, facecolor="white")
    plt.close(fig)
    print(f"Wrote {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
