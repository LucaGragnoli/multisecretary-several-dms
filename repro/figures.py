"""Draws the three figures from the CSV files in results/."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .common import RESULTS, her_offer_prob, read_csv

STYLE = {
    "Non-adaptive": ("#6B7A82", "s", "--"),
    "Budget-Ratio": ("#7B4B94", "v", "-"),
    "Adaptive-Index": ("#2F6B8A", "^", "-"),
    "Adaptive-Index, rate learned": ("#B5470B", "o", "-"),
    "Adaptive-Index, budgets visible": ("#3F7D4E", "D", ":"),
    "Budget-Ratio, re-centred": ("#111111", "P", "-."),
}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 200})


def draw(ax, rows, title):
    for policy, (colour, marker, line) in STYLE.items():
        r = [x for x in rows if x["policy"] == policy]
        if r:
            ax.errorbar([int(x["T"]) for x in r], [float(x["regret"]) for x in r],
                        [1.96 * float(x["se"]) for x in r], color=colour, marker=marker, ls=line,
                        ms=5, lw=1.5, capsize=2, label=policy)
    ax.set(xscale="log", yscale="log", title=title)
    ax.grid(axis="y", lw=0.4, color="#ddd")


def main(quick):
    out = RESULTS / "figures"
    out.mkdir(parents=True, exist_ok=True)

    rows = read_csv(RESULTS / "policies_levels.csv")
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 7.6), sharex=True, sharey=True, layout="constrained")
    for ax, (s, title) in zip(axes.flat, (("a", "a  One decision maker"), ("b", "b  Four, b = 0.38"),
                                          ("c", "c  Four, b = 0.84"), ("d", "d  Four, b = 0.60"))):
        draw(ax, [x for x in rows if x["setting"] == s], title)
    for ax in axes[1]:
        ax.set_xlabel("Candidates T")
    for ax in axes[:, 0]:
        ax.set_ylabel("Regret per decision maker")
    fig.legend(*axes[1, 1].get_legend_handles_labels(), loc="outside lower center", ncols=3)
    fig.savefig(out / "policies_levels.png")
    plt.close(fig)

    rows = read_csv(RESULTS / "policies_uniform.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), sharey=True, layout="constrained")
    for ax, P, b in ((axes[0], 0.5, 0.33), (axes[1], 0.9, 0.82)):
        draw(ax, [x for x in rows if float(x["P"]) == P], f"Two decision makers, b = {b}")
        ax.set_xlabel("Candidates T")
    axes[0].set_ylabel("Regret per decision maker")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2)
    fig.savefig(out / "policies_uniform.png")
    plt.close(fig)

    rows = read_csv(RESULTS / "best_response.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), layout="constrained")
    for ax, case, colour, marker, line, label in (
            (axes[0], "both fill, K/T = 0.375", "#2F6B8A", "o", "-", "Rival fills her budget"),
            (axes[1], "rival fills, K/T = 0.495", "#B5470B", "s", "-", "Rival fills her budget (0.495)"),
            (axes[1], "rival stops early", "#2F6B8A", "o", "--", "Rival stops at 0.472")):
        r = [x for x in rows if x["case"] == case]
        h, rival = [float(x["target"]) for x in r], float(r[0]["rival_target"])
        # line: average paths; points: simulations with 95% intervals
        grid = np.linspace(min(h), max(h), 150)
        ax.plot(grid, [g * (1 - her_offer_prob(g, rival, 2) / 2) for g in grid], color=colour, ls=line, lw=1.5)
        ax.errorbar(h, [float(x["value"]) for x in r], [1.96 * float(x["se"]) for x in r], color=colour,
                    marker=marker, ls="", ms=5, label=label)

    def mark(ax, case, text, at, symbol, size):
        """Mark the point where she hires as many as the rival."""
        x = min((x for x in rows if x["case"] == case),
                key=lambda x: abs(float(x["target"]) - float(x["rival_target"])))
        point = float(x["target"]), float(x["value"])
        ax.plot(*point, symbol, color="black", ms=size, zorder=5)
        ax.annotate(text, point, at, ha="center", arrowprops=dict(arrowstyle="-", lw=0.7))

    mark(axes[0], "both fill, K/T = 0.375", "best: fill\nthe budget", (0.335, 0.292), "*", 13)
    mark(axes[1], "rival stops early", "both stop at 0.472", (0.415, 0.304), "*", 13)
    mark(axes[1], "rival fills, K/T = 0.495", "both fill", (0.492, 0.256), "X", 8)
    axes[0].set(title="K/T = 0.375, b = 0.33", ylabel="Her total ability hired, divided by T", ylim=(0.185, 0.312))
    axes[1].set(title="K/T = 0.495, b = 0.82", ylim=(0.215, 0.315), xlim=(0.275, 0.512))
    for ax in axes:
        ax.set_xlabel("Candidates she hires, share of T")
        ax.grid(axis="y", lw=0.4, color="#ddd")
        ax.set_axisbelow(True)
        ax.legend(loc="lower right")
    fig.savefig(out / "best_response.png")
    plt.close(fig)
