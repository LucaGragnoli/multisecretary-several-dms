"""Everything for two decision makers: regret growth, the 4/9 threshold, and why it is there.

Run it alone with    python -m repro.two_decision_makers          (about 10 minutes)
or, for a first look, python -m repro.two_decision_makers --quick  (under a minute)
It writes results/two_*.csv and results/figures/two_*.png.
"""
import sys

import numpy as np

from .common import compile_all, feedback, hire_rate, parallel, run, write_csv

M = 2
BUDGETS = {0.375: (3, 8), 4 / 9: (4, 9), 0.48: (12, 25)}  # budget per candidate, as a fraction for `exact`
GROWTH = {256: 20000, 1024: 20000, 4096: 12000, 16384: 6000, 65536: 2400, 262144: 900, 1048576: 1500, 4194304: 400}
COVERED = (0.60, 0.70, 0.75, 0.80, 0.84, 0.87, 0.90, 0.92, 0.94, 0.96, 0.98)  # share of candidates both budgets cover
THRESHOLD = {16384: 4000, 262144: 600, 4194304: 240}
SPREAD = {65536: 1500, 1048576: 1500}
POLICIES = ["Non-adaptive", "Budget-Ratio", "Adaptive-Index", "Adaptive-Index, rate learned",
            "Adaptive-Index, budgets visible", "Budget-Ratio, re-centred"]
POLICY_RUNS = {4096: 1500, 16384: 1000, 65536: 500, 262144: 200, 1048576: 80}


# ---- formulas from the theorem ----
def offer_prob(alpha):
    """P*: the long-run offer probability for a budget of alpha per candidate."""
    return 1 - np.sqrt(1 - 2 * alpha)


def log_constant(alpha):
    """c(alpha): regret grows like c ln T when alpha < 4/9."""
    P = offer_prob(alpha)
    return P * (2 - P) / 4 * ((1 - P) ** 2 / (2 - 3 * P) + 1 / (2 + P))


def exponent(alpha):
    """gamma: regret grows like T to this power when alpha > 4/9."""
    return np.maximum(0, 1.5 - 1 / offer_prob(alpha))


def predicted_squares(alpha, T, S):
    """Mean square of the sum and of the difference of the budget ratios with S candidates left (lemma 4)."""
    b = feedback(offer_prob(alpha), M)
    u = np.arange(1, T + 1, dtype=float)
    tail = lambda power: np.cumsum((u ** power)[::-1])[::-1]
    up, down = tail(2 * b - 2), tail(-2 * b - 2)
    S = np.asarray(S, int)
    return 2 * alpha * (1 - 2 * alpha) * S ** (-2 * b) * up[S], 2 * alpha * S ** (2 * b) * down[S]


# ---- simulations ----
def summarise(x):
    """The regret from the formula in the proof has the same mean as the direct one, and less noise."""
    direct, regret, gap = x[:, 0], x[:, 1], x[:, 2]
    root = len(x) ** 0.5
    return dict(runs=len(x), regret=regret.mean(), se=regret.std() / root, direct=direct.mean(),
                direct_se=direct.std() / root, benchmark_term=gap.mean(), unused=x[:, 3].mean())


def main(quick):
    small = lambda T: not quick or T <= 16384

    # regret for three budgets: below, at and above 4/9
    jobs = [(a, T, R) for a in BUDGETS for T, R in GROWTH.items() if small(T)]
    out = parallel(lambda j: run("two", "paths", repr(float(offer_prob(j[0]))), j[1], j[2], 7), jobs)
    write_csv("two_growth", [dict(budget=round(a, 6), T=T, **summarise(x)) for (a, T, _), x in zip(jobs, out)])

    # the same without simulation, for few candidates
    jobs = [(a, *BUDGETS[a], (500 if quick else 2000) // BUDGETS[a][1] * BUDGETS[a][1]) for a in BUDGETS]
    out = parallel(lambda j: run("two", "exact", repr(float(offer_prob(j[0]))), *j[1:]), jobs)
    rows = []
    for (a, *_), x in zip(jobs, out):
        for want in (50, 100, 200, 400, 800, 1600):
            i = np.argmin(abs(x[:, 0] - want))
            if abs(x[i, 0] - want) <= 25:
                rows.append(dict(budget=round(a, 6), T=int(x[i, 0]), wrong_offers=x[i, 1], unused=x[i, 2]))
    write_csv("two_exact", rows)

    # regret against the share of candidates that both budgets cover
    jobs = [(c, T, R) for T, R in THRESHOLD.items() if small(T) for c in COVERED]
    out = parallel(lambda j: run("two", "paths", repr(float(offer_prob(j[0] / 2))), j[1], j[2], 19), jobs)
    write_csv("two_threshold", [dict(covered=c, T=T, **summarise(x)) for (c, T, _), x in zip(jobs, out)])

    # size of the errors in the sum and in the difference
    jobs = [(a, T, R) for T, R in SPREAD.items() if not quick or T <= 65536 for a in BUDGETS if a != 4 / 9]
    out = parallel(lambda j: run("two", "spread", repr(float(offer_prob(j[0]))), j[1], j[2], 3), jobs)
    write_csv("two_spread", [dict(budget=a, T=T, left=int(x[0]), sum=x[1] ** 0.5, difference=x[2] ** 0.5, close=x[3])
                             for (a, T, _), y in zip(jobs, out) for x in y])

    # six policies with three abilities (1, 0.6, 0.2), whose probabilities are 0.3, 0.4, 0.3
    jobs = [(P, p, T) for T in POLICY_RUNS if small(T) for P in (0.5, 0.75) for p in range(6)]
    out = parallel(lambda j: run("levels", M, *j, POLICY_RUNS[j[2]], 9, 3, 1.0, 0.6, 0.2, 0.3, 0.4, 0.3), jobs)
    write_csv("two_policies", [dict(P=P, budget=hire_rate(P, M), b=round(feedback(P, M), 6), policy=POLICIES[p], T=T,
                                    runs=len(x), regret=x[:, 0].mean(), se=x[:, 0].std() / len(x) ** 0.5)
                               for (P, p, T), x in zip(jobs, out)])

    from . import two_figures  # here, because it uses the formulas above
    two_figures.main()


if __name__ == "__main__":
    compile_all()
    main("--quick" in sys.argv)
