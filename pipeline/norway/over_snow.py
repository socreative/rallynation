

# ================================================================ winter: packed snow between two banks (pipeline/norway/setup.py puts this behind over_route.py for a road with WINTER)
GRAVEL = SAND = SNOW = True; WASH, PATCH, POOL = [], np.zeros((0, 5)), []; DEEP = _N.DEEP; _BANKS = np.array(_N.BANKS, float); _T0, _T1 = _N.TUNNEL
BANK = np.clip(_smooth(K, 16.0) * 3.0, -.045, .045)


def foot(s, side): return 2.98 + .17 * fbm(s / 13.0, side * 3.3, 5, 3) + .05 * fbm(s / 1.9, side * 7.7, 6, 2)                 # metres from the middle to where the bank begins
def edge(s, side): return foot(s, side) - .25
def patch_sd(s, d): return np.full(np.broadcast(s, d).shape, 9.0)
def roofed(s): return sst(-1.5, 5.0, np.minimum(s - _T0, _T1 - s))                                             # 1 in the tunnel: a little snow has blown in at its mouths


def bank_height(s, side):
    """Height of the ploughed bank over the road. No plough leaves it even: it comes and goes over a few metres, with a dip here and there."""
    h = np.where(side < 0, np.interp(s, _BANKS[:, 0], _BANKS[:, 1]), np.interp(s, _BANKS[:, 0], _BANKS[:, 2])); return h * (1 + .22 * fbm(s / 21.0, side * 4.1, 401, 3) + .12 * fbm(s / 4.2, side * 2.3, 402, 2))


def verge(s, d):
    """The bank and the snow behind it, the same for the road mesh and the land. Steep towards the road, where the blade has cut it, broken in lumps on top, and running out softly on the other side."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); side = np.where(d < 0, -1.0, 1.0); x = np.abs(d) - foot(s, side); z = np.zeros(s.shape); m = x > -.35
    if not m.any(): return z
    s, d, side, x = s[m], d[m], side[m], x[m]; h = bank_height(s, side); wide = .30 + .55 * h; lump = fbm(s / .85, d / .62, 403, 3); chip = fbm(s / .30, d / .26, 404, 2); x = x + .13 * lump * sst(-.1, .3, x)
    up = sst(-.10, wide, x); down = sst(wide + .12, wide + 1.0 + 1.1 * h, x); crest = up * (1 - down); o = h * up - (h - DEEP) * down + crest * (.085 * lump + .035 * chip) * np.clip(h / .7, .6, 1.4); z[m] = o * (1 - roofed(s)); return z


def sunk(s, d):
    """How much lower than it looks the snow carries a wheel: it gives way, the more of it the deeper."""
    return .74 * np.clip(verge(s, d), 0, None)


def surface(s, d):
    """Packed snow: two tracks that studs have polished to ice, loose snow between them and along the banks, long shallow bumps. dirt = how loose it lies there."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); ad = np.abs(d); over = ad - np.where(d < 0, edge(s, -1), edge(s, 1)); way = np.interp(s, S, _smooth(np.clip(K * 40, -.50, .50), 40.0)); x = d - way + .15 * fbm(s / 31, 0 * s, 47, 2); ax = np.abs(x)
    track = np.exp(-((ax - .79) / .34) ** 4); fine = fbm(s / .55, d / .5, 43, 2); wave = fbm(s / 3.4, d / 1.9, 42, 3); drift = fbm(s / 7.0, d / 1.1, 48, 3); fade = 1 - sst(2.2, 2.9, ad)
    loose = np.clip(.44 - .50 * track + .34 * drift + .42 * sst(1.6, 2.8, ad) + .16 * np.exp(-(x / .30) ** 2), 0, 1)
    z = -_i(s, BANK) * d + fade * (-.018 * track + .012 * np.exp(-(x / .27) ** 2) + .015 * np.exp(-((ax - 1.46) / .26) ** 2)) + .007 * wave + .004 * loose * fine + .012 * np.clip(drift, 0, 1) * loose
    t = np.minimum(s - _T0, _T1 - s); return dict(z=z, over=over, patch=np.clip(2.0 - t + .9 * fbm(s / 1.6, d / 1.1, 405, 3), -3.9, 3.9), dirt=loose, water=np.full(s.shape, -.05), pool=np.zeros(s.shape), rut=track)


def nature(s, d, h, q):
    """What a wheel finds: how loose the snow is, and how deep it stands in it, 0 .. 1. The foot of the bank already holds a wheel, a metre further on it is lost."""
    x = np.abs(d) - np.where(d < 0, foot(s, -1.0), foot(s, 1.0)); return np.clip(q["dirt"], 0, 1), np.clip(.05 * np.clip(q["dirt"], 0, 1) + sst(-.05, .95, x) * (1 - roofed(s)), 0, 1)
