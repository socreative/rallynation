
# ================================================================ Norway: the wood of Trollvei below, the fell above it (pipeline/norway/setup.py puts this behind pipeline/skye/over_side.py)
def slopes(seed, side, L=_sh.L):
    """In the wood blueberries, ferns and moss, birches at the edge and stones; where it gets thin heather and straw; above the last trees the short plants of the fell and more stones."""
    r = np.random.default_rng(seed); out = []; x = 0
    low = [("tl", "bm", "mbl", dict(near=.35, young=.8, bank=.35, birch=.7)), ("tt", "fk", "kfmb", dict(birch=1.5, sap=1.2, shrub=.9, nearb=.6)), ("tg", "mh", "hbmh", dict(rock=2.0, young=.7, bank=.4, rowan=.25)), ("ttg", "st", "sshk", dict(shrub=1.0, birch=1.1, sap=1.0, rock=.5)), ("tm", "mb", "bmfl", dict(near=.4, rock=.9, bank=.45, young=.5)), ("tt", "w", "wskb", dict(wet=.9, birch=.8, shrub=.9, sap=.6)), ("gt", "hs", "hsbk", dict(rock=1.4, birch=.8, shrub=.7, rowan=.4))]
    high = [("tg", "th", "hshk", dict(rock=1.2)), ("gt", "sh", "hshb", dict(rock=2.2, bank=.2)), ("tt", "ts", "sshm", dict(rock=.9)), ("ug", "hs", "hhsk", dict(rock=1.8)), ("ts", "w", "swsh", dict(wet=.8, rock=.6)), ("tg", "hm", "hmsh", dict(rock=2.6, bank=.15))]
    pl, ph = np.array([4, 4, 3, 3, 3, 2, 2.5]), np.array([3, 3, 2.5, 2, 1.2, 2]); pl, ph = pl / pl.sum(), ph / ph.sum()
    while x < L:
        n = min(L, x + int(r.integers(20, 52))); up = r.random() < np.interp((x + n) / 2, (1750, 2250), (0, 1)); q = high[r.choice(len(high), p=ph)] if up else low[r.choice(len(low), p=pl)]; o = dict(q[3])
        if side < 0 and x < 1000: o = {k: v * (.45 if k in ("near", "nearb", "birch", "young", "shrub", "sap") else 1) for k, v in o.items()}                              # the side of the fjord stays open
        out.append((x, n, *q[:3], o)); x = n
    return out


LEFT, RIGHT = slopes(_N.PLANTS[0], -1), slopes(_N.PLANTS[1], 1); SOLO = list(_N.SOLO)
