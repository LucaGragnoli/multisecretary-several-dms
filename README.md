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

## Notation

| Symbol | Meaning |
| --- | --- |
| m | Decision makers |
| P* | Long-run offer probability, which solves H(P*) = α |
| H(P) | Hires per candidate for each: (1 − (1 − P)^m) / m |
| q | Chance that an offer is accepted: α / P* |
| b | Share of extra hires taken from the others: 1 − H′(P*) / q |
| μ | Value of one more hire when rivals keep adjusting |
