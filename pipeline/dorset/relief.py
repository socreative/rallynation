"""The land around a road in Dorset, out to 7 km: chalk downs that end at the sea in white cliffs, a narrow beach below them, stacks in front of the headlands.
   python relief.py [map.png] -> RELIEF, or BUILD_DIR/<road>/relief.npz (heights are formulas here; the file only keeps the run of the water for hills.py)

It answers the same questions as pipeline/skye/relief.py and stands in its place: relief() is added to the land beside the road (env_build.py), coast() cuts it off at the sea, dry() takes away the plants that would hang in the air."""
import os, sys
import numpy as np
from numba import njit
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


def away(P): return _tree.query(P, workers=-1)[0]


# ---------------------------------------------------------------- the coast
@njit(cache=True)
def within(ring, x, y):
    """Which points lie inside a closed line."""
    o = np.zeros(len(x), np.bool_); n = len(ring)
    for i in range(len(x)):
        k = False; j = n - 1
        for q in range(n):
            if (ring[q, 1] > y[i]) != (ring[j, 1] > y[i]) and x[i] < (ring[j, 0] - ring[q, 0]) * (y[i] - ring[q, 1]) / (ring[j, 1] - ring[q, 1]) + ring[q, 0]: k = not k
            j = q
        o[i] = k
    return o


def _line():
    q = shape.ROAD.SHORE; s, d = np.array(q["along"], float).T; t = np.arange(s[0], s[-1] + 1, 6.0); d = np.interp(t, s, d); h = np.interp(t, shape.S, _h); p = np.stack([np.interp(t, shape.S, _x) + d * np.cos(h), np.interp(t, shape.S, _y) - d * np.sin(h)], 1)
    def even(p, step): l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); u = np.linspace(0, l[-1], max(2, int(l[-1] / step))); return np.stack([np.interp(u, l, p[:, k]) for k in (0, 1)], 1)
    p = even(p, 6.0)
    for _ in range(30): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    far = [even(np.array(a, float), 12.0) for a in ([*q["south"], tuple(p[0])], [tuple(p[-1]), *q["north"]])]
    for f in far:
        for _ in range(60): f[1:-1] = (f[:-2] + 2 * f[1:-1] + f[2:]) / 4
    land = np.concatenate([far[0], p, far[1]]); ring = np.concatenate([land, [[shape.ROAD.FAR_SEA, land[-1, 1]], [shape.ROAD.FAR_SEA, land[0, 1]]]]); return ring, cKDTree(even(land, 3.0))


WATER = _line(); WATER_LEVEL = SEA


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


def picture(path):
    from PIL import Image
    ims = []
    for mid, size in ((MID, SIZE), (np.array([150.0, 700.0]), 2200.0)):
        n = 1000; X, Y = np.meshgrid(mid[0] - size / 2 + (np.arange(n) + .5) * size / n, mid[1] + size / 2 - (np.arange(n) + .5) * size / n); P = np.stack([X.ravel(), Y.ravel()], 1); D = away(P); near = height(P); u = sst(150, 900, D)
        z = coast(P, near * (1 - u) + FLOOR * u + relief(P, D), D).reshape(n, n); gy, gx = np.gradient(z, size / n); N = np.stack([-gx, gy, np.ones_like(z)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = np.clip(N @ np.array([.57, -.48, .67]), 0, 1); steep = 1 - N[..., 2]
        c = np.where(steep[..., None] > .45, [.95, .94, .90], [.42, .56, .20]); im = c * (.25 + .85 * L[..., None]); im[z < SEA + 2.2] = (.88, .80, .62); im[z < SEA] = (.10, .45, .55); im[z < SEA - 6] = (.05, .25, .42); im[D.reshape(n, n) < size / 700] = (1, .2, .1); ims.append((np.clip(im, 0, 1) ** (1 / 1.4) * 255).astype(np.uint8)); print("heights", z.min().round(1), z.max().round(1))
    Image.fromarray(np.concatenate(ims, 1)).save(path)


if __name__ == "__main__":
    os.makedirs(os.path.dirname(FILE), exist_ok=True); n = 1024; g = MID[0] - SIZE / 2 + (np.arange(n) + .5) * SIZE / n, MID[1] - SIZE / 2 + (np.arange(n) + .5) * SIZE / n; X, Y = np.meshgrid(*g, indexing="ij"); np.savez(FILE + ".tmp.npz", h=np.zeros((2, 2), np.float32), flow=np.zeros((n, n), np.float32)); os.replace(FILE + ".tmp.npz", FILE)
    if len(sys.argv) > 1: picture(sys.argv[1])
