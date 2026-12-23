
# ================================================================ Skye: moor instead of wood (pipeline/skye/setup.py puts this behind the film's side_plan.py)
def moor(seed, side, L=1604):
    """Moor grass above all, with rust bracken on the banks, heather on the dry humps, wet flushes and stones."""
    r = np.random.default_rng(seed); out = []; x = 0
    k = [("tg", "ts", "ssssk", dict(rock=.5)), ("tt", "sw", "sssw", dict(wet=.8, rock=.2)), ("gt", "sh", "shsh", dict(rock=1.1, bank=.25)), ("tg", "sk", "kksks", dict(rock=.4, bank=.15)), ("ug", "ts", "ssst", dict(rock=.3)), ("ts", "ss", "ssshk", dict(rock=.7)), ("tt", "w", "swsw", dict(wet=1, rock=.3))]; p = np.array([4, 2, 2, 2, 1, 3, 1.5]); p = p / p.sum()
    while x < L: n = min(L, x + int(r.integers(22, 58))); out.append((x, n, *k[r.choice(len(k), p=p)])); x = n
    return out


LEFT, RIGHT = moor(3, -1), moor(4, 1)


def _trees():
    """The few trees of a moor: birches and rowans in the shelter of a burn, two storm-bent pines."""
    r = np.random.default_rng(12); q = []
    for s0, d0, n, w in ((372, -34, 7, 9), (1024, 38, 8, 10), (1306, -30, 6, 8), (705, 46, 5, 7)):
        for i in range(n): q.append(("birch", float(np.clip(s0 + r.normal(0, w), 5, 1599)), float(d0 + np.sign(d0) * abs(r.normal(0, w * .6))), float(r.uniform(.55, .85)), float(r.uniform(0, 360)), int(r.integers(0, 4))))
    for s, d in ((236, 52), (1168, -47)): q.append(("pine", float(s), float(d), .72, float(r.uniform(0, 360)), int(r.integers(0, 2))))
    for s, d in ((352, -17), (384, -20), (1012, 19), (1290, -18), (620, 15)): q.append(("rowan", float(s), float(d), .8, float(r.uniform(0, 360)), 0))
    return q + [("root_plate", 1040.0, 47.0, .9, 40.0, 0), ("stump", 1030.0, 31.0, 1.0, 0.0, 0), ("log", 366.0, -29.0, 1.0, 70.0, 1)]


SOLO = _trees()
TAPES = [(546, 604, 6.4), (1094, 1146, -6.2), (1180, 1246, 6.4), (765, 812, -6.2)]                        # the same places as in move.py
BOARDS = [(734, -3.6, 1), (1097, -3.6, 1), (578, 3.6, -1), (1188, 3.6, -1), (222, 3.6, -1)]; STACKS = []; SIGNS = [("pass", 300, 3.7), ("bend", 505, 3.7)]
