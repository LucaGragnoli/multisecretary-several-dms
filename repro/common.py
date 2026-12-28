"""Formulas, compilation and file handling shared by all experiments."""
import csv
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
BUILD, RESULTS, EXPECTED = ROOT / "build", ROOT / "results", ROOT / "expected"
THREE = ((1.0, 0.6, 0.2), (0.3, 0.4, 0.3))  # abilities and their probabilities
# No -march=native or -ffast-math: they can change results between machines.
FLAGS = ["-O2", "-std=c11", "-ffp-contract=off", "-Wall"]


def compile_all():
    BUILD.mkdir(exist_ok=True)
    for name in ("levels", "uniform", "response", "deviation", "two", "recompute"):
        subprocess.run([os.environ.get("CC", "gcc"), *FLAGS, "-o", str(BUILD / name),
                        str(ROOT / "src" / f"{name}.c"), "-lm"], check=True)


def run(program, *args):
    """Run one C program and return its output as an array, one row per line."""
    out = subprocess.run([str(BUILD / program), *map(str, args)], capture_output=True, text=True, check=True).stdout
    return np.array([line.split() for line in out.strip().split("\n")], float)


def parallel(function, jobs):
    """Results come back in the order of `jobs`, so the number of cores does not matter."""
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        return list(pool.map(function, jobs))


def write_csv(name, rows):
    path = RESULTS / f"{name}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


# ---- formulas; m decision makers, offer probability P ----
def hire_rate(P, m):
    return (1 - (1 - P) ** m) / m


def accept_prob(P, m):
    return hire_rate(P, m) / P


def feedback(P, m):
    """b: share of a decision maker's extra hires that is taken from the others."""
    return 1 - (1 - P) ** (m - 1) / accept_prob(P, m)


def total_ability(p, levels=None):
    """G(p): ability per candidate in the best share p. levels=None means uniform on [0,1]."""
    if levels is None:
        return p - p * p / 2
    total = 0.0
    for a, f in zip(*levels):
        total += a * min(f, max(p, 0))
        p -= f
    return total


def marginal_ability(P, levels=None):
    if levels is None:
        return 1 - P
    for a, f in zip(*levels):
        if P < f:
            return a
        P -= f


def value_of_hire(P, m, levels=None):
    """mu: value of one more hire when the rivals keep adjusting to reach their targets."""
    v, A, b = marginal_ability(P, levels), total_ability(P, levels) / P, feedback(P, m)
    return v - (A - v) * b * b / ((1 - b) * (m - 1 + b))


def critical_P(m):
    """Offer probability at which mu = 0, for uniform abilities."""
    return brentq(lambda P: value_of_hire(P, m), 0.05, 0.8 if m > 6 else 0.999)


def rival_response(p, alpha, m):
    """Rivals' offer probability that keeps each of them hiring alpha per candidate."""
    f = lambda P: (1 - (1 - p) * (1 - P) ** (m - 1) - p * accept_prob(P, m)) / (m - 1) - alpha
    return brentq(f, 1e-9, 1 - 1e-12) if f(1 - 1e-12) > 0 else 1.0


def her_offer_prob(h, alpha, m):
    """Her offer probability if she wants h hires per candidate and rivals respond."""
    return brentq(lambda p: p * accept_prob(rival_response(p, alpha, m), m) - h, 1e-6, 0.9999)
