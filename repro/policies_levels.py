"""Regret of six policies with three abilities (1, 0.6, 0.2) and one or four decision makers."""
from .common import feedback, parallel, run, write_csv

SETTINGS = {  # m, P*, probabilities of the three abilities
    "a": (1, 0.30, (0.3, 0.4, 0.3)),
    "b": (4, 0.25, (0.1, 0.3, 0.6)),
    "c": (4, 0.60, (0.3, 0.4, 0.3)),
    "d": (4, 0.40, (0.3, 0.4, 0.3)),
}
POLICIES = ["Non-adaptive", "Budget-Ratio", "Adaptive-Index", "Adaptive-Index, rate learned",
            "Adaptive-Index, budgets visible", "Budget-Ratio, re-centred"]
RUNS = {4096: 1500, 16384: 1000, 65536: 500, 262144: 200, 1048576: 100, 4194304: 40}
SEED = 9


def main(quick):
    jobs = [(s, p, T) for T in RUNS if not quick or T <= 16384 for s in SETTINGS for p in range(6)
            if s != "a" or p < 3]

    def job(j):
        s, p, T = j
        m, P, f = SETTINGS[s]
        return run("levels", m, P, p, T, RUNS[T], SEED, 3, 1.0, 0.6, 0.2, *f)

    summary, raw = [], []
    for (s, p, T), x in zip(jobs, parallel(job, jobs)):
        m, P, _ = SETTINGS[s]
        r = x[:, 0]
        summary.append(dict(setting=s, m=m, P=P, b=round(feedback(P, m), 6), policy=POLICIES[p], T=T, runs=len(r),
                            regret=r.mean(), se=r.std() / len(r) ** 0.5))
        raw += [dict(setting=s, policy=POLICIES[p], T=T, run=i, regret=a, unused=u) for i, (a, u) in enumerate(x)]
    write_csv("policies_levels", summary)
    write_csv("raw/policies_levels", raw)
