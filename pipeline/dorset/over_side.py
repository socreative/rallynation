
# ================================================================ Dorset: chalk grassland above the cliffs (pipeline/dorset/setup.py puts this behind pipeline/skye/over_side.py)
def downs(seed, side, L=_sh.L):
    """A mown verge, then the grass of June, higher on the banks; hardly anything else. Rushes and a little water where a spring runs down to a bay. Gorse and hedges come from downs() in env_build.py."""
    r = np.random.default_rng(seed); out = []; x = 0
    k = [("tg", "ts", "stst", dict()), ("tt", "ts", "ssst", dict(bank=.15)), ("ttg", "st", "ttss", dict()), ("tt", "tt", "tsst", dict()), ("tt", "ss", "ssts", dict(bank=.25)), ("tg", "ts", "sstf", dict(sap=.12, bank=.15))]; p = np.array([4, 3, 3, 2, 2, 1.0]); p = p / p.sum()
    while x < L:
        n = min(L, x + int(r.integers(26, 64))); q = k[r.choice(len(k), p=p)]
        if side < 0 and any(x <= a < n for a in _N.SPRINGS): q = ("tt", "w", "wsst", dict(wet=.8))
        out.append((x, n, *q)); x = n
    return out


LEFT, RIGHT = downs(_N.PLANTS[0], -1), downs(_N.PLANTS[1], 1)
