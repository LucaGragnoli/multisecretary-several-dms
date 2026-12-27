"""Draws the four figures for two decision makers from results/two_*.csv."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .common import RESULTS, feedback, read_csv
from .figures import draw
from .two_decision_makers import exponent, log_constant, offer_prob, predicted_squares

BLUE, ORANGE, GREEN, GREY = "#2F6B8A", "#B5470B", "#3F7D4E", "#6B7A82"


def numbers(name):
    """A results file as a list of dicts, with numbers where possible."""
    def value(x):
        try:
            return float(x)
        except ValueError:
            return x
    return [{k: value(v) for k, v in row.items()} for row in read_csv(RESULTS / f"{name}.csv")]


def col(rows, name):
    return np.array([r[name] for r in rows])


def growth(out):
    rows, exact = numbers("two_growth"), numbers("two_exact")
    budgets = sorted({r["budget"] for r in rows})
    titles = ("a  K/T = 0.375, below 4/9", "b  K/T = 0.444, at 4/9", "c  K/T = 0.48, above 4/9")
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 3.5), layout="constrained")
    for ax, budget, title in zip(axes, budgets, titles):
        r = [x for x in rows if x["budget"] == budget]
        T, y, se = col(r, "T"), col(r, "regret"), col(r, "se")
        # exact costs minus the simulated benchmark term, which hardly changes with T
        gap = np.average(col(r, "benchmark_term")[:4])
        e = [x for x in exact if x["budget"] == budget]
        ax.plot(col(e, "T"), col(e, "wrong_offers") + col(e, "unused") - gap, "x", color="black", ms=5, label="Exact")
        ax.errorbar(T, y, 1.96 * se, color=BLUE, marker="o", ls="", ms=4.5, capsize=2, label="Simulated")
        grid = np.geomspace(50, T[-1], 100)
        # The theorem gives the main term. What it leaves open is fitted: a constant everywhere,
        # a smaller ln T term in b and c, and in c also the factor in front of the power of T.
        zero = lambda t: 0 * t
        if budget < 0.44:
            c = log_constant(budget)
            main, free, name = lambda t: c * np.log(t), [np.ones_like], f"Theorem: {c:.3f} ln T"
        elif budget < 0.45:
            main, free, name = lambda t: np.log(t) ** 2 / 108, [np.ones_like, np.log], "Theorem: (ln T)² / 108"
        else:
            g = exponent(budget)
            main, free, name = zero, [np.ones_like, np.log, lambda t: t ** g], f"Theorem: T to the power {g:.2f}"
        X = np.column_stack([f(T) for f in free]) / se[:, None]
        fit = np.linalg.lstsq(X, (y - main(T)) / se, rcond=None)[0]
        ax.plot(grid, main(grid) + sum(k * f(grid) for k, f in zip(fit, free)), color=ORANGE, lw=1.5, zorder=1, label=name)
        ax.set(xscale="log", title=title, xlabel="Candidates T", ylim=(0, None))
        ax.grid(axis="y", lw=0.4, color="#ddd")
        ax.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor="white", edgecolor="white", framealpha=1)
    top = max(ax.get_ylim()[1] for ax in axes)
    for ax in axes:
        ax.set_ylim(0, top)
    axes[0].set_ylabel("Regret per decision maker")
    fig.savefig(out / "two_growth.png")
    plt.close(fig)


def threshold(out):
    rows = numbers("two_threshold")
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.2, 3.8), layout="constrained")
    for T, colour, marker in zip(sorted({r["T"] for r in rows}), (GREY, GREEN, BLUE), "s^o"):
        r = [x for x in rows if x["T"] == T]
        left.errorbar(100 * col(r, "covered"), col(r, "regret"), 1.96 * col(r, "se"), color=colour, marker=marker,
                      ms=4.5, lw=1.3, capsize=2, label=f"T = {int(T):,}")
    left.set(title="a  Regret", xlabel="Share of candidates both budgets cover (%)",
             ylabel="Regret per decision maker", ylim=(0, None))
    left.legend(loc="upper left")
    x = np.linspace(0.6, 0.999, 400)
    right.plot(100 * x, exponent(x / 2), color=ORANGE, lw=2)
    right.set(title="b  Power of T in the theorem", xlabel="Share of candidates both budgets cover (%)",
              ylabel="Exponent", ylim=(-0.02, 0.52))
    right.text(74, 0.03, "ln T", ha="center")
    right.text(96, 0.06, "power of T", ha="center")
    for ax in (left, right):
        ax.axvline(800 / 9, color="black", lw=0.8, ls=":")
        ax.set_xlim(59, 101)
        ax.grid(axis="y", lw=0.4, color="#ddd")
    left.text(88.3, left.get_ylim()[1] * 0.62, "8/9", ha="right")
    right.text(88.3, 0.47, "8/9", ha="right")
    fig.savefig(out / "two_threshold.png")
    plt.close(fig)


def spread(out):
    rows = numbers("two_spread")
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.8), sharex=True, sharey=True, layout="constrained")
    for ax, budget, letter in zip(axes, sorted({r["budget"] for r in rows}), "ab"):
        # later on, some runs have left the range where the formula applies
        T = int(max(x["T"] for x in rows))
        r = [x for x in rows if x["budget"] == budget and x["T"] == T and x["close"] > 0.95]
        S = col(r, "left").astype(int)
        for name, theory, colour, marker in zip(("sum", "difference"), predicted_squares(budget, T, S),
                                                (ORANGE, BLUE), "o^"):
            ax.plot(S, np.sqrt(theory), color=colour, lw=1.4)
            ax.plot(S, col(r, name), marker, color=colour, ms=5, label=f"{name.capitalize()} of the two")
        ax.set(xscale="log", yscale="log", xlabel="Candidates left (time runs to the right)",
               title=f"{letter}  K/T = {budget:g}, b = {feedback(offer_prob(budget), 2):.2f}")
        ax.grid(axis="y", lw=0.4, color="#ddd")
    axes[0].invert_xaxis()
    axes[0].set_ylabel("Typical error in the budget ratios")
    axes[0].legend(loc="upper left")
    fig.savefig(out / "two_errors.png")
    plt.close(fig)


def policies(out):
    rows = numbers("two_policies")
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.4), sharey=True, layout="constrained")
    for ax, P, letter in ((axes[0], 0.5, "a"), (axes[1], 0.75, "b")):
        r = [x for x in rows if x["P"] == P]
        draw(ax, r, f"{letter}  K/T = {r[0]['budget']:.3f}, b = {r[0]['b']:.2f}")
        ax.set_xlabel("Candidates T")
    axes[0].set_ylabel("Regret per decision maker")
    fig.legend(*axes[1].get_legend_handles_labels(), loc="outside lower center", ncols=3)
    fig.savefig(out / "two_policies.png")
    plt.close(fig)


def main():
    out = RESULTS / "figures"
    out.mkdir(parents=True, exist_ok=True)
    for figure in (growth, threshold, spread, policies):
        figure(out)


if __name__ == "__main__":
    main()
