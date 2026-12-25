
# ================================================================ a road through a quarry: white gravel that runs out into the floor of the pit (pipeline/dorset/setup.py puts this behind route.py of a road with QUARRY = True). SAND = no edge that is a step, as on the beach
import skye_relief as _rel
GRAVEL = SAND = QUARRY = True; WASH, PATCH = [], np.zeros((0, 5)); WIDE = 2.72; BANK = np.clip(_smooth(K, 16.0) * 3.6, -.055, .055)


def edge(s, side): return WIDE + .12 * fbm(s / 11.0, side * 3.3, 5, 3) + .07 * fbm(s / 1.5, side * 7.7, 6, 3)
def patch_sd(s, d): return np.full(np.broadcast(s, d).shape, 9.0)
def verge(s, d): s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); return 0 * s * d       # no ditch


def surface(s, d):
    """Gravel as in Finland (pipeline/finland/over_route.py), but no crown and no edge: two tracks that the wheels have swept firm, loose stones between and beside them, washboard, a few hollows with water after rain. dirt = how loose it lies there."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); ad = np.abs(d); over = ad - np.where(d < 0, edge(s, -1), edge(s, 1)); fade = 1 - sst(2.5, 3.1, ad)
    way = np.interp(s, S, _smooth(np.clip(K * 40, -.45, .45), 40.0)); x = d - way + .16 * fbm(s / 27, 0 * s, 47, 2); ax = np.abs(x); track = np.exp(-((ax - .80) / .40) ** 2); fine = fbm(s / .7, d / .6, 43, 2); wave = fbm(s / 2.9, d / 1.7, 42, 3)
    loose = np.clip(1 - 1.15 * track + .30 * wave + .22 * fbm(s / 6.0, d / .9, 48, 3) - .25 * (ax < .8) * (1 - track), 0, 1); loose = np.maximum(loose, sst(-.75, -.15, over + .25 * wave))
    z = -_i(s, BANK) * d + fade * (-.016 * track + .012 * np.exp(-(x / .30) ** 2) + .018 * np.exp(-((ad - 2.15) / .36) ** 2) * (.6 + .8 * vnoise(s / 5.5, np.sign(d) * 3., 46))) + .012 * wave + .005 * fine
    for at, half, k in _N.RIPPLE:
        m = np.abs(s - at) < half * 1.6
        if m.any(): q = np.exp(-((s[m] - at) / half) ** 4) * k; z[m] += .0085 * q * np.sin((s[m] + .25 * fbm(s[m] / 5, d[m] / 1.2, 49, 2)) * 2 * np.pi / .78) * (.55 + .45 * track[m])
    pool = np.zeros_like(z)
    for ps, pd, pl, pw, dep in POOL:
        m = np.abs(s - ps) < pl * 1.8
        if m.any(): q = ((s[m] - ps) / pl) ** 2 + ((d[m] - pd - .10 * np.sin(s[m] / 1.3)) / pw) ** 2; pool[m] = np.maximum(pool[m], dep * np.exp(-q * 1.1))
    z = z - pool; level = -_i(s, BANK) * d - .0215 + .006 * fbm(s / 17, d / 3, 61, 3) + .35 * np.minimum(pool, .02) - .050 * sst(-.6, -.1, over)
    return dict(z=z, over=over, patch=patch_sd(s, d), dirt=loose, water=np.where(over < .25, level - z, -.03), pool=pool, rut=track)


def nature(s, d, h, q):
    """What a wheel finds: loose dirt and softness, 0 .. 1. The floor of the quarry is nearly as firm as the road, only the turf of the plateau gives way."""
    a = np.abs(d); out = sst(2.7, 3.7, a); on = np.clip(q["dirt"], 0, 1); g = np.zeros(np.shape(s)); m = a > 3.5
    if m.any(): g[m] = _rel.green(xy(s[m], d[m]), a[m])
    return (.84 + .16 * on) * (1 - out) + .97 * out, .10 * on ** 2 * (1 - out) + (.13 + .25 * g) * out


POOL = list(_N.POOL)
