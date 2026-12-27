"""Draws the three figures from the CSV files in results/."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .common import RESULTS, read_csv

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

    if quick:
        return  # the quick run has too few points for the third figure
    rows = read_csv(RESULTS / "best_response.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), layout="constrained")
    for ax, case, colour, marker in ((axes[0], "both fill, K/T = 0.375", "#2F6B8A", "o"),
                                     (axes[1], "rival fills, K/T = 0.495", "#B5470B", "s"),
                                     (axes[1], "rival stops early", "#2F6B8A", "o")):
        r = [x for x in rows if x["case"] == case]
        h = [float(x["target"]) for x in r]
        label = "rival stops at 0.472" if case == "rival stops early" else "rival fills the budget"
        ax.plot(h, [float(x["average_path"]) for x in r], color=colour, lw=1.4)
        ax.errorbar(h, [float(x["value"]) for x in r], [1.96 * float(x["se"]) for x in r], color=colour,
                    marker=marker, ls="", ms=5, label=label)
    axes[0].set(title="K/T = 0.375, b = 0.33", ylabel="Her total ability hired, divided by T")
    axes[1].set(title="K/T = 0.495, b = 0.82")
    for ax in axes:
        ax.set_xlabel("Candidates she hires, share of T")
        ax.grid(axis="y", lw=0.4, color="#ddd")
        ax.legend(loc="lower right")
    fig.savefig(out / "best_response.png")
    plt.close(fig)
