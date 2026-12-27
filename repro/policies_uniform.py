"""Regret of four policies with two decision makers and abilities uniform on [0,1]."""
import numpy as np

from .common import BUILD, hire_rate, parallel, run, write_csv

GRID = 4001
POLICIES = {0: "Non-adaptive", 2: "Adaptive-Index", 3: "Adaptive-Index, rate learned",
            4: "Adaptive-Index, budgets visible"}
SMALL = {4096: 2000, 16384: 1200, 65536: 500, 262144: 200, 1048576: 80}
M = 2


def write_tables(P):
    """Bars that give each hiring rate, found numerically, for the C program."""
    alpha = hire_rate(P, M)
    x, w = np.polynomial.legendre.leggauss(4)
    x, w = (x + 1) / 2, w / 2
    offer = lambda bar: np.array([np.clip(1 - bar, 0, 1)])
    accept = lambda bars: sum(ww * (1 - offer(bars[1]) + offer(bars[1]) * xx) for xx, ww in zip(x, w))
    H = lambda bars: float(np.mean(offer(bars[0]) * accept(bars)))  # her hires per candidate
    lo, hi = 0.0, 1.0
    for _ in range(60):
        c = (lo + hi) / 2
        if H([c, c]) > alpha:
            lo = c
        else:
            hi = c
    bar, d = (lo + hi) / 2, 1e-4
    own = (H([bar - d, bar]) - H([bar + d, bar])) / (2 * d)
    cross = (H([bar, bar - d]) - H([bar, bar + d])) / (2 * d)
    b = abs(-cross / own)
    bars = np.linspace(0, 1, 8001)
    a = accept([bar, bar])
    h = np.array([np.mean(offer(c) * a) for c in bars])
    off = np.array([np.mean(offer(c)) for c in bars])
    table = np.interp(np.linspace(0, h[0], GRID), h[::-1], bars[::-1])
    y = np.where(off > 0, h / np.maximum(off, 1e-300), h[-2] / max(off[-2], 1e-300))
    y[-1] = y[-2]
    joint = np.array([H([c, c]) for c in bars[::8]])
    joint_table = np.interp(np.linspace(0, joint[0], GRID), joint[::-1], bars[::8][::-1])
    path = BUILD / f"uniform_{round(100 * P)}.bin"
    np.concatenate([[M, alpha, b, bar, own, h[0], joint[0]], table, np.interp(table, bars, y), joint_table]).tofile(path)
    return path, b


def main(quick):
    jobs = [(P, p, T, R, 11) for T, R in SMALL.items() if not quick or T <= 16384 for P in (0.5, 0.9) for p in POLICIES]
    if not quick:
        jobs += [(0.9, p, T, R, 23) for T, R in ((4194304, 60), (16777216, 40)) for p in POLICIES]
        # more runs where the spread is largest
        jobs += [(0.9, p, 16777216, 40, seed) for seed in (31, 32, 33, 34) for p in (0, 3)]
        jobs += [(0.9, p, 4194304, 70, seed) for seed in (41, 42) for p in (0, 3)]
    tables = {P: write_tables(P) for P in (0.5, 0.9)}
    out = parallel(lambda j: run("uniform", tables[j[0]][0], *j[1:]), jobs)
    groups = {}
    for (P, p, T, _, seed), x in zip(jobs, out):
        groups.setdefault((P, p, T), []).append((seed, x))
    summary, raw = [], []
    for (P, p, T), parts in groups.items():
        r = np.concatenate([x[:, 0] for _, x in parts])
        summary.append(dict(m=M, P=P, b=round(tables[P][1], 6), policy=POLICIES[p], T=T, runs=len(r),
                            regret=r.mean(), se=r.std() / len(r) ** 0.5))
        raw += [dict(P=P, policy=POLICIES[p], T=T, seed=s, run=i, regret=a, unused=u)
                for s, x in parts for i, (a, u) in enumerate(x)]
    write_csv("policies_uniform", summary)
    write_csv("raw/policies_uniform", raw)
