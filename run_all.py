"""Rebuilds every number and figure.

  python run_all.py            full run
  python run_all.py --quick    short horizons only; its rows are a subset of the full run
  python run_all.py --compare  only compare results/ with expected/
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from repro import best_response, common, deviation, figures, independent, policies_levels, policies_uniform

# columns that identify a row, and columns that are compared
TABLES = {
    "policies_levels": (("setting", "policy", "T"), ("regret", "se")),
    "policies_uniform": (("P", "policy", "T"), ("regret", "se")),
    "critical_targets": (("m",), ("P", "b", "target")),
    "best_response": (("case", "target"), ("value", "se", "rival_value", "hired")),
    "path_search": (("m", "P"), ("constant", "best_path")),
    "deviation": (("m", "P", "abilities", "response", "speed", "T"), ("gain",)),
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


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--compare", action="store_true")
    args = p.parse_args()
    if not args.compare:
        common.compile_all()
        for step in (policies_levels, policies_uniform, best_response, deviation, independent, figures):
            start = time.time()
            step.main(args.quick)
            print(f"{step.__name__.split('.')[-1]}: {time.time() - start:.0f} s", flush=True)
    sys.exit(0 if compare(args.quick) else 1)


if __name__ == "__main__":
    main()
