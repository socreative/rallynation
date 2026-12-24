"""The land around a road of Skye, out to 7 km: moor, low hills, the round Red Hills, a jagged ridge like the Cuillin, a long scarp and a sea loch.
   python relief.py -> RELIEF, or BUILD_DIR/<road>/relief.npz (h = metres on a regular grid)

The mountains are not drawn, they are worn down: land rises along the lines below while water runs off it and cuts valleys (stream power law, solved as Braun and Willett do; needs numba). That is where the ridges, gullies and glens come from.
Heights are metres in the world of the stage. The glen with the road is left alone: there the land follows the road (env_build.py), and `share` says how much of this relief is added at a distance from the road."""
import os, sys, time
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
from scipy.spatial import cKDTree
import shape
BUILD = os.path.join(os.environ.get("BUILD_DIR", "build"), os.path.basename(os.environ["SKYE_ROAD"])[:-3]); FILE = os.environ.get("RELIEF") or os.path.join(BUILD, "relief.npz")
SIZE, MID = 14000.0, np.array(shape.ROAD.MIDDLE); SEA = -9.0
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_h, _x, _y = shape.line(shape.curvature()); ROAD = np.stack([_x, _y], 1); END = (ROAD[-1], np.array([np.sin(_h[-1]), np.cos(_h[-1])]))
_im = ROAD[-1200:] - 2 * ((ROAD[-1200:] - END[0]) @ END[1])[:, None] * END[1]; ALL = np.concatenate([ROAD[:1200] * [1, -1], ROAD, _im])                                     # with 300 m of the mirrored road behind both ends
_tree = cKDTree(ALL[::4])


def noise(x, y, seed):
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - ix, y - iy; fx, fy = fx ** 3 * (fx * (fx * 6 - 15) + 10), fy ** 3 * (fy * (fy * 6 - 15) + 10)
    def h(a, b): q = (a * 374761393 + b * 668265263 + seed * 2246822519) & 0xFFFFFFFF; q = ((q ^ (q >> 13)) * 1274126177) & 0xFFFFFFFF; return (q ^ (q >> 16)) / 4294967295.0 * 2 - 1
    return (h(ix, iy) * (1 - fx) + h(ix + 1, iy) * fx) * (1 - fy) + (h(ix, iy + 1) * (1 - fx) + h(ix + 1, iy + 1) * fx) * fy


def fbm(x, y, seed, oct=4, gain=.5):
    v, a, t = 0, 1.0, 0
    for o in range(oct): v = v + a * noise(x, y, seed + 17 * o); t += a; a *= gain; x, y = x * 2.03 + 5.7, y * 2.03 + 9.1
    return v / t


def segment(X, Y, a, b): a, b = np.array(a, float), np.array(b, float); v = b - a; u = np.clip(((X - a[0]) * v[0] + (Y - a[1]) * v[1]) / (v @ v), 0, 1); return np.hypot(X - a[0] - u * v[0], Y - a[1] - u * v[1])


CONES, RIDGE, SCARP, LOCH, OPEN = (getattr(shape.ROAD, k) for k in ("CONES", "RIDGE", "SCARP", "LOCH", "OPEN"))


# a loch beside the road: a closed line, its near side is given along the road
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


def _shore():
    q = shape.ROAD.SHORE
    if q is None: return None
    s, d = np.array(q["along"], float).T; t = np.arange(s[0], s[-1] + 1, 6.0); d = np.interp(t, s, d); h = np.interp(t, shape.S, _h); p = np.stack([np.interp(t, shape.S, _x) + d * np.cos(h), np.interp(t, shape.S, _y) - d * np.sin(h)], 1)
    for _ in range(40): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    ring = np.concatenate([p, np.array(q["beyond"], float)]); a, b = ring, np.roll(ring, -1, 0); n = np.maximum(np.ceil(np.hypot(*(b - a).T) / 8).astype(int), 1); pts = np.concatenate([a[i] + (b[i] - a[i]) * (np.arange(n[i]) / n[i])[:, None] for i in range(len(a))]); return ring, cKDTree(pts)


WATER = _shore(); EDGE = shape.ROAD.CLIFF; WATER_LEVEL = -6.0


def shore(P, D=None):
    """Metres to the water of the loch, < 0 = in it. Its line wanders a little, less so close to the road."""
    x, y = P[:, 0], P[:, 1]; e = np.where(within(WATER[0], x, y), -1, 1) * WATER[1].query(P, workers=-1)[0]; far = 1.0 if D is None else sst(30, 160, D); return e + (0 if D is None else 230 * sst(250, 1100, D) * fbm(x / 900, y / 900, 63, 4)) + (3 + 20 * far) * fbm(x / 130, y / 130, 61, 3) + 2.2 * fbm(x / 21, y / 21, 62, 3)


def coast(P, z, D):
    """The land goes down to the loch: a bank, then the bed below the water. Close to the road nothing changes."""
    if WATER is None: return z
    k = (P[:, 0] > -1e9) if D is None else D > 11
    if not k.any(): return z
    e = shore(P[k], D[k]); bank = WATER_LEVEL + np.where(e > 0, .16 * e + .0045 * e * e, .20 * e) + 60 * sst(20, 11, D[k]); bank = np.maximum(bank, WATER_LEVEL - 14); t = 1.6; m = np.minimum(z[k], bank); h = np.clip(1 - np.abs(z[k] - bank) / t, 0, 1); z = z.copy(); z[k] = m - h * h * t / 4; return z


def dry(q):
    """One class of plants without those that would stand in the loch."""
    if WATER is None: return q
    k = q["p"][:, 2] > WATER_LEVEL + .22; return {a: v[k] for a, v in q.items()}


_e = None
def _edge():
    """The edge of the cliff as a smooth line: points every 8 m, their direction, a tree."""
    global _e
    if _e is None:
        q = np.array(EDGE["line"], float); l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); u = np.arange(0, l[-1], 8.0); p = np.stack([np.interp(u, l, q[:, k]) for k in (0, 1)], 1); w = np.hanning(103)[1:-1]; w /= w.sum(); p = np.stack([np.convolve(np.pad(p[:, k], 50, mode="reflect", reflect_type="odd"), w, "valid") for k in (0, 1)], 1)
        g = np.gradient(p, axis=0); _e = p, g / np.hypot(*g.T)[:, None], cKDTree(p)
    return _e


def cliffs(P, D):
    """A long edge like that of Trotternish: a steep wall above a slope of fallen stone, behind it moor that falls away gently; in front of it what has slid down, some of it still upright."""
    if EDGE is None: return 0
    x, y = P[:, 0], P[:, 1]; wx, wy = 70 * fbm(x / 420, y / 420, 41, 3), 70 * fbm(x / 420 + 9, y / 420, 42, 3); line, way, tree = _edge(); at = len(line) * 8.0; best, i = tree.query(np.stack([x + wx, y + wy], 1), workers=-1); side = np.sign(way[i, 0] * (y + wy - line[i, 1]) - way[i, 1] * (x + wx - line[i, 0])); along = i * 8.0
    c = best * side * EDGE["behind"] + 20 * fbm(x / 70, y / 70, 43, 3) + 7 * fbm(x / 22, y / 22, 44, 2)                    # > 0 = behind the edge
    ends = sst(0, 900, along) * sst(at, at - 900, along); H = EDGE["height"] * (.82 + .42 * fbm(x / 700, y / 700, 45, 3)) * ends + 1e-3; t = np.maximum(-c, 0); wall = np.clip(t / (.24 * H + 1), 0, 1); low = .50 * H * np.exp(-np.maximum(t - .24 * H, 0) / 210)
    front = H * (1 - .5 * wall ** .8) * (wall < 1) + low * (wall >= 1); back = H * np.exp(-np.maximum(c, 0) / 2600); z = np.where(c > 0, back, front)
    slid = np.zeros(len(P))
    for px, py, r, h, sharp in EDGE["blocks"]: e = np.hypot(x - px + .25 * r * fbm(x / (r * .8), y / (r * .8), 46, 2), y - py + .25 * r * fbm(x / (r * .8) + 4, y / (r * .8), 47, 2)) / r; slid = np.maximum(slid, h * np.exp(-e ** sharp))
    return (z + slid) * sst(110, 260, D)


def rise(X, Y):
    """Metres of uplift per step, before the scale."""
    wx, wy = 420 * fbm(X / 1500, Y / 1500, 11, 3), 420 * fbm(X / 1500 + 40, Y / 1500, 12, 3); x, y = X + wx, Y + wy; u = np.zeros_like(X)
    for (cx, cy), r, k in CONES: q = np.hypot(x - cx, y - cy) / r; u = np.maximum(u, k * np.exp(-(q ** 2.2)))
    d = np.min([segment(x, y, a, b) for a, b in zip(RIDGE[:-1], RIDGE[1:])], 0); u = np.maximum(u, 1.9 * np.exp(-(d / 760) ** 2) * (1 + .25 * fbm(X / 600, Y / 600, 13, 3)))
    d = np.min([segment(x, y, a, b) for a, b in zip(SCARP[:-1], SCARP[1:])], 0); u = np.maximum(u, .75 * np.exp(-(d / 700) ** 2))
    return u + .05 * (1 + .8 * fbm(X / 900, Y / 900, 14, 3)) * sst(5600, 4600, np.maximum(np.abs(X - MID[0]), np.abs(Y - MID[1]))) + 0


@njit(cache=True)
def wear(h, U, fixed, dx, K, m, talus, steps):
    n = h.shape[0]; N = n * n; h = h.ravel().copy(); U = U.ravel(); fixed = fixed.ravel(); rec = np.empty(N, np.int64); dist = np.empty(N); first = np.empty(N + 1, np.int64); don = np.empty(N, np.int64); stack = np.empty(N, np.int64); A = np.empty(N)
    for it in range(steps):
        for i in range(n):
            for j in range(n):
                p = i * n + j; rec[p] = p; dist[p] = dx; best = 0.0
                if fixed[p]: continue
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        if (a or b) and 0 <= i + a < n and 0 <= j + b < n:
                            q = (i + a) * n + j + b; l = dx * (1.41421356 if a and b else 1.0); s = (h[p] - h[q]) / l
                            if s > best: best = s; rec[p] = q; dist[p] = l
        first[:] = 0
        for p in range(N): first[rec[p] + 1] += 1
        for p in range(N): first[p + 1] += first[p]
        at = first[:-1].copy()
        for p in range(N): don[at[rec[p]]] = p; at[rec[p]] += 1
        k = 0
        for r in range(N):
            if rec[r] == r:
                stack[k] = r; e = k; k += 1
                while e < k:
                    p = stack[e]; e += 1
                    for z in range(first[p], first[p + 1]):
                        q = don[z]
                        if q != p: stack[k] = q; k += 1
        A[:] = dx * dx
        for e in range(N - 1, -1, -1):
            p = stack[e]
            if rec[p] != p: A[rec[p]] += A[p]
        for e in range(N):
            p = stack[e]
            if fixed[p]: continue
            r = rec[p]; h[p] += U[p]
            if r != p: F = K * A[p] ** m / dist[p]; h[p] = min((h[p] + F * h[r]) / (1 + F), h[r] + talus * dist[p])
    return h.reshape(n, n), A.reshape(n, n)


def grid(n): x = MID[0] - SIZE / 2 + (np.arange(n) + .5) * SIZE / n; y = MID[1] - SIZE / 2 + (np.arange(n) + .5) * SIZE / n; return np.meshgrid(x, y, indexing="ij")


def build():
    t0 = time.time(); os.makedirs(BUILD, exist_ok=True); h = None
    for n, steps in ((256, 260), (512, 90), (1024, 40)):
        X, Y = grid(n); D = _tree.query(np.stack([X.ravel(), Y.ravel()], 1))[0].reshape(n, n); loch = np.min([segment(X + 260 * fbm(X / 700, Y / 700, 21, 3), Y, a, b) for a, b in zip(LOCH[:-1], LOCH[1:])], 0) < 330; loch |= np.min([segment(X, Y + 500 * fbm(X / 1300, Y / 1300, 22, 3), a, b) for a, b in zip(OPEN[:-1], OPEN[1:])], 0) < 620 + .16 * np.maximum(-2500 - X, 0); fixed = (D < 500) | loch; fixed |= (shore(np.stack([X.ravel(), Y.ravel()], 1), D.ravel()).reshape(n, n) < 40) if WATER is not None else False; fixed[[0, -1]] = True; fixed[:, [0, -1]] = True
        h = 6 * np.random.default_rng(3).random((n, n)) if h is None else np.maximum(zoom(h, 2, order=1, grid_mode=True, mode="nearest"), 0) + 1.5 * np.random.default_rng(n).random((n, n)); h[fixed] = 0
        h, A = wear(h, rise(X, Y) * 9.0, fixed, SIZE / n, 4.0e-1, .42, np.tan(np.radians(41)), steps); print(n, "highest", h.max().round(), "mean", h.mean().round(1), f"{time.time() - t0:.0f} s", flush=True)
    top = h.max(); h = h * (930 / top); q = np.min([segment(X, Y, a, b) for a, b in zip(RIDGE[:-1], RIDGE[1:])], 0); black = sst(2000, 1000, q); soft = .25 * h + .35 * gaussian_filter(h, 2.0) + .40 * gaussian_filter(h, 5.0); h = (.6 * h + .4 * gaussian_filter(h, 1.1)) * black + 1.06 * soft * (1 - black)               # frost has left the ridge jagged; the hills around it are old and round
    wet = gaussian_filter(loch.astype(float), 6); h = h - 34 * sst(.30, .85, wet)
    np.savez(FILE + ".tmp.npz", h=h.astype(np.float32), flow=np.log1p(A / (SIZE / 1024) ** 2).astype(np.float32)); os.replace(FILE + ".tmp.npz", FILE); return h


_g = None
def mountains(P):
    global _g
    if _g is None: _g = np.load(FILE)["h"]
    n = len(_g); q = (P - MID + SIZE / 2) / SIZE * n - .5; return map_coordinates(_g, [q[:, 0], q[:, 1]], order=3 if len(P) < 4e6 else 1, mode="nearest", prefilter=False)


def away(P): return _tree.query(P, workers=-1)[0]


def share(D): return sst(30, 330, D)


def relief(P, D=None):
    """Metres that the land lies above the glen at P (n, 2). D = distance from the road."""
    D = away(P) if D is None else D; x, y = P[:, 0], P[:, 1]; a = sst(25, 240, D); b = sst(200, 900, D); return a * (9.0 * fbm(x / 330, y / 330, 31, 3) + 3.6 * fbm(x / 95, y / 95, 32, 3) + 2.0) + b * (15 * fbm(x / 760, y / 760, 33, 3) + 5) + sst(120, 620, D) * mountains(P) + cliffs(P, D)


def picture(path):
    from PIL import Image
    n = 1100; X, Y = np.meshgrid(MID[0] - SIZE / 2 + (np.arange(n) + .5) * SIZE / n, MID[1] + SIZE / 2 - (np.arange(n) + .5) * SIZE / n); P = np.stack([X.ravel(), Y.ravel()], 1); z = coast(P, relief(P) + 8, away(P)).reshape(n, n); gy, gx = np.gradient(z, SIZE / n); N = np.stack([-gx, gy, np.ones_like(z)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = np.clip(N @ (np.array([-.6, .5, .62])), 0, 1)
    c = np.array([.60, .42, .20]) * (1 - sst(150, 700, z))[..., None] + np.array([.55, .52, .50]) * sst(150, 700, z)[..., None]; im = c * (.25 + .9 * L[..., None]); im[z < SEA] = (.45, .55, .62); im[away(P).reshape(n, n) < 14] = (1, .2, .1); Image.fromarray((np.clip(im, 0, 1) ** (1 / 1.8) * 255).astype(np.uint8)).save(path)


if __name__ == "__main__":
    h = build(); print("heights", h.min(), h.max())
    if len(sys.argv) > 1: picture(sys.argv[1])
