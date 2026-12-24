
# ================================================================ Finland: a green summer wood (pipeline/finland/setup.py puts this behind the film's side_plan.py)
import skye_shape as _sh
_N = _sh.ROAD


def wood(seed, side, L=_sh.L):
    """Mown grass at the edge of the gravel, high grass and ferns on the bank, then blueberries and moss under the trees."""
    r = np.random.default_rng(seed); out = []; x = 0
    k = [("ttg", "ts", "sbtf", dict(young=.4, sap=.7, shrub=.6, birch=.5, bank=.25)), ("tg", "ss", "fsbb", dict(nearb=.35, sap=.8, birch=.7, bank=.35)), ("tt", "tb", "bbms", dict(near=.25, young=.5, rock=.35, bank=.4)), ("ttg", "st", "shbm", dict(rock=.6, young=.3, sap=.4, bank=.3)),
         ("tt", "sw", "ssfb", dict(wet=.7, shrub=.9, sap=.6)), ("tg", "sf", "ffsb", dict(birch=.9, nearb=.4, sap=.8, shrub=.6, bank=.2)), ("ttt", "th", "hbbm", dict(near=.2, rock=.3, young=.4, bank=.45))]; p = np.array([4, 3, 3, 2, 1.2, 3, 2]); p = p / p.sum()
    while x < L:
        n = min(L, x + int(r.integers(20, 52))); q = k[r.choice(len(k), p=p)]
        if any(a <= (x + n) / 2 < b and side == c for a, b, c in _N.MEADOW): q = ("ttg", "ts", "ssst", dict(shrub=.5, birch=.5, sap=.3))
        out.append((x, n, *q)); x = n
    return out


LEFT, RIGHT = wood(_N.PLANTS[0], -1), wood(_N.PLANTS[1], 1); SOLO = list(_N.SOLO)
TAPES, BOARDS, SIGNS, STACKS = _N.TAPES, _N.BOARDS, _N.SIGNS, []; CULVERTS = [(s + more, side) for more, _ in _N.PLAN for s, side in CULVERTS]
