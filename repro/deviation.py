"""Best possible deviation against adapting rivals, compared with the equilibrium value."""
from .common import THREE, accept_prob, critical_P, hire_rate, parallel, run, total_ability, value_of_hire, write_csv

# m, P*, abilities, response of the rivals, speed (0: power response; >0: linear response)
TWO = [(2, 0.5, None, 1, 0), (2, 0.7, None, 1, 0), (2, "critical", None, 1, 0), (2, 0.5, THREE, 1, 0),
       (2, 0.5, THREE, 0.7, 0), (2, 0.5, THREE, 0.25, 0), (2, 0.7, None, 0.1, 0)]
MORE = [(3, 0.5, None, 1, 0), (4, 0.4, None, 1, 0), (4, 0.4, THREE, 1, 0), (4, 0.6, None, 1, 0),
        (6, 0.4, THREE, 1, 0), (10, 0.2, None, 1, 0), (10, 0.35, THREE, 1, 0),
        (4, 0.4, THREE, 1, 20), (6, 0.4, THREE, 1, 20), (10, 0.35, THREE, 1, 20), (10, 0.2, None, 1, 20)]


def main(quick):
    jobs = [c + (T,) for c in TWO for T in (1024, 4096, 16384, 65536) if not quick or T <= 4096]
    jobs += [c + (T,) for c in MORE for T in (2048, 8192, 32768) if not quick or T <= 2048]

    def job(j):
        m, P, levels, response, speed, T = j
        P = critical_P(m) if P == "critical" else P
        alpha, mu = hire_rate(P, m), value_of_hire(P, m, levels)
        mu = 0.0 if abs(mu) < 1e-5 else mu
        pairs = [] if levels is None else [z for pair in zip(*levels) for z in pair]
        value = run("deviation", m, T, P, alpha, mu, response, speed, len(pairs) // 2, *pairs)[0, 0]
        equilibrium = T * accept_prob(P, m) * (total_ability(P, levels) - mu * P)
        return dict(m=m, P=P, abilities="uniform" if levels is None else "three levels", response=response,
                    speed=speed, T=T, mu=mu, gain=round(value - equilibrium, 5), exact="yes" if m == 2 else "approximate")

    write_csv("deviation", parallel(job, jobs))
