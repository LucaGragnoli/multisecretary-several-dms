"""The recomputed policy: the long-run offer probability with the current budget ratio in place of K/T.

Run it alone with    python -m repro.recomputed_policy          (about 10 minutes)
or, for a first look, python -m repro.recomputed_policy --quick  (under a minute)
It writes results/recomputed_*.csv and results/figures/two_recomputed.png.

F = fixed acceptance rate, p = rho/q (Adaptive-Index), R = recomputed, p = 1 - (1 - m rho)^(1/m).
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .common import EXPECTED, RESULTS, compile_all, parallel, read_csv, run, write_csv
from . import figures  # noqa: F401  (sets the look of the figures)
from .two_decision_makers import BUDGETS, COVERED
from .two_figures import BLUE, GREY, ORANGE, col, numbers

GROWTH = {256: 20000, 1024: 20000, 4096: 12000, 16384: 6000, 65536: 2400, 262144: 900, 1048576: 600,
          4194304: 300, 16777216: 100}
THRESHOLD = {4096: 2000, 4194304: 240}
SWITCH = {1024: 40000, 65536: 4000, 1048576: 500}
THREE = {1024: 20000, 16384: 1500, 262144: 600, 1048576: 400}
NAMES = {"F": "Adaptive-Index", "R": "Recomputed Adaptive-Index"}


def offer_prob(alpha, m=2):
    """P*: the long-run offer probability for a budget of alpha per candidate and m decision makers."""
    return float(1 - np.sqrt(1 - 2 * alpha)) if m == 2 else float(1 - (1 - m * alpha) ** (1 / m))


def recomputed_constant(alpha, m=2):
    """With the recomputed policy, regret grows like this number times ln T."""
    P = offer_prob(alpha, m)
    stay = (1 - P) ** (m - 1)
    rate = (1 / stay - 1) / ((m - 1) * P) - 1
    return alpha ** 2 / (2 * m * P * stay ** 2) * (1 - m * alpha + (m - 1) / (1 + 2 * rate))


def simulate(P, policies, T, runs, seed):
    """One array per decision maker: direct regret, regret from the formula, benchmark term, unused, value."""
    x = run("recompute", "paths", repr(float(P)), policies, T, runs, seed)
    return x[:, 1:].reshape(runs, len(policies), 5).transpose(1, 0, 2)


def mean_se(x):
    return x.mean(), x.std() / len(x) ** 0.5


def summarise(x):
    """x holds one row per run, averaged over decision makers."""
    regret, se = mean_se(x[:, 1])
    direct, direct_se = mean_se(x[:, 0])
    return dict(runs=len(x), regret=regret, se=se, direct=direct, direct_se=direct_se,
                benchmark_term=x[:, 2].mean(), unused=x[:, 3].mean())


def main(quick):
    small = lambda T: not quick or T <= 16384

    # both use the same policy, K/T = 0.48; F with fewer candidates is already in two_growth.csv
    jobs = [("R", T, R) for T, R in GROWTH.items() if small(T)] + ([] if quick else [("F", 16777216, 100)])
    out = parallel(lambda j: simulate(offer_prob(0.48), j[0] * 2, j[1], j[2], 11).mean(0), jobs)
    write_csv("recomputed_growth", [dict(policy=p, budget=0.48, T=T, **summarise(x))
                                    for (p, T, _), x in zip(jobs, out)])

    # the same without simulation, for few candidates
    jobs = [(p, a, *BUDGETS[a], (500 if quick else 2000) // BUDGETS[a][1] * BUDGETS[a][1])
            for p in "FR" for a in (0.375, 0.48)]
    out = parallel(lambda j: run("recompute", "exact", repr(offer_prob(j[1])), j[0] * 2, *j[2:]), jobs)
    rows = []
    for (p, a, *_), x in zip(jobs, out):
        cost = {int(t): w + u for t, w, u in x}
        for T in (200, 400, 800, 1000):  # and twice as many
            if 2 * T in cost:
                rows.append(dict(policy=p, budget=a, T=T, cost=cost[T], cost_twice=cost[2 * T],
                                 extra=cost[2 * T] - cost[T],
                                 theorem=recomputed_constant(a) * np.log(2) if p == "R" else ""))
    write_csv("recomputed_exact", rows)

    # regret against the share of candidates that both budgets cover; F is already in two_threshold.csv
    jobs = [(c, T, R) for T, R in THRESHOLD.items() if small(T) for c in COVERED]
    out = parallel(lambda j: simulate(offer_prob(j[0] / 2), "RR", j[1], j[2], 23).mean(0), jobs)
    write_csv("recomputed_threshold", [dict(policy="R", covered=c, T=T, **summarise(x))
                                       for (c, T, _), x in zip(jobs, out)])

    # does it pay to switch alone? her total ability with each policy, for each policy of the rival
    jobs = [(a, T, R) for a in (0.375, 0.48) for T, R in SWITCH.items() if small(T)]
    out = parallel(lambda j: {p: simulate(offer_prob(j[0]), p, j[1], j[2], 31)[:, :, 4]
                              for p in ("FF", "FR", "RR")}, jobs)
    rows = []
    for (a, T, R), x in zip(jobs, out):
        for rival, change in (("F", x["FR"][1] - x["FF"].mean(0)), ("R", x["RR"].mean(0) - x["FR"][0])):
            gain, se = mean_se(change)
            rows.append(dict(budget=a, T=T, rival=rival, runs=R, gain_from_recomputing=gain, se=se))
        gain, se = mean_se(x["RR"].mean(0) - x["FF"].mean(0))
        rows.append(dict(budget=a, T=T, rival="switches too", runs=R, gain_from_recomputing=gain, se=se))
    write_csv("recomputed_switch", rows)

    # three decision makers whose budgets cover 95% of the candidates
    jobs = [(p, T, R) for p in "FR" for T, R in THREE.items() if small(T)]
    out = parallel(lambda j: simulate(offer_prob(0.95 / 3, 3), j[0] * 3, j[1], j[2], 41).mean(0), jobs)
    write_csv("recomputed_three", [dict(policy=p, covered=0.95, T=T, **summarise(x))
                                   for (p, T, _), x in zip(jobs, out)])
    figure()


def fixed_rate(name):
    """Rows for F from two_decision_makers.py, or from expected/ if that step has not run here."""
    folder = RESULTS if (RESULTS / f"{name}.csv").exists() else EXPECTED
    return [dict(policy="F", **{k: float(v) for k, v in row.items()}) for row in read_csv(folder / f"{name}.csv")]


def figure():
    grow = [x for x in fixed_rate("two_growth") if x["budget"] == 0.48] + numbers("recomputed_growth")
    if not grow:
        raise RuntimeError("Missing growth data; run simulation first.")

    fig, ax = plt.subplots(1, 1, figsize=(5.4, 3.8), layout="constrained")
    ymax = 0.0
    all_T = []

    for p, colour, marker in (("F", BLUE, "^"), ("R", ORANGE, "s")):
        rows = sorted((x for x in grow if x["policy"] == p), key=lambda x: x["T"])
        if not rows:
            continue
        t_vals = col(rows, "T")
        y_vals = col(rows, "regret")
        ci = 1.96 * col(rows, "se")
        all_T.extend(t_vals.tolist())
        ymax = max(ymax, float(np.max(y_vals + ci)))
        ax.errorbar(
            t_vals, y_vals, ci,
            color=colour, marker=marker, ms=4.5, capsize=2,
            ls="-" if p == "F" else "", lw=1.1,
            label=NAMES[p], clip_on=False,
        )

    # Theorem gives the slope; only the height is fitted on T >= 16384.
    r_fit = [x for x in grow if x["policy"] == "R" and x["T"] >= 16384]
    c = recomputed_constant(0.48)
    if r_fit:
        height = np.average(
            col(r_fit, "regret") - c * np.log(col(r_fit, "T")),
            weights=col(r_fit, "se") ** -2.0,
        )
        t_min, t_max = min(all_T), max(all_T)
        grid = np.geomspace(t_min, t_max, 60)
        line_vals = c * np.log(grid) + height
        ymax = max(ymax, float(np.max(line_vals)))
        ax.plot(
            grid, line_vals,
            color="black", lw=1.2, ls="--", zorder=1,
            label=f"Theorem 2: {c:.3f} ln T",
        )

    t_min, t_max = min(all_T), max(all_T)
    ax.set(
        xscale="log",
        title="K/T = 0.48",
        xlabel="Candidates T",
        ylabel="Regret per decision maker",
        xlim=(t_min * 0.75, t_max * 1.35),
        ylim=(0, ymax * 1.08 if ymax else None),
    )
    ax.grid(axis="y", lw=0.4, color="#ddd")
    ax.legend(loc="upper left")

    out = RESULTS / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "two_recomputed.png")
    plt.close(fig)


if __name__ == "__main__":
    compile_all()
    main("--quick" in sys.argv)
