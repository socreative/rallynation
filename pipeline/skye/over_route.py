# ================================================================ Skye: everything above again with the numbers of one of its roads (pipeline/skye/setup.py puts this behind the film's route.py)
import skye_shape as _sh
_N = _sh.ROAD; SEG = _sh.SEG; L = _sh.L; S = _sh.S; assert _sh.DS == DS


def _build():
    k = _sh.curvature(); h, x, y = _sh.line(k); cs, cz = np.array(_N.HEIGHT, float).T
    s2 = np.concatenate([-cs[:0:-1], cs, 2 * L - cs[-2::-1]]); z2 = np.concatenate([cz[:0:-1], cz, cz[-2::-1]]); t = np.arange(-400, L + 400 + DS / 2, DS); z = _smooth(np.interp(t, s2, z2), 60.0)[int(400 / DS):int(400 / DS) + len(S)]
    q = np.clip(np.minimum(S, L - S) / 40, 0, 1); z = z + q * (0.055 * np.sin(S / 5.3) * np.sin(S / 37.0) + 0.035 * np.sin(S / 2.9 + 1) * np.sin(S / 23.0 + 2))       # long-wave bumps the suspension feels
    for at, wide, high in _N.HUMPS: z = z + high * np.exp(-((S - at) / wide) ** 2)
    return k, h, x, y, z, np.clip(_smooth(k, 12.0) * 3.2, -0.055, 0.055)


K, HEAD, X, Y, Z, BANK = _build(); PATCH = _patches(); JUMP, WASH, POOL = _N.JUMP, list(_N.WASH), list(_N.POOL); JUMPS = getattr(_N, "JUMPS", None)                   # more than one that the co-driver reads out
# nothing stands beside the road: every "wood" begins behind the reach of the plants
ZONE = np.array([(s, 60, 60, .0, .0, .0, .5, .5) for s in (0, L / 2, L)], float); SLOPE = np.array(_N.SLOPE, float)
