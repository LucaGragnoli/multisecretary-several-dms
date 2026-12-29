"""Rebuilds every number and figure.

  python run_all.py            full run, then the report
  python run_all.py --quick    short horizons only, without the report; its rows are a subset of the full run
  python run_all.py --report   only build report.pdf from the results already in results/
  python run_all.py --compare  only compare results/ with expected/
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from repro import (asymmetric, best_response, common, deviation, 
                   figures, independent, policies_levels, policies_uniform,
                   two_decision_makers, recomputed_policy)

# columns that identify a row, and columns that are compared
TABLES = {
    "policies_levels": (("setting", "policy", "T"), ("regret", "se")),
    "policies_uniform": (("P", "policy", "T"), ("regret", "se")),
    "critical_targets": (("m",), ("P", "b", "target")),
    "best_response": (("case", "target"), ("value", "se", "rival_value", "hired")),
    "path_search": (("m", "P"), ("constant", "best_path")),
    "deviation": (("m", "P", "abilities", "response", "speed", "T"), ("gain",)),
    "two_growth": (("budget", "T"), ("regret", "se", "direct")),
    "two_exact": (("budget", "T"), ("wrong_offers", "unused")),
    "two_threshold": (("covered", "T"), ("regret", "se")),
    "two_spread": (("budget", "T", "left"), ("sum", "difference", "close")),
    "two_policies": (("P", "policy", "T"), ("regret", "se")),
    "recomputed_growth": (("policy", "budget", "T"), ("regret", "se", "direct")),
    "recomputed_exact": (("policy", "budget", "T"), ("cost", "extra")),
    "recomputed_threshold": (("policy", "covered", "T"), ("regret", "se")),
    "recomputed_switch": (("budget", "T", "rival"), ("gain_from_recomputing", "se")),
    "recomputed_three": (("policy", "covered", "T"), ("regret", "se")),
    "asymmetric_growth": (("pair", "T"), ("regret", "se")),
}


def key(row, columns):
    out = []
    for c in columns:
        try:
            out.append(f"{float(row[c]):.6f}")
        except ValueError:
            out.append(row[c])
    return tuple(out)


def compare(quick):
    """Every row must match the stored value to 1 part in a million."""
    ok = True
    for name, (ids, values) in TABLES.items():
        want = {key(r, ids): r for r in common.read_csv(common.EXPECTED / f"{name}.csv")}
        have = {key(r, ids): r for r in common.read_csv(common.RESULTS / f"{name}.csv")}
        bad = [k for k in have if k not in want or any(
            abs(float(have[k][v]) - float(want[k][v])) > 1e-6 * max(1, abs(float(want[k][v]))) for v in values)]
        missing = [] if quick else [k for k in want if k not in have]
        ok = ok and not bad and not missing
        print(f"  {name:<18} {len(have) - len(bad):>4} of {len(have)} rows match"
              + (f", {len(missing)} missing" if missing else ""))
        for k in bad[:5]:
            print("      differs:", *k)
    print("ALL NUMBERS REPRODUCED" if ok else "SOME NUMBERS DIFFER")
    return ok

def full_results():
    """True if results/ holds a full run. After --quick there are fewer rows, and the figures are incomplete."""
    rows = lambda path: len(common.read_csv(path)) if path.exists() else 0
    return all(rows(common.RESULTS / f"{name}.csv") == rows(common.EXPECTED / f"{name}.csv") for name in TABLES)

def build_report():
    """Copy the figures to a folder next to report.qmd, then turn it into report.pdf with Quarto."""
    places = [common.ROOT / "report" / "report.qmd", common.ROOT / "report.qmd"]
    source = next((p for p in places if p.exists()), None)
    if source is None:
        print("report: skipped, there is no report/report.qmd")
        return True
    if not shutil.which("quarto"):
        print("report: skipped, Quarto is not installed (https://quarto.org)")
        return True
    # next to the report, because Typst does not read files above the folder of the report
    (source.parent / "figures").mkdir(exist_ok=True)
    if full_results():
        for figure in (common.RESULTS / "figures").glob("*.png"):
            shutil.copy(figure, source.parent / "figures")
        else:
            print("report: results/ is not from a full run, so report/figures/ stays as it is")
    # QUARTO_PYTHON makes Quarto use the Python that is running this script
    done = subprocess.run(["quarto", "render", source.name, "--quiet"], cwd=source.parent,
                          env={**os.environ, "QUARTO_PYTHON": sys.executable})
    print("report: built" if done.returncode == 0 else "report: FAILED, see the message above")
    return done.returncode == 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--compare", action="store_true")
    p.add_argument("--report", action="store_true")
    args = p.parse_args()
    if args.report:
        sys.exit(0 if build_report() else 1)
    if not args.compare:
        common.compile_all()
        for step in (policies_levels, policies_uniform, 
                     best_response, deviation, independent, figures,
                     two_decision_makers, recomputed_policy, asymmetric):
            start = time.time()
            step.main(args.quick)
            print(f"{step.__name__.split('.')[-1]}: {time.time() - start:.0f} s", flush=True)
    ok = compare(args.quick)
    if not args.quick and not args.compare:
        if ok:
            ok = build_report()
        else:
            print("report: not built, because some numbers differ")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
