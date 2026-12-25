"""The land around a road in Dorset, out to 7 km: chalk downs that end at the sea in white cliffs, a narrow beach below them, stacks in front of the headlands.
   python relief.py [map.png] -> RELIEF, or BUILD_DIR/<road>/relief.npz (heights are formulas here; the file only keeps the run of the water for hills.py)

It answers the same questions as pipeline/skye/relief.py and stands in its place: relief() is added to the land beside the road (env_build.py), coast() cuts it off at the sea, dry() takes away the plants that would hang in the air."""
import os, sys
import numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree
import shape
BUILD = os.path.join(os.environ.get("BUILD_DIR", "build"), os.path.basename(os.environ["SKYE_ROAD"])[:-3]); FILE = os.environ.get("RELIEF") or os.path.join(BUILD, "relief.npz")
SIZE, MID = 14000.0, np.array(shape.ROAD.MIDDLE); SEA = -6.0; FLOOR = 34.0                                       # FLOOR: height of the land far from the road, before its hills
SUNS = (shape.ROAD.SUN,) * 2                                                             # azimuth and elevation as in src/game/stage.ts: one sun for the whole road, over the sea behind the driver
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_h, _x, _y = shape.line(shape.curvature()); ROAD = np.stack([_x, _y], 1); END = (ROAD[-1], np.array([np.sin(_h[-1]), np.cos(_h[-1])]))
_im = ROAD[-1200:] - 2 * ((ROAD[-1200:] - END[0]) @ END[1])[:, None] * END[1]; ALL = np.concatenate([ROAD[:1200] * [1, -1], ROAD, _im])                                     # with 300 m of the mirrored road behind both ends
_tree = cKDTree(ALL[::4]); RIDGE = shape.ROAD.RIDGE; EDGE = None


def noise(x, y, seed):
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - ix, y - iy; fx, fy = fx ** 3 * (fx * (fx * 6 - 15) + 10), fy ** 3 * (fy * (fy * 6 - 15) + 10)
    def h(a, b): q = (a * 374761393 + b * 668265263 + seed * 2246822519) & 0xFFFFFFFF; q = ((q ^ (q >> 13)) * 1274126177) & 0xFFFFFFFF; return (q ^ (q >> 16)) / 4294967295.0 * 2 - 1
    return (h(ix, iy) * (1 - fx) + h(ix + 1, iy) * fx) * (1 - fy) + (h(ix, iy + 1) * (1 - fx) + h(ix + 1, iy + 1) * fx) * fy


def fbm(x, y, seed, oct=4, gain=.5):
    v, a, t = 0, 1.0, 0
    for o in range(oct): v = v + a * noise(x, y, seed + 17 * o); t += a; a *= gain; x, y = x * 2.03 + 5.7, y * 2.03 + 9.1
    return v / t


def segment(X, Y, a, b): a, b = np.array(a, float), np.array(b, float); v = b - a; u = np.clip(((X - a[0]) * v[0] + (Y - a[1]) * v[1]) / (v @ v), 0, 1); return np.hypot(X - a[0] - u * v[0], Y - a[1] - u * v[1])


def lately(f):
    """Several questions about the same points come one after the other: the last answer is kept."""
    last = {}
    def g(P):
        k = (len(P), P[:1].tobytes(), P[len(P) // 2:len(P) // 2 + 1].tobytes(), P[-1:].tobytes())
        if last.get("k") != k: last.update(k=k, v=f(P))
        return last["v"]
    return g


def away(P): return _tree.query(P, workers=-1)[0]


# ---------------------------------------------------------------- the coast
@njit(cache=True, parallel=True)
def within(ring, x, y):
    """Which points lie inside a closed line."""
    o = np.zeros(len(x), np.bool_); n = len(ring)
    for i in prange(len(x)):
        k = False; j = n - 1
        for q in range(n):
            if (ring[q, 1] > y[i]) != (ring[j, 1] > y[i]) and x[i] < (ring[j, 0] - ring[q, 0]) * (y[i] - ring[q, 1]) / (ring[j, 1] - ring[q, 1]) + ring[q, 0]: k = not k
            j = q
        o[i] = k
    return o


def _line():
    q = shape.ROAD.SHORE
    if "near" in q: p = np.array(q["near"], float)
    else: s, d = np.array(q["along"], float).T; t = np.arange(s[0], s[-1] + 1, 6.0); d = np.interp(t, s, d); h = np.interp(t, shape.S, _h); p = np.stack([np.interp(t, shape.S, _x) + d * np.cos(h), np.interp(t, shape.S, _y) - d * np.sin(h)], 1)
    def even(p, step): l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); u = np.linspace(0, l[-1], max(2, int(l[-1] / step))); return np.stack([np.interp(u, l, p[:, k]) for k in (0, 1)], 1)
    p = even(p, 6.0)
    for _ in range(30): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    if hasattr(shape.ROAD, "BEACH"): m, n = 264, len(p); near = even(p, 1.0); a, b = near[m:0:-1] * [1, -1], near[-2:-m - 2:-1]; p = np.concatenate([even(a, 6.0), p, even(b - 2 * ((b - END[0]) @ END[1])[:, None] * END[1], 6.0)])     # beside a beach road the shore, too, goes on as a mirror image
    far = [even(np.array(a, float), 12.0) for a in ([*q["south"], tuple(p[0])], [tuple(p[-1]), *q["north"]])]
    for f in far:
        for _ in range(60): f[1:-1] = (f[:-2] + 2 * f[1:-1] + f[2:]) / 4
    land = np.concatenate([far[0], p, far[1]]); ring = np.concatenate([land, [[shape.ROAD.FAR_SEA, land[-1, 1]], [shape.ROAD.FAR_SEA, land[0, 1]]]]); return ring, cKDTree(even(land, 3.0))


WATER = _line(); WATER_LEVEL = SEA


@lately
def shore(P):
    """Metres to the water line, < 0 = in the sea. Buttresses and gullies: the line wanders, in the cliff more than on the beach."""
    x, y = P[:, 0], P[:, 1]; return np.where(within(WATER[0], x, y), -1, 1) * WATER[1].query(P, workers=-1)[0]


def cliff(P, e=None):
    """Height of the ground that the sea has left: beach, a little scree, the wall. Everything of the land above it is gone."""
    e = shore(P) if e is None else e; x, y = P[:, 0], P[:, 1]; near = np.abs(e) < 160; w = np.zeros(len(P)); q = P[near]; a, b = q[:, 0], q[:, 1]
    w[near] = 7.0 * fbm(a / 64, b / 64, 61, 2) + 6.0 * np.abs(fbm(a / 27, b / 27, 62, 3)) + 1.6 * fbm(a / 7.5, b / 7.5, 63, 2); wide = 12 + 5 * fbm(x / 260, y / 260, 64, 2)                    # width of the beach
    f = e - wide - w; up = .085 * np.clip(e, -400, wide) + 1.05 * np.clip(f + 5, 0, 5) + 3.4 * np.clip(f, 0, None); ledge = np.where(near & (f > 0), 1.5 * np.sin(up / 5.2 + 2.2 * noise(x / 45, y / 45, 65)), 0); return SEA + up + ledge * sst(0, 6, f), f


def coast(P, z, D):
    """The land ends at the cliff. Close to the road nothing changes."""
    near = shore(P); k = near < 260
    if D is not None: k &= D > 11
    if not k.any(): return z
    wall, _ = cliff(P[k], near[k]); wall = wall + (0 if D is None else 60 * sst(20, 11, D[k])); wall = np.maximum(wall, SEA - 16); t = 2.4; m = np.minimum(z[k], wall); h = np.clip(1 - np.abs(z[k] - wall) / t, 0, 1); z = np.array(z, float); z[k] = m - h * h * t / 4
    return z


def dry(q):
    """One class of plants without those that would hang in the wall or stand on the beach."""
    P = q["p"][:, :2].astype(float); e = shore(P); k = np.ones(len(P), bool); n = e < 200; k[n] = cliff(P[n], e[n])[0] > q["p"][n, 2] + 1.2; return {a: v[k] for a, v in q.items()}


# ---------------------------------------------------------------- the downs
def share(D): return sst(30, 330, D)


def relief(P, D=None):
    """Metres that the land lies above the road's own ground at P (n, 2). D = distance from the road. Old round hills without edges, and dry valleys through them."""
    D = away(P) if D is None else D; x, y = P[:, 0], P[:, 1]; a = sst(25, 240, D); b = sst(150, 700, D); wx, wy = 160 * fbm(x / 900, y / 900, 11, 2), 160 * fbm(x / 900 + 30, y / 900, 12, 2)
    d = np.min([segment(x + wx, y + wy, p, q) for p, q in zip(RIDGE[:-1], RIDGE[1:])], 0); back = 96 * np.exp(-(d / 330) ** 2) * (1 + .30 * fbm(x / 700, y / 700, 13, 3)); second = 120 * np.exp(-(np.abs(x + .28 * y + 2600 + 3 * wx) / 620) ** 2) * (1 + .4 * fbm(x / 1100, y / 1100, 14, 3))
    low = np.zeros(len(P))
    for p, q, wide, deep in shape.ROAD.VALLEYS: low = np.maximum(low, deep * np.exp(-(segment(x + .35 * wx, y + .35 * wy, p, q) / (wide * (1 + .25 * fbm(x / 300, y / 300, 16, 2)))) ** 2))
    return a * (5.0 * fbm(x / 210, y / 210, 31, 2) + 1.5) + b * (22 * fbm((x + wx) / 1250, (y + wy) / 1250, 33, 3) + 6) + sst(60, 420, D) * back * (1 - low) + sst(700, 1500, D) * second


def height(P):
    """Height of the road around a point, smooth between its bends (as `base` of env_build.py), for the picture."""
    c = ROAD[::80]; z = np.interp(np.arange(0, len(ROAD), 80) * shape.DS, *np.array(shape.ROAD.HEIGHT, float).T); o = np.empty(len(P))
    for a in range(0, len(P), 20000): d = ((P[a:a + 20000, None] - c[None]) ** 2).sum(-1); m = d.min(1, keepdims=True); w = np.exp(-(d - m) / (2 * (.45 ** 2 * m + 9))); o[a:a + 20000] = (w @ z) / w.sum(1)
    return o


# ================================================================ a road on the beach itself (ROAD.BEACH): sand down to the water, dunes, and golden cliffs behind
if hasattr(shape.ROAD, "BEACH"):
    from scipy.ndimage import map_coordinates
    _B, _DU, _FAR = np.array(shape.ROAD.BEACH, float), np.array(shape.ROAD.DUNES, float), (26.0, 36.0, 2.6)                      # width, height and steepness of the coast far from the road
    _g0 = ALL.min(0) - 460; _gn = ((ALL.max(0) + 460 - _g0) / 12).astype(int) + 1

    def _field():
        """The place along the road that a point of the land belongs to, smooth between the bends and the same on both sides of an end."""
        c = ALL[::40]; s = np.concatenate([shape.S[:1200], shape.S, shape.S[-1200:]])[::40]; P = np.stack(np.meshgrid(*(_g0[k] + 12 * np.arange(_gn[k]) for k in (0, 1)), indexing="ij"), -1).reshape(-1, 2); o = np.empty(len(P))
        for a in range(0, len(P), 20000): d = ((P[a:a + 20000, None] - c[None]) ** 2).sum(-1); m = d.min(1, keepdims=True); w = np.exp(-(d - m) / (2 * (.33 ** 2 * m + 16))); o[a:a + 20000] = (w @ s) / w.sum(1)
        return o.reshape(_gn)

    _S = _field(); along = lambda P: map_coordinates(_S, ((P - _g0) / 12).T, order=1, mode="nearest")
    _path = np.array([ROAD[int(s / shape.DS)] + d * np.array([np.cos(_h[int(s / shape.DS)]), -np.sin(_h[int(s / shape.DS)])]) for s, d in shape.ROAD.STREAM])
    def stream(P): return np.min([segment(P[:, 0], P[:, 1], a, b) for a, b in zip(_path[:-1], _path[1:])], 0)
    def sand(e): return SEA + .055 * np.clip(e, -400, 14) + .036 * np.clip(e - 14, 0, None)                                       # the beach: steeper where the waves run up

    def strand(P, e, D):
        """Beach, scree, wall and the edge of the land above, without the road. e = metres to the water."""
        x, y = P[:, 0], P[:, 1]; s = along(P); far = sst(300, 800, D); wide, top, steep = (np.interp(s, _B[:, 0], _B[:, k]) * (1 - far) + _FAR[k - 1] * far for k in (1, 2, 3)); hard = sst(.9, 2.6, steep)
        w = hard * (2.6 * fbm(x / 58, y / 58, 61, 2) + 5.6 * np.abs(fbm(x / 23, y / 23, 62, 3)) + 1.9 * fbm(x / 8.5, y / 8.5, 63, 2)) + (1 - hard) * 9 * fbm(x / 40, y / 40, 66, 2); f = e - wide - w; heap = hard * (1.6 + 5.5 * np.clip(fbm(x / 34, y / 34, 67, 2) + .12, 0, 1))
        wall = sand(np.minimum(e, wide + w)) + .85 * np.clip(f + heap, 0, heap) + steep * np.clip(f, 0, None) + hard * 1.1 * np.sin(np.clip(f, 0, None) * steep / 5.6 + 2.0 * noise(x / 45, y / 45, 65)) * sst(0, 4, f); hill = SEA + top * (1 + .10 * hard * fbm(x / 70, y / 70, 68, 2)) + .06 * np.clip(f, 0, 160) + 1.6 * fbm(x / 26, y / 26, 69, 2) * sst(0, 30, f)
        for cx, cy, wide_, more in shape.ROAD.CAPE: hill = hill + more * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / wide_ ** 2)
        return wall, hill, f, s, hard

    def coast(P, z, D):
        """The land of a beach road. z = the land as it follows the road; it stays under the road and between the dunes, and far inland."""
        D = away(P) if D is None else D; e = shore(P); o = np.where(e < -380, SEA - 16, z); k = (e >= -380) & ((e < 330) | (D < 900))
        if k.any(): o[k] = _coast(P[k], z[k], D[k], e[k])
        return o

    def _coast(P, z, D, e):
        wall, hill, f, s, hard = strand(P, e, D); x, y = P[:, 0], P[:, 1]; hill = hill + relief(P, D); inland = sst(420, 900, D) * sst(60, 260, e); hill = hill * (1 - inland) + z * inland
        t = 2.6; h = np.clip(1 - np.abs(wall - hill) / t, 0, 1); T = np.minimum(wall, hill) - h * h * t / 4
        du = np.interp(s, _DU[:, 0], _DU[:, 1]) * sst(150, 60, D) * sst(18, 46, e); r = 1 - np.abs(fbm(x / 21, y / 21, 71, 3)) * 2.4; r2 = 1 - np.abs(fbm(x / 6.5, y / 6.5, 72, 2)) * 2; heap = (2.7 * np.clip(r, -.2, 1) ** 2 + .42 * np.clip(r2, 0, 1)) * sst(5, 15, D) * (1 - .55 * sst(60, 18, e)) - .5 * sst(4.4, 6, D) * sst(9, 6, D)
        T = np.maximum(T, T * (1 - du) + (z + heap) * du); u = sst(4.6, 11, D); o = z * (1 - u) + T * u; c = stream(P); m = (c < 7) & (D > 3.9)
        if m.any(): o[m] -= (.10 + .30 * sst(4.5, 10, D[m]) * sst(-16, 6, e[m])) * np.exp(-(c[m] / (1.9 + .5 * noise(x[m] / 5, y[m] / 5, 73))) ** 4) * sst(3.9, 4.5, D[m]) * sst(-8, 2, e[m])
        return np.maximum(o, SEA - 16)

    CLIFFS = True                                                                                                # the beach is that of the land beside the road alone, the water lies flat (pipeline/skye/hills.py)
    def green(P, D):
        """Where grass grows, 0 .. 1: on the land above the cliff, thinly between the dunes and behind them."""
        e = shore(P); wall, hill, f, s, hard = strand(P, e, D); x, y = P[:, 0], P[:, 1]; n = fbm(x / 13, y / 13, 76, 3); du = np.interp(s, _DU[:, 0], _DU[:, 1]) * sst(26, 44, e) * sst(4.6, 8, D + 3 * n)
        return np.maximum(sst(-1.2, .6, wall - hill) * sst(2, 6, f) * hard + (1 - hard) * sst(-2, 16, f + 14 * n), du * sst(-.12, .30, fbm(x / 9, y / 9, 74, 2) + .5 * fbm(x / 2.6, y / 2.6, 75, 2)) * .85)

    def wet(P, D): return np.exp(-(stream(P) / 1.55) ** 6) * sst(3.4, 4.2, D)                                                    # where the stream runs beside the road

    def dry(q, name=""):
        """One class of plants without those on the beach and in the wall. In the dunes marram stands in clumps, everything else is rare."""
        P = q["p"][:, :2].astype(float); z = q["p"][:, 2]; D = away(P); e = shore(P); wall, hill, f, s, hard = strand(P, e, D); x, y = P[:, 0], P[:, 1]; r = np.random.default_rng(31); up = (f > 3) & (wall > z + 1.0); du = np.interp(s, _DU[:, 0], _DU[:, 1]); lump = fbm(x / 9, y / 9, 74, 2) + .5 * fbm(x / 2.6, y / 2.6, 75, 2)
        much = dict(grass_tall=1.0, sedge=.5, grass_short=.30, stone=.012, stick=.10, boulder=0, shrub=1).get(name, .02); k = r.random(len(P)) < du * much * sst(-.16, .12, lump) * sst(24, 40, e) * sst(4.3, 6.5, D + 2.0 * lump) * (hard < .5); k |= up & (hard > .5) & (D > 14); return {a: v[k] for a, v in q.items()}


# ================================================================ a road through a quarry (ROAD.PITS): pits with benches in the flat top of the coast, ramps that lead down into them, heaps of waste, a pool
if hasattr(shape.ROAD, "PITS"):
    _G = shape.ROAD; CLIFFS = True; WALL, BANKS = 5.2, .78                                                       # how steep the rock is cut, and how the banks of loose stone lie

    def _road():
        """The road and its images behind both ends as short pieces: x, y, height."""
        s, z = np.array(_G.HEIGHT, float).T; z = shape.smooth(np.interp(shape.S, s, z), 60.0); z = np.concatenate([z[:1200], z, z[-1200:]]); return np.c_[ALL, z][::12]
    _way = _road()

    @njit(cache=True, parallel=True)
    def reach(way, x, y, w, cut, fill, far):
        """How high and how low the ground may lie beside the road: from its edge rock goes up as a wall, a bank of loose stone goes down. Every piece of the road has its say, so two ramps above each other get along."""
        n = len(x); hi, lo, near = np.empty(n), np.empty(n), np.empty(n)
        for i in prange(n):
            a, b, m = 1e9, -1e9, 1e9
            for k in range(len(way) - 1):
                px, py = x[i] - way[k, 0], y[i] - way[k, 1]
                if px * px + py * py > far * far: continue
                vx, vy = way[k + 1, 0] - way[k, 0], way[k + 1, 1] - way[k, 1]; q = vx * vx + vy * vy
                if q > 100 or q == 0: continue
                u = min(max((px * vx + py * vy) / q, 0.0), 1.0); d = np.sqrt((px - u * vx) ** 2 + (py - u * vy) ** 2); z = way[k, 2] * (1 - u) + way[k + 1, 2] * u; e = max(d - w[i], 0.0)
                a, b, m = min(a, z + cut * e), max(b, z - fill * e), min(m, d)
            hi[i], lo[i], near[i] = a, b, m
        return hi, lo, near

    def _ring(q):
        p = np.array(q, float); p = np.concatenate([p, p[:1]]); l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); u = np.linspace(0, l[-1], int(l[-1] / 1.5)); e = np.stack([np.interp(u, l, p[:, k]) for k in (0, 1)], 1)[:-1]
        for _ in range(6): e = (np.roll(e, 1, 0) + 2 * e + np.roll(e, -1, 0)) / 4                                 # corners stay corners: a quarry has straight faces
        return e
    _pits = [dict(p, line=(_l := _ring(p["ring"])), tree=cKDTree(_l)) for p in _G.PITS]

    def top(P):
        """The plateau as it was before anybody dug."""
        x, y = P[:, 0], P[:, 1]; return _G.TOP + 1.5 * fbm(x / 150, y / 150, 101, 2) + .5 * fbm(x / 34, y / 34, 102, 2) + .012 * np.clip(x - 100, -200, 300)

    def lake(P): q = _G.LAKE; a = np.radians(q["turn"]); u, v = P[:, 0] - q["x"], P[:, 1] - q["y"]; return np.hypot((u * np.cos(a) + v * np.sin(a)) / q["a"], (v * np.cos(a) - u * np.sin(a)) / q["b"]) + .10 * fbm(P[:, 0] / 11, P[:, 1] / 11, 103, 2)                # 1 = the shore

    def near_box(P, line, m): lo, hi = line.min(0) - m, line.max(0) + m; return ((P > lo) & (P < hi)).all(1)
    def side(p, P): return np.where(within(p["line"], P[:, 0], P[:, 1]), 1, -1) * p["tree"].query(P, workers=-1)[0]           # metres from the line of a pit, > 0 inside

    def dug(P):
        """Height of the ground in the pits, and how deep it lies below the old top, 0 = nobody has dug here."""
        x, y = P[:, 0], P[:, 1]; t0 = top(P); z = t0.copy()
        for i, p in enumerate(_pits):
            k = near_box(P, p["line"], 4)
            if not k.any(): continue
            a, b = x[k], y[k]; q = side(p, P[k]) + .9 * fbm(a / 16, b / 16, 111 + i, 2) + .55 * sst(80, 45, away(P[k])) * np.sign(noise(a / 5.5, b / 5.5, 112 + i)) * np.minimum(1, 6 * np.abs(noise(a / 5.5, b / 5.5, 112 + i))); down, at = np.zeros(k.sum()), 0.0
            for h, w in p["walls"]: down += np.clip((q - at) * WALL, 0, h); at += h / WALL + w
            z[k] = np.minimum(z[k], np.maximum(t0[k] - down, p["floor"] + .16 * fbm(a / 13, b / 13, 113, 3)))
        for hx, hy, r, h in _G.HEAPS:
            k = np.hypot(x - hx, y - hy) < 1.3 * r
            if k.any(): a, b = x[k], y[k]; d = np.hypot(a - hx, b - hy) * (1 + .16 * fbm(a / 12, b / 12, 114, 2)); z[k] += h * np.clip(1 - d / r, 0, 1) ** .85 * (1 + .10 * fbm(a / 3.2, b / 3.2, 115, 2))
        q = _G.LAKE; k = np.hypot(x - q["x"], y - q["y"]) < 1.4 * q["a"]; r = lake(P[k]); deep = np.maximum(t0 - z, 0); z[k] -= q["deep"] * sst(1.10, .62, r) * (r < 1.2); return z, deep

    def foot(P):
        """Metres from the foot of the last wall into the floor of a pit, < 0 = in the wall or outside."""
        return np.max([side(p, P) - sum(h / WALL + w for h, w in p["walls"]) for p in _pits], 0)

    def heap(P): return np.max([sst(1.02, .80, np.hypot(P[:, 0] - x, P[:, 1] - y) / r) for x, y, r, h in _G.HEAPS], 0)

    @lately
    def quarry(P):
        """The ground with everything: (height, metres below the old top, distance to the road)."""
        z, deep = dug(P); x, y = P[:, 0], P[:, 1]; o = z.copy(); near = np.full(len(P), 1e9); k = away(P) < 37
        if k.any(): x, y = x[k], y[k]; w = 5.4 + 1.3 * fbm(x / 17, y / 17, 121, 2) + .4 * np.sign(noise(x / 4.5, y / 4.5, 122)); hi, lo, near[k] = reach(_way, x, y, w, WALL, BANKS, 36.0); o[k] = np.clip(z[k], np.minimum(lo, hi), hi)
        return o, np.where(o < z - .4, top(P) - o, deep), near

    def coast(P, z, D):
        """z = the land as it follows the road: it stays under the road and far inland."""
        D = away(P) if D is None else D; e = shore(P); o = np.where(e < -380, SEA - 16, np.array(z, float)); k = (e >= -380) & ((e < 330) | (D < 900)) & (D > 4.4)
        if not k.any(): return o
        Q, d = P[k], D[k]; T, deep, _ = quarry(Q); inland = sst(420, 900, d) * sst(60, 260, e[k]); T = (T + relief(Q, d)) * (1 - inland) + z[k] * inland; wall, _ = cliff(Q, e[k]); wall = np.maximum(wall + 60 * sst(20, 11, d), SEA - 16); t = 2.4; m = np.minimum(T, wall); h = np.clip(1 - np.abs(T - wall) / t, 0, 1); T = m - h * h * t / 4; u = sst(4.4, 6.0, d); o[k] = z[k] * (1 - u) + T * u; return o

    def green(P, D):
        """Where grass grows, 0 .. 1: on the plateau, thinly on old heaps and ledges."""
        T, deep, _ = quarry(P); x, y = P[:, 0], P[:, 1]; n = fbm(x / 9, y / 9, 76, 3); return np.maximum(sst(.55, .15, deep) * sst(5.0, 9.5, D + 2.5 * n) * sst(9, 14, shore(P) - 12), .75 * sst(.12, .45, n + .4 * fbm(x / 2.6, y / 2.6, 75, 2)) * sst(4.5, 11, D) * old(P))

    def old(P): s = _tree.query(P, workers=-1)[1] * 4 * shape.DS - 300; return sst(1330, 1400, s) * sst(1580, 1510, s) + .35 * sst(1000, 1060, s)                # the part that nobody has worked in for a hundred years
    def wet(P, D): return sst(1.16, 1.02, lake(P))

    def dry(q, name=""):
        """One class of plants without those in the pits, on the road's walls and in the cliff."""
        P = q["p"][:, :2].astype(float); z = q["p"][:, 2]; D = away(P); T, deep, _ = quarry(P); e = shore(P); r = np.random.default_rng(31); up = (deep < .5) & (cliff(P, e)[0] > z + 1.2) & (D > 5.6); n = fbm(P[:, 0] / 9, P[:, 1] / 9, 74, 2)
        k = up | ((r.random(len(P)) < .55 * old(P) * dict(grass_tall=1, shrub=.7, grass_short=.6, sedge=.3).get(name, 0) * sst(-.1, .25, n)) & (D > 5.2)); return {a: v[k] for a, v in q.items()}


def picture(path):
    from PIL import Image
    ims = []
    for mid, size in ((MID, SIZE), (np.array(getattr(shape.ROAD, "VIEW", (150.0, 700.0, 2200.0))[:2]), getattr(shape.ROAD, "VIEW", (150.0, 700.0, 2200.0))[2])):
        n = 1000; X, Y = np.meshgrid(mid[0] - size / 2 + (np.arange(n) + .5) * size / n, mid[1] + size / 2 - (np.arange(n) + .5) * size / n); P = np.stack([X.ravel(), Y.ravel()], 1); D = away(P); near = height(P); u = sst(150, 900, D)
        z = coast(P, near * (1 - u) + FLOOR * u + relief(P, D), D).reshape(n, n); gy, gx = np.gradient(z, size / n); N = np.stack([-gx, gy, np.ones_like(z)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = np.clip(N @ np.array([.57, -.48, .67]), 0, 1); steep = 1 - N[..., 2]
        c = np.where(steep[..., None] > .45, [.95, .94, .90], [.42, .56, .20]); im = c * (.25 + .85 * L[..., None]); im = im if not hasattr(shape.ROAD, "PITS") else np.where((quarry(P)[1].reshape(n, n) > .5)[..., None] & (z > SEA + 3)[..., None], np.array([.95, .93, .86]) * (.25 + .85 * L[..., None]), im); im[z < SEA + 2.2] = (.88, .80, .62); im[z < SEA] = (.10, .45, .55); im[z < SEA - 6] = (.05, .25, .42); im[D.reshape(n, n) < size / 700] = (1, .2, .1); ims.append((np.clip(im, 0, 1) ** (1 / 1.4) * 255).astype(np.uint8)); print("heights", z.min().round(1), z.max().round(1))
    Image.fromarray(np.concatenate(ims, 1)).save(path)


if __name__ == "__main__":
    os.makedirs(os.path.dirname(FILE), exist_ok=True); n = 1024; g = MID[0] - SIZE / 2 + (np.arange(n) + .5) * SIZE / n, MID[1] - SIZE / 2 + (np.arange(n) + .5) * SIZE / n; X, Y = np.meshgrid(*g, indexing="ij"); np.savez(FILE + ".tmp.npz", h=np.zeros((2, 2), np.float32), flow=np.zeros((n, n), np.float32)); os.replace(FILE + ".tmp.npz", FILE)
    if len(sys.argv) > 1: picture(sys.argv[1])
