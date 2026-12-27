"""How many candidates should she hire when the rivals adapt? Uniform abilities."""
import numpy as np

from .common import critical_P, feedback, her_offer_prob, hire_rate, parallel, run, value_of_hire, write_csv

SPEED = 20


def main(quick):
    write_csv("critical_targets", [
        dict(m=m, P=critical_P(m), b=feedback(critical_P(m), m), target=hire_rate(critical_P(m), m),
             share_hired=m * hire_rate(critical_P(m), m)) for m in (2, 3, 4, 6, 10)])

    # one decision maker changes her target, the other does not
    T, runs = 100000, 200
    keys, jobs = [], []
    for name, P in (("both fill, K/T = 0.375", 0.5), ("rival fills, K/T = 0.495", 0.9),
                    ("rival stops early", critical_P(2))):
        a = hire_rate(P, 2)
        top = 0.4999 if name == "rival stops early" else a
        for h in np.unique(np.r_[np.linspace(0.6 * a, top, 13), a]):
            try:
                p = her_offer_prob(h, a, 2)
            except ValueError:  # she cannot hire that many
                continue
            keys.append((name, a, h, p))
            jobs.append(("sim", 2, T, P, a, p, h, SPEED, runs, len(jobs) + 100))
    if quick:
        pick = [i for i, k in enumerate(keys) if abs(k[1] - k[2]) < 1e-9]  # equilibrium points only
        keys, jobs = [keys[i] for i in pick], [jobs[i] for i in pick]
    rows = []
    for (name, a, h, p), x in zip(keys, parallel(lambda j: run("response", *j)[0], jobs)):
        rows.append(dict(case=name, rival_target=a, target=h, offer_prob=p, value=x[0], se=x[1],
                         rival_value=x[2], hired=x[3], average_path=h * (1 - p / 2)))
    write_csv("best_response", rows)

    # does changing the offer probability over time help?
    cases = []
    for m, P in ((2, 0.5), (2, 0.7), (2, critical_P(2)), (2, 0.9), (4, 0.4), (4, critical_P(4)), (4, 0.85)):
        a = hire_rate(P, m)
        cases.append((m, P, a, 1 / m if P == critical_P(m) else a))
    out = parallel(lambda c: run("response", "path", *c, SPEED, 5)[0], cases)
    write_csv("path_search", [
        dict(m=m, P=P, target=a, budget=B, mu=value_of_hire(P, m), constant=x[0], best_path=x[1])
        for (m, P, a, B), x in zip(cases, out)])
