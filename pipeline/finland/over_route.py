# ================================================================ Finland: everything above again with the numbers of one of its roads, and gravel instead of tarmac (pipeline/finland/setup.py puts this behind the film's route.py)
import skye_shape as _sh
_N = _sh.ROAD; SEG = _sh.SEG; L = _sh.L; S = _sh.S; assert _sh.DS == DS
GRAVEL = True


def _build():
    k = _sh.curvature(); h, x, y = _sh.line(k); cs, cz = np.array(_N.HEIGHT, float).T
    s2 = np.concatenate([-cs[:0:-1], cs, 2 * L - cs[-2::-1]]); z2 = np.concatenate([cz[:0:-1], cz, cz[-2::-1]]); t = np.arange(-400, L + 400 + DS / 2, DS); z = _smooth(np.interp(t, s2, z2), 56.0)[int(400 / DS):int(400 / DS) + len(S)]
    q = np.clip(np.minimum(S, L - S) / 40, 0, 1); z = z + q * (.060 * np.sin(S / 5.3) * np.sin(S / 37.0) + .040 * np.sin(S / 2.9 + 1) * np.sin(S / 23.0 + 2))       # long waves that the suspension feels
    for at, wide, high in _N.HUMPS: z = z + high * np.exp(-((S - at) / wide) ** 2)
    return k, h, x, y, z, np.clip(_smooth(k, 16.0) * 4.2, -.062, .062)


K, HEAD, X, Y, Z, BANK = _build(); PATCH = np.zeros((0, 5)); JUMP, WASH, POOL = _N.JUMP, [], list(_N.POOL); JUMPS = getattr(_N, "JUMPS", None)
ZONE = np.array(_N.ZONE, float); SLOPE = np.array(_N.SLOPE, float); WIDE = 2.98                    # half of the gravel. HALF_W stays what it is: ditch and verge are measured from there


def edge(s, side): return WIDE + .12 * fbm(s / 11.0, side * 3.3, 5, 3) + .07 * fbm(s / 1.5, side * 7.7, 6, 3)
def patch_sd(s, d): return np.full(np.broadcast(s, d).shape, 9.0)


def surface(s, d):
    """Gravel: a crown, two tracks that the wheels have swept firm and smooth, loose stones between them and along both edges, washboard where cars brake, a few potholes with water. dirt = how loose it lies there, 0 = swept firm .. 1."""
    s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float)); ad = np.abs(d); over = ad - np.where(d < 0, edge(s, -1), edge(s, 1))
    way = np.interp(s, S, _smooth(np.clip(K * 40, -.45, .45), 40.0)); x = d - way + .16 * fbm(s / 27, 0 * s, 47, 2); ax = np.abs(x)                      # the swept tracks cut the corners a little
    track = np.exp(-((ax - .80) / .40) ** 2); fine = fbm(s / .7, d / .6, 43, 2); wave = fbm(s / 2.9, d / 1.7, 42, 3)
    loose = np.clip(1 - 1.15 * track + .30 * wave + .22 * fbm(s / 6.0, d / .9, 48, 3) - .25 * (ax < .8) * (1 - track), 0, 1); loose = np.maximum(loose, sst(-.75, -.15, over + .25 * wave))
    z = -.030 * np.sqrt(ad * ad + .30) - _i(s, BANK) * d - .016 * track + .012 * np.exp(-(x / .30) ** 2) + .020 * np.exp(-((ad - 2.35) / .38) ** 2) * (.6 + .8 * vnoise(s / 5.5, np.sign(d) * 3., 46))
    z += .011 * wave + .005 * fine
    for at, half, k in _N.RIPPLE:
        m = np.abs(s - at) < half * 1.6
        if m.any(): q = np.exp(-((s[m] - at) / half) ** 4) * k; z[m] += .0085 * q * np.sin((s[m] + .25 * fbm(s[m] / 5, d[m] / 1.2, 49, 2)) * 2 * np.pi / .78) * (.55 + .45 * track[m])
    pool = np.zeros_like(z)
    for ps, pd, pl, pw, dep in POOL:
        m = np.abs(s - ps) < pl * 1.8
        if m.any(): q = ((s[m] - ps) / pl) ** 2 + ((d[m] - pd - .10 * np.sin(s[m] / 1.3)) / pw) ** 2; pool[m] = np.maximum(pool[m], dep * np.exp(-q * 1.1))
    z -= pool + np.clip(over, 0, 9) * .055 * sst(0, .5, over) + .012 * sst(-.12, .08, over)
    level = -.030 * np.sqrt(ad * ad + .30) - _i(s, BANK) * d - .0215 + .006 * fbm(s / 17, d / 3, 61, 3) + .35 * np.minimum(pool, .02) - .050 * sst(-.6, -.1, over)
    return dict(z=z, over=over, patch=patch_sd(s, d), dirt=loose, water=np.where(over < .25, level - z, -.03), pool=pool, rut=track)

