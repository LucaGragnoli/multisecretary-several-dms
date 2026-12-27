# The multi-secretary problem with several decision makers

Luca Gragnoli - Dec 2026

Several decision makers each fill a budget of K = αT positions from the same stream of T candidates.
Abilities are independent, and a candidate with several offers takes one uniformly at random. This repository
rebuilds every simulation, table and figure from fixed seeds for reproducibility.

## Reproduce

Python 3.13 and a C compiler needed.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_all.py --quick   # short horizons, about 1 minute
python run_all.py           # everything, about 15 minutes on two cores
```

The last line should be `ALL NUMBERS REPRODUCED`.
