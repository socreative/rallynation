
# ================================================================ a road over the beach: sand from edge to edge (pipeline/dorset/setup.py puts this behind route.py of a road with SAND = True)
import skye_relief as _rel
GRAVEL = SAND = True; SEA_LEVEL = _rel.SEA; WASH, PATCH = [], np.zeros((0, 5)); WIDE = 3.24; _dune = lambda s: np.interp(s, *np.array(_N.DUNES, float).T)
BANK = np.clip(_smooth(K, 16.0) * 3.0, -.045, .045) - .030 * (1 - _dune(S)) * np.clip(np.minimum(S, L - S) / 60, 0, 1)                      # the beach falls towards the sea, on the left


def edge(s, side): return WIDE + .05 * fbm(s / 11.0, side * 3.3, 5, 3)                                         # no edge that one sees: the road mesh dives into the beach at 3 m
def patch_sd(s, d): return np.full(np.broadcast(s, d).shape, 9.0)
def verge(s, d): s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); return 0 * s * d       # no ditch


def above(s): return _i(s, Z) - SEA_LEVEL                                                                      # metres that the road lies above the sea
def dryness(s, d): return sst(.75, 2.1, above(s) + .030 * np.clip(d, -4, 4) + .30 * fbm(s / 31, d / 14, 44, 2))   # 0 = the firm wet sand that the tide has left, 1 = loose and pale


def surface(s, d):
    """Sand: two tracks that the cars before have pressed firm, a low ridge between them and beside them, ripples. Near the water it is flat and firm, in the dunes deep and loose. dirt = how loose it lies there."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); ad = np.abs(d); over = ad - np.where(d < 0, edge(s, -1), edge(s, 1)); dry = dryness(s, d)
    way = np.interp(s, S, _smooth(np.clip(K * 46, -.55, .55), 40.0)); x = d - way + .16 * fbm(s / 27, 0 * s, 47, 2); ax = np.abs(x); track = np.exp(-((ax - .80) / .36) ** 4); fine = fbm(s / .55, d / .5, 43, 2); wave = fbm(s / 3.4, d / 1.9, 42, 3); fade = 1 - sst(2.4, 3.1, ad)
    loose = np.clip(.30 + .55 * dry - .42 * track + .22 * wave * dry + .16 * fbm(s / 6.0, d / .9, 48, 3), 0, 1); deep = .010 + .030 * dry
    z = -_i(s, BANK) * d - deep * track * fade + .42 * deep * fade * (np.exp(-(x / .26) ** 2) + .8 * np.exp(-((ax - 1.48) / .24) ** 2)) + (.006 + .014 * dry) * wave + (.0015 + .0045 * dry * (1 - track)) * fine
    for at, half, k in _N.RIPPLE:
        m = np.abs(s - at) < half * 1.6
        if m.any(): q = np.exp(-((s[m] - at) / half) ** 4) * k; z[m] += .0090 * q * np.sin((s[m] + .25 * fbm(s[m] / 5, d[m] / 1.2, 49, 2)) * 2 * np.pi / .92) * (.55 + .45 * track[m])
    pool = np.zeros_like(z)
    for ps, pd, pl, pw, dep in POOL:
        m = np.abs(s - ps) < pl * 1.9
        if m.any() and pw > 5: w = pl * (1 - .47 * sst(.4, 3.1, ad[m])) + .55 * fbm(d[m] / 1.7, np.sign(s[m] - ps) * 7.0, 141, 3); q = ((s[m] - ps) / w) ** 2; pool[m] = np.maximum(pool[m], dep * np.exp(-q * q * 1.1)); continue        # the ford: as wide as the stream at the edges, wider where the cars go through
        if m.any(): q = ((s[m] - ps - .30 * np.sin(d[m] / 1.7 + ps)) / pl) ** 2 + ((d[m] - pd - .10 * np.sin(s[m] / 1.3)) / pw) ** 2; pool[m] = np.maximum(pool[m], dep * np.exp(-q * q * 1.1))
    z = z - pool; level = -_i(s, BANK) * d - .020 - .020 * (pool > .05); return dict(z=z, over=over, patch=patch_sd(s, d), dirt=loose, water=np.where(pool > .004, level - z, -.03 - .02 * dry), pool=pool, rut=track)


def nature(s, d, h, q):
    """What a wheel finds: loose dirt and softness, 0 .. 1. h = height of the ground above the road's centre. On the line of the cars it is firm, beside it the wet sand carries, the dry one does not, and the dunes least of all."""
    a = np.abs(d); up = _i(s, Z) + h - SEA_LEVEL + .22 * fbm(s / 9, d / 5, 45, 2); dry = sst(.8, 2.0, up); out = sst(2.5, 3.6, a); on = np.clip(q["dirt"], 0, 1)
    soft = (.02 + .30 * dry * on) * (1 - out) + (.13 + .33 * dry + .16 * _dune(s) * dry) * out; return np.clip(.74 + .26 * np.maximum(on, dry), 0, 1), soft


POOL = list(_N.POOL)
