"""A second implementation, in numpy, that shares no code with the C programs.
Prints z = difference / standard error for each comparison; |z| above 3 would be suspicious."""
import numpy as np

from .common import accept_prob, hire_rate, run, write_csv
from .policies_levels import POLICIES, SETTINGS
from .policies_uniform import write_tables


def levels(setting, policy, T, R, rng):
    m, P, f = SETTINGS[setting]
    f, a = np.array(f), np.array([1.0, 0.6, 0.2])
    F, q, alpha = np.concatenate([[0], np.cumsum(f)]), accept_prob(P, m), hire_rate(P, m)
    K = round(alpha * T)
    threshold = np.array([0] + [q * (F[j] + f[j] / 2) for j in (1, 2)])
    if policy == 5:
        threshold[1] = alpha  # the middle ability is the marginal one in settings b, c, d
    left, avail, got, rows = np.full((R, m), K), np.zeros((R, m, 3)), np.zeros((R, m)), np.arange(R)
    for t in range(T):
        rho, kind = left / (T - t), rng.choice(3, size=(R, m), p=f)
        if policy in (1, 5):
            offer = (rho >= threshold[kind]) | ((rho >= q) & (policy == 1))
        else:
            offer = rng.random((R, m)) < np.clip((rho / q - F[kind]) / f[kind], 0, 1)
        offer &= left > 0
        taste = rng.random((R, m))
        best = np.where(offer, taste, -1)
        winner, any_offer = best.argmax(1), best.max(1) >= 0
        would = taste >= best.max(1)[:, None]
        np.add.at(avail, (np.repeat(rows, m), np.tile(np.arange(m), R), kind.ravel()), would.ravel())
        r, w = rows[any_offer], winner[any_offer]
        got[r, w] += a[kind[r, w]]
        left[r, w] -= 1
    room, top = np.full((R, m), float(K)), np.zeros((R, m))
    for j in range(3):
        g = np.minimum(avail[:, :, j], room)
        top += a[j] * g
        room -= g
    return (top - got).mean(1)


def uniform(P, learn, T, R, rng):
    q, K = 1 - P / 2, round(hire_rate(P, 2) * T)
    left, got = np.full((R, 2), K), np.zeros((R, 2))
    n, qhat = np.full((R, 2), 20 / q), np.full((R, 2), q)
    avail = np.full((R, 2, T), -1.0, dtype=np.float32)
    for t in range(T):
        x, coin = rng.random((R, 2)), rng.random(R) < 0.5
        offer = (x > 1 - left / (T - t) / (qhat if learn else q)) & (left > 0)
        free = np.stack([~offer[:, 1] | coin, ~offer[:, 0] | ~coin], 1)
        win = offer & free
        avail[:, :, t] = np.where(free, x, -1)
        got += win * x
        left = left - win
        n += offer
        qhat = np.clip(qhat + offer * (win - qhat) / n, 0.05 * q, 20 * q)
    return (np.sort(avail, 2)[:, :, ::-1][:, :, :K].clip(0).sum(2) - got).mean(1)


def main(quick):
    rng, rows, T = np.random.default_rng(2026), [], 2048

    def compare(name, ours, c):
        z = (ours.mean() - c.mean()) / (ours.var() / len(ours) + c.var() / len(c)) ** 0.5
        rows.append(dict(comparison=name, numpy=ours.mean(), c=c.mean(), z=z))
        print(f"  {name:<45} numpy {ours.mean():8.3f}   C {c.mean():8.3f}   z = {z:5.2f}")

    for s in "bcd":
        for p in (1, 2, 5):
            m, P, f = SETTINGS[s]
            c = run("levels", m, P, p, T, 4000, 77, 3, 1.0, 0.6, 0.2, *f)[:, 0]
            compare(f"three abilities, {s}, {POLICIES[p]}", levels(s, p, T, 800, rng), c)
    for P in (0.5, 0.9):
        table = write_tables(P)[0]
        for p, name in ((2, "Adaptive-Index"), (3, "rate learned")):
            c = run("uniform", table, p, T, 6000, 98)[:, 0]
            compare(f"uniform, P* = {P}, {name}", uniform(P, p == 3, T, 2000, rng), c)
    write_csv("independent", rows)
