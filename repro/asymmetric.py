"""Two decision makers with different budgets: where the threshold is, and how regret grows.

Run it alone with    python -m repro.asymmetric          (about 2 minutes)
or, for a first look, python -m repro.asymmetric --quick  (a few seconds)
The Run button of VS Code works too.
It writes results/asymmetric_growth.csv and results/figures/asymmetric_budgets.png. After a --quick run, the figure
is drawn from expected/asymmetric_growth.csv, so it always shows all numbers of candidates.
"""
import os
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

if not __package__:  # the file was started directly, for example with the Run button
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "repro"

from .common import BUILD, EXPECTED, FLAGS, RESULTS, ROOT, parallel, read_csv, run, write_csv
from . import figures  # noqa: F401  (sets the look of the figures)
from .two_figures import BLUE, GREEN, GREY, ORANGE, col

TOTAL = 0.96  # share of candidates that both budgets cover, the same for every pair
RUNS = {1024: 20000, 4096: 8000, 16384: 4000, 65536: 1500, 262144: 700, 1048576: 300, 4194304: 150}


# ---- formulas ----
def offer_probs(a1, a2):
    """P1 and P2: the long-run offer probabilities for budgets of a1 and a2 per candidate."""
    root = np.sqrt(4 * (1 - a1 - a2) + (a1 - a2) ** 2)
    return 1 + (a1 - a2 - root) / 2, 1 - (a1 - a2 + root) / 2


def threshold_difference(total):
    """The difference between the two budgets at which b = 1/2, for a total of at least 8/9."""
    return np.sqrt(np.maximum(0, (9 * total - 8) * (total + 8))) / 5


EDGE = float(threshold_difference(TOTAL))
PAIRS = {"Equal budgets": (0.48, 0.48), "2 to 1": (0.64, 0.32), "3 to 1": ((TOTAL + EDGE) / 2, (TOTAL - EDGE) / 2),
         "5 to 1": (0.80, 0.16)}
NAMES = {"Equal budgets": "equal", "2 to 1": "2 to 1", "3 to 1": "3 to 1 (threshold)", "5 to 1": "5 to 1"}
STYLE = {"Equal budgets": (ORANGE, "o"), "2 to 1": (GREEN, "s"), "3 to 1": (GREY, "D"), "5 to 1": (BLUE, "^")}


# ---- simulations ----
def simulate(job):
    pair, T = job
    P1, P2 = offer_probs(*PAIRS[pair])
    x = run("asymmetric", repr(float(P1)), repr(float(P2)), T, RUNS[T], 23)
    both, direct = x[:, 1] + x[:, 3], x[:, 0] + x[:, 2]
    return dict(pair=pair, budget1=round(PAIRS[pair][0], 6), budget2=round(PAIRS[pair][1], 6), T=T, runs=len(x),
                regret=both.mean(), se=both.std() / len(x) ** 0.5, direct=direct.mean(),
                regret1=x[:, 1].mean(), regret2=x[:, 3].mean())


# ---- figure ----
def full_run():
    """All rows, from results/ or, if the last run there was a short one, from expected/."""
    for folder in (RESULTS, EXPECTED):
        path = folder / "asymmetric_growth.csv"
        rows = read_csv(path) if path.exists() else []
        if len(rows) == len(PAIRS) * len(RUNS):
            return [{k: v if k == "pair" else float(v) for k, v in row.items()} for row in rows]
    raise SystemExit("No full run found: run this program without --quick, or restore expected/asymmetric_growth.csv")


def draw(out):
    rows = full_run()
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.2, 3.7), width_ratios=[1, 1.08], layout="constrained")
    fig.get_layout_engine().set(w_pad=0.08, wspace=0.06)

    # a: the order of regret for every pair of budgets
    total = np.linspace(8 / 9, 1, 400)
    d = threshold_difference(total)
    x, y = np.r_[(total - d)[::-1], total + d] / 2, np.r_[(total + d)[::-1], total - d] / 2
    left.fill([0, 1, 0], [0, 0, 1], color=BLUE, alpha=0.13, lw=0)
    left.fill(x, y, color="white", lw=0)
    left.fill(x, y, color=ORANGE, alpha=0.55, lw=0)
    left.plot([0, 1], [1, 0], color="black", lw=0.8)
    for line in (([0.2, 0.2], [0, 0.8]), ([0, 0.8], [0.2, 0.2])):
        left.plot(*line, color="black", lw=0.8, ls=":")
    left.text(0.215, 0.03, "1/5")
    left.text(0.03, 0.215, "1/5")
    left.text(0.33, 0.33, "ln T", color=BLUE, fontsize=12, ha="center", va="center")
    left.text(0.535, 0.535, "faster than ln T", color=ORANGE, fontsize=12, ha="center", va="center", rotation=-45)
    left.set(title="a  How regret grows", xlabel="Budget of decision maker 1, $K_1/T$",
             ylabel="Budget of decision maker 2, $K_2/T$", xlim=(0, 1), ylim=(0, 1))
    left.set_aspect("equal")

    # b: regret for four pairs with the same total
    for pair, (colour, marker) in STYLE.items():
        r = [z for z in rows if z["pair"] == pair]
        right.errorbar(col(r, "T"), col(r, "regret"), 1.96 * col(r, "se"), color=colour, marker=marker, ms=5, lw=1.6,
                       elinewidth=1, capsize=2.5)
        right.annotate(NAMES[pair], (r[-1]["T"], r[-1]["regret"]), xytext=(10, 0), textcoords="offset points",
                       color=colour, va="center", annotation_clip=False)
    right.set(title=f"b  Budgets that cover {TOTAL:.0%} of the candidates", xscale="log", xlabel="Candidates T",
              ylabel="Regret of both decision makers", xlim=(800, 6e6), ylim=(0, 12.2))
    right.set_xticks([1e3, 1e4, 1e5, 1e6], ["1k", "10k", "100k", "1M"])
    right.minorticks_off()
    right.grid(axis="y", lw=0.4, color="#ddd")
    right.set_axisbelow(True)
    fig.savefig(out / "asymmetric_budgets.png")
    plt.close(fig)


def main(quick):
    BUILD.mkdir(exist_ok=True)
    subprocess.run([os.environ.get("CC", "gcc"), *FLAGS, "-o", str(BUILD / "asymmetric"),
                    str(ROOT / "src" / "asymmetric.c"), "-lm"], check=True)
    jobs = [(pair, T) for pair in PAIRS for T in RUNS if not quick or T <= 16384]
    write_csv("asymmetric_growth", parallel(simulate, jobs))
    out = RESULTS / "figures"
    out.mkdir(parents=True, exist_ok=True)
    draw(out)


if __name__ == "__main__":
    print("Simulating, this takes about 2 minutes ...", flush=True)
    main("--quick" in sys.argv)
    print("Figure:", RESULTS / "figures" / "asymmetric_budgets.png")