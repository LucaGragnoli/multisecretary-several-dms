# The multi-secretary problem with several decision-makers

Luca Gragnoli - Dec 2026

Several decision-makers each fill a budget of K = αT positions from the same stream of T candidates.
Abilities are independent, and a candidate with several offers takes one uniformly at random. This repository
rebuilds every simulation, table and figure of the [report](report/report.pdf) from fixed seeds.

| Folder | Contents |
|:--|:--|
| `report/` | The report, its figures and the proofs |
| `src/`, `repro/` | The C programs and the Python code that runs them |
| `expected/` | The stored results that every run is compared with |
| `check/` | A separate simulator for m decision-makers, written independently of the rest |

## Reproduce

Python 3.13 and a C compiler needed. The report also needs [Quarto](https://quarto.org). Without it, the
numbers and figures are still built.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_all.py --quick   # short horizons, about 2 minutes
python run_all.py           # everything, about 35 minutes on two cores
python run_all.py --report  # only the report
```

The run should print `ALL NUMBERS REPRODUCED`.

The simulator in `check/` runs on its own and needs a C++ compiler: `python check/run_general_m.py --quick`
takes about a minute and replaces the tables in that folder.

## Status

Preliminary work (December 2026). The proofs were drafted with the help of Claude.