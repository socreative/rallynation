
# ================================================================ Skye: moor instead of wood (pipeline/skye/setup.py puts this behind the film's side_plan.py)
import skye_shape as _sh
_N = _sh.ROAD


def moor(seed, side, L=_sh.L):
    """Moor grass above all, with rust bracken on the banks, heather on the dry humps, wet flushes and stones."""
    r = np.random.default_rng(seed); out = []; x = 0
    k = [("tg", "ts", "ssssk", dict(rock=.5)), ("tt", "sw", "sssw", dict(wet=.8, rock=.2)), ("gt", "sh", "shsh", dict(rock=1.1, bank=.25)), ("tg", "sk", "kksks", dict(rock=.4, bank=.15)), ("ug", "ts", "ssst", dict(rock=.3)), ("ts", "ss", "ssshk", dict(rock=.7)), ("tt", "w", "swsw", dict(wet=1, rock=.3))]; p = np.array([4, 2, 2, 2, 1, 3, 1.5]); p = p / p.sum()
    while x < L: n = min(L, x + int(r.integers(22, 58))); out.append((x, n, *k[r.choice(len(k), p=p)])); x = n
    return out


LEFT, RIGHT = moor(_N.PLANTS[0], -1), moor(_N.PLANTS[1], 1)


def _trees():
    """The few trees of a moor: birches and rowans in the shelter of a burn, two storm-bent pines."""
    r = np.random.default_rng(12); q = []
    for s0, d0, n, w in _N.BIRCHES:
        for i in range(n): q.append(("birch", float(np.clip(s0 + r.normal(0, w), 5, _sh.L - 5)), float(d0 + np.sign(d0) * abs(r.normal(0, w * .6))), float(r.uniform(.55, .85)), float(r.uniform(0, 360)), int(r.integers(0, 4))))
    for s, d in _N.PINES: q.append(("pine", float(s), float(d), .72, float(r.uniform(0, 360)), int(r.integers(0, 2))))
    for s, d in _N.ROWANS: q.append(("rowan", float(s), float(d), .8, float(r.uniform(0, 360)), 0))
    return q + _N.WOOD


SOLO = _trees()
TAPES, BOARDS, SIGNS, STACKS = _N.TAPES, _N.BOARDS, _N.SIGNS, []; CULVERTS = [(s + more, side) for more, _ in _N.PLAN for s, side in CULVERTS]
