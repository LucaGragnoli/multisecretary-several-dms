# The multisecretary problem with several decision makers

Several decision makers each fill a budget of K = αT positions from the same stream of T candidates.
Abilities are independent, and a candidate with several offers takes one at random. This repository
rebuilds every simulation, table and figure of the research note from fixed seeds.

## Reproduce

You need Python 3.13 and a C compiler (`gcc` or `clang`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_all.py --quick   # short horizons, about 1 minute
python run_all.py           # everything, about 15 minutes on two cores
```

Both commands end by comparing each number with the stored copy in `expected/`, to one part in a
million. The last line should be `ALL NUMBERS REPRODUCED`.

The generator is written out in `src/rng.h`, seeds are fixed, and results do not depend on the number
of cores. A different processor or maths library can still change a last digit. If a row differs, use
Docker, which fixes the system as well:

```bash
docker build -t multisecretary .
docker run --rm -v "$PWD/results:/repo/results" multisecretary
```

## What is where

| Path | Content |
| --- | --- |
| `src/levels.c` | Six policies, finitely many abilities |
| `src/uniform.c` | Four policies, abilities uniform on [0, 1] |
| `src/response.c` | One decision maker changes her target while the others adapt |
| `src/deviation.c` | Best possible deviation, by dynamic programming |
| `repro/common.py` | Formulas for H, q, b and μ |
| `repro/*.py` | One script per experiment, with its settings and seeds |
| `repro/independent.py` | A second implementation in numpy, as a check on the C programs |
| `expected/` | Stored results to compare with |
| `results/` | Created by the run: summaries, every single run in `raw/`, and figures |

## Notation

| Symbol | Meaning |
| --- | --- |
| m | Decision makers |
| P* | Long-run offer probability, which solves H(P*) = α |
| H(P) | Hires per candidate for each: (1 − (1 − P)^m) / m |
| q | Chance that an offer is accepted: α / P* |
| b | Share of extra hires taken from the others: 1 − H′(P*) / q |
| μ | Value of one more hire when rivals keep adjusting |

## Limits

- The prediction market work is not included.
- Budget-Ratio and Adaptive-Index are defined by Arlotto and Gurvich (2019) for one decision maker.
  Applying them to several is a choice made here.
- `deviation.c` is exact for two decision makers. For three or more it assumes that all rivals share
  one budget ratio.

## Main reference

A. Arlotto and I. Gurvich (2019), *Uniformly Bounded Regret in the Multisecretary Problem*,
Stochastic Systems. https://doi.org/10.1287/stsy.2018.0028
