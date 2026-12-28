"""Tests the theorem for m decision makers with simulate_m.cpp. Independent of the repository's code.

    python run_general_m.py            about 30 minutes on two cores
    python run_general_m.py --quick    about 1 minute
    python run_general_m.py --figure   only draw general_m.png from the tables

Writes general_m_regret.csv, general_m_errors.csv, general_m_exact.csv and general_m.png next to this file.
"""
import csv
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from math import log
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MAKERS = (2, 3, 4, 6)
FEEDBACK = (1 / 3, 1 / 2, 2 / 3)  # below, at and above the threshold
RUNS = {1024: 20000, 4096: 8000, 16384: 4000, 65536: 1500, 262144: 700, 1048576: 300, 4194304: 120}


# ---- quantities in the theorem ----
def constants(m, share):
    alpha = share / m
    P = 1 - (1 - share) ** (1 / m)
    q = alpha / P
    b = 1 - (1 - P) ** (m - 1) / q
    slope = P / (2 * m) * ((1 - share) / (1 - 2 * b) + (m - 1) / (1 + 2 * b / (m - 1))) if b < 0.5 - 1e-9 else None
    return dict(alpha=alpha, P=P, q=q, b=b, slope=slope, slope_log2=P * (1 - share) / (4 * m), gamma=1 - 1 / (2 * b))


def share_for(m, b):
    """The share of candidates all budgets must cover for a given b (b rises with the share)."""
    lo, hi = 1e-9, 1 - 1e-12
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if constants(m, mid)["b"] < b else (lo, mid)
    return (lo + hi) / 2


# ---- exact calculation for few candidates, forward in time (the repository goes backward) ----
def exact_costs(m, alpha, T):
    """Expected cost of wrong offers and of unused positions, per decision maker, without simulation."""
    K = int(np.floor(alpha * T + 0.5))  # as in the C++ program; Python's round() sends 4.5 to 4
    c = constants(m, m * alpha)
    P, q, v = c["P"], c["q"], 1 - c["P"]
    nodes, weights = np.polynomial.legendre.leggauss(6)
    nodes, weights = (nodes + 1) / 2, weights / 2
    prob = np.zeros((K + 1,) * m)
    prob[(K,) * m] = 1
    wrong = 0.0
    for S in range(T, 0, -1):
        p = np.minimum(np.arange(K + 1) / S / q, 1)
        grids = [p.reshape([-1 if j == i else 1 for j in range(m)]) for i in range(m)]
        accept = [sum(w * np.prod(np.broadcast_arrays(*[1 - grids[j] * x for j in range(m) if j != i]), axis=0)
                      for x, w in zip(nodes, weights)) for i in range(m)]
        wrong += (prob * 0.5 * (grids[0] - P) ** 2 * accept[0]).sum()
        new, stay = np.zeros_like(prob), prob.copy()
        for i in range(m):
            moved = prob * grids[i] * accept[i]
            stay -= moved
            new[tuple(slice(None, -1) if j == i else slice(None) for j in range(m))] += \
                moved[tuple(slice(1, None) if j == i else slice(None) for j in range(m))]
        prob = new + stay
    unused = v * (prob * np.arange(K + 1).reshape([-1] + [1] * (m - 1))).sum()
    return wrong, unused


# ---- simulation ----
def simulate(mode, m, share, policy, T, runs, seed):
    out = subprocess.run([str(HERE / "simulate_m"), mode, str(m), repr(float(share)), policy, str(T), str(runs), str(seed)],
                         capture_output=True, text=True, check=True).stdout
    return np.array([line.split() for line in out.strip().split("\n")], float)


def write(name, rows):
    with open(HERE / name, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(quick):
    subprocess.run([os.environ.get("CXX", "g++"), "-O2", "-std=c++17", "-o", str(HERE / "simulate_m"),
                    str(HERE / "simulate_m.cpp")], check=True)
    workers = int(os.environ.get("WORKERS", os.cpu_count()))
    pool = ThreadPoolExecutor(workers)

    jobs = [(m, b, "fixed", T, R) for T, R in RUNS.items() for m in MAKERS for b in FEEDBACK]
    jobs += [(m, 2 / 3, "recomputed", T, R) for T, R in RUNS.items() for m in (2, 4)]
    if quick:
        jobs = [j for j in jobs if j[3] <= 4096]
    out = list(pool.map(lambda j: simulate("regret", j[0], share_for(j[0], j[1]), *j[2:], 1000 + j[3] % 997 + j[0]), jobs))
    rows = []
    for (m, b, policy, T, R), x in zip(jobs, out):
        formula = x[:, 1] + x[:, 2] - x[:, 3]
        se = lambda y: y.std(ddof=1) / R ** 0.5
        rows.append(dict(m=m, b=round(b, 6), share=share_for(m, b), policy=policy, T=T, runs=R,
                         regret=formula.mean(), se=se(formula), direct=x[:, 0].mean(), direct_se=se(x[:, 0]),
                         costs=(x[:, 1] + x[:, 2]).mean(), costs_se=se(x[:, 1] + x[:, 2]), benchmark_term=x[:, 3].mean()))
    write("general_m_regret.csv", rows)

    # exact calculation against simulation, for few candidates
    rows = []
    for m, T in ((2, 48), (2, 200), (3, 60), (4, 32)):
        for share in (0.75, 0.96):
            exact = sum(exact_costs(m, share / m, T))
            x = simulate("regret", m, share, "fixed", T, 20000 if quick else 200000, 5)
            cost = x[:, 1] + x[:, 2]
            rows.append(dict(m=m, share=share, T=T, exact=exact, simulated=cost.mean(), se=cost.std(ddof=1) / len(x) ** 0.5))
    write("general_m_exact.csv", rows)

    # squared errors of the budget ratios against the formulas, nothing fitted
    T, R = (16384, 1000) if quick else (262144, 4000)
    jobs = [(m, b) for m in MAKERS for b in (1 / 3, 2 / 3)]
    out = list(pool.map(lambda j: simulate("errors", j[0], share_for(*j), "fixed", T, R, 77), jobs))
    u = np.arange(1, T + 1, dtype=float)
    rows = []
    for (m, b), x in zip(jobs, out):
        c = constants(m, share_for(m, b))
        lam = c["b"] / (m - 1)
        up = np.cumsum((u ** (2 * c["b"] - 2))[::-1])[::-1]
        down = np.cumsum((u ** (-2 * lam - 2))[::-1])[::-1]
        for S, s2, s2_se, d2, d2_se, close in x:
            S = int(S)
            rows.append(dict(m=m, b=round(b, 6), T=T, left=S, s2=s2, s2_se=s2_se,
                             s2_formula=m * c["alpha"] * (1 - m * c["alpha"]) * S ** (-2 * c["b"]) * up[S],
                             d2=d2, d2_se=d2_se, d2_formula=2 * c["alpha"] * S ** (2 * lam) * down[S], close=close))
    write("general_m_errors.csv", rows)


def figure():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 200})
    rows = [{k: v if k == "policy" else float(v) for k, v in r.items()} for r in csv.DictReader(open(HERE / "general_m_regret.csv"))]
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 3.6), sharey=True, layout="constrained")
    look = {2: ("#2F6B8A", "o"), 3: ("#B5470B", "^"), 4: ("#3F7D4E", "s"), 6: ("#6B4C9A", "D")}
    titles = ("a  b = 1/3, below", "b  b = 1/2, at the threshold", "c  b = 2/3, above")
    for ax, b, title in zip(axes, FEEDBACK, titles):
        for m in MAKERS:
            r = [x for x in rows if x["m"] == m and abs(x["b"] - b) < 1e-3 and x["policy"] == "fixed"]
            T, y, se = (np.array([x[k] for x in r]) for k in ("T", "regret", "se"))
            ax.errorbar(T, y, 1.96 * se, color=look[m][0], marker=look[m][1], ls="", ms=4.5, capsize=2, label=f"m = {m}")
            c, L = constants(m, share_for(m, b)), np.log(T)
            grid = np.geomspace(T[0], T[-1], 60)
            if b < 0.4:
                main, free = (lambda t: c["slope"] * np.log(t)), [np.ones_like]
            elif b < 0.6:
                main, free = (lambda t: c["slope_log2"] * np.log(t) ** 2), [np.ones_like, np.log]
            else:
                main, free = (lambda t: 0 * t), [np.ones_like, np.log, lambda t: t ** c["gamma"]]
            X = np.column_stack([f(T) for f in free]) / se[:, None]
            fit = np.linalg.lstsq(X, (y - main(T)) / se, rcond=None)[0]
            ax.plot(grid, main(grid) + sum(k * f(grid) for k, f in zip(fit, free)), color=look[m][0], lw=1.2)
        ax.set(xscale="log", title=title, xlabel="Candidates T")
        ax.grid(axis="y", lw=0.4, color="#ddd")
    axes[0].set(ylabel="Regret per decision maker", ylim=(0, None))
    axes[0].legend(loc="upper left")
    fig.savefig(HERE / "general_m.png")
    plt.close(fig)


if __name__ == "__main__":
    if "--figure" not in sys.argv:
        main("--quick" in sys.argv)
    figure()
