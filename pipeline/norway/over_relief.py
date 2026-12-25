

# ================================================================ Norway: everything above again for a fjord and a pass (pipeline/norway/setup.py puts this behind pipeline/skye/relief.py)
# Here the worn mountains are no addition to a quiet glen: they are the land itself, with the road and the fjord as the places that keep their height. So the wall with the hairpins, the valley and the peaks above it are one mountainside.
_G = shape.ROAD; SUNS = (_G.SUN,) * 2; CLIFFS = False; _Z = np.interp(shape.S, *np.array(_G.HEIGHT, float).T); _P = np.arange(-1200, len(shape.S) + 1200)                                      # numbers of the points of ALL on the road
SOFT, WIDE = 70.0, .55                                                                                                      # metres after which the hillside beside the road stops to follow its own slope; how softly the heights of two pieces of road go over into each other (as in env_build.py, setup.py)


def lately(f):
    """Several questions about the same points come one after the other: the last answer is kept."""
    last = {}
    def g(P, *a):
        k = (len(P), P[:1].tobytes(), P[len(P) // 3:len(P) // 3 + 1].tobytes(), P[-1:].tobytes(), len(a))
        if last.get("k") != k: last.update(k=k, v=f(P, *a))
        return last["v"]
    return g


@lately
def place(P):
    """The nearest place of the road: s, d (> 0 = on its right). Behind both ends the road goes on as its own mirror image."""
    far, i = _tree.query(P, workers=-1); i = np.minimum(i * 4, len(ALL) - 2); t = ALL[i + 1] - ALL[i]; v = P - ALL[i]; side = np.where(v[:, 0] * t[:, 1] - v[:, 1] * t[:, 0] >= 0, 1.0, -1.0); s = (i - 1200) * shape.DS; back = s < 0; s = np.where(back, -s, np.where(s > shape.L, 2 * shape.L - s, s)); return s, side * far


def _line():
    """The water line of the fjord as a closed ring, and a tree of points on it."""
    q = _G.SHORE; s, d = np.array(q["along"], float).T; t = np.arange(s[0], s[-1] + 1, 6.0); d = np.interp(t, s, d); h = np.interp(t, shape.S, _h); p = np.stack([np.interp(t, shape.S, _x) + d * np.cos(h), np.interp(t, shape.S, _y) - d * np.sin(h)], 1)
    for _ in range(40): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    m = p[(p[:, 1] < q["mirror"]) & (np.arange(len(p)) < len(p) // 2)][:0:-1] * [1, -1]; even = lambda p, step: (lambda l, u: np.stack([np.interp(u, l, p[:, k]) for k in (0, 1)], 1))(np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))], np.linspace(0, np.hypot(*np.diff(p, axis=0).T).sum(), max(2, int(np.hypot(*np.diff(p, axis=0).T).sum() / step))))
    south, west = even(np.array([*q["south"][::-1], m[0]], float), 40.0), even(np.array([p[-1], *q["west"][::-1]], float), 40.0)
    for f in (south, west):
        for _ in range(60): f[1:-1] = (f[:-2] + 2 * f[1:-1] + f[2:]) / 4
    ring = np.concatenate([south, m, p, west]); return ring, cKDTree(even(ring, 6.0))


WATER = _line()


@lately
def shore(P, D=None):
    """Metres to the water of the fjord, < 0 = in it."""
    x, y = P[:, 0], P[:, 1]; e = np.where(within(WATER[0], x, y), -1, 1) * WATER[1].query(P, workers=-1)[0]; far = sst(40, 260, away(P) if D is None else D); return e + 60 * far * fbm(x / 420, y / 420, 61, 3) + 5 * fbm(x / 46, y / 46, 62, 3) + 1.6 * fbm(x / 9, y / 9, 63, 2)


_SL = np.array(_G.SLOPE, float)
def _planes():
    """Every 10 m of the road: its place, its height, and the slope of the hillside there as a vector of the world: along the road that of the road itself, across it that of SLOPE."""
    i = np.arange(0, len(ROAD), 40); s = i * shape.DS; z = shape.smooth(_Z, 60.0); g = np.gradient(z, shape.DS)[i]; k = np.interp(s, _SL[:, 0], (_SL[:, 2] - _SL[:, 1]) / 2); h = _h[i]; return ROAD[i], z[i], np.stack([g * np.sin(h) + k * np.cos(h), g * np.cos(h) - k * np.sin(h)], 1)
PLANES = _planes()


def around(P):
    """The hillside that the road runs on, without the road: every piece of the road lays its own tilted plane, and the nearer ones count for more. So the slope between two hairpins goes over from the lower road to the upper one without a step. env_build.py asks it too (setup.py)."""
    c, z, g = PLANES; o = np.empty(len(P))
    for a in range(0, len(P), 20000): v = P[a:a + 20000, None] - c[None]; d = (v ** 2).sum(-1); m = d.min(1, keepdims=True); w = np.exp(-(d - m) / (2 * (WIDE ** 2 * m + 9))); l = np.sqrt(d) + 1e-6; o[a:a + 20000] = (w * (z + (v * g).sum(-1) * SOFT * np.tanh(l / SOFT) / l)).sum(1) / w.sum(1)
    return o


def rise(X, Y):
    """Metres of uplift per step, before the scale: the peaks, and a little everywhere between them."""
    wx, wy = 420 * fbm(X / 1500, Y / 1500, 11, 3), 420 * fbm(X / 1500 + 40, Y / 1500, 12, 3); x, y = X + wx, Y + wy; u = np.full_like(X, .34)
    for (cx, cy), r, k in _G.PEAKS: q = np.hypot(x - cx, y - cy) / r; u = np.maximum(u, k * np.exp(-(q ** 2) * .8))
    return u * (1 + .35 * fbm(X / 700, Y / 700, 14, 3)) * sst(7000, 5200, np.maximum(np.abs(X - MID[0]), np.abs(Y - MID[1])))


def build():
    t0 = time.time(); os.makedirs(os.path.dirname(FILE), exist_ok=True); h = None; k = 9.0
    for n, steps in ((256, 240), (512, 90), (1024, 46)):
        X, Y = grid(n); P = np.stack([X.ravel(), Y.ravel()], 1); D = away(P); near = D < 105; e = shore(P, D); wet = e < 0; z = np.zeros(len(P)); z[near] = around(P[near]); z[wet] = np.maximum(-6 + .5 * e[wet], -40); near = near.reshape(n, n); wet = wet.reshape(n, n); z = z.reshape(n, n); fixed = near | wet; fixed[[0, -1]] = True; fixed[:, [0, -1]] = True
        h = 6 * np.random.default_rng(3).random((n, n)) if h is None else np.maximum(zoom(h, 2, order=1, grid_mode=True, mode="nearest"), -5) + 1.5 * np.random.default_rng(n).random((n, n)); h[fixed] = z[fixed]; U = rise(X, Y)
        for again in range(3 if n == 256 else 1): H, A = wear(h, U * k, fixed, SIZE / n, 4.0e-1, .42, np.tan(np.radians(54)), steps); print(n, "highest", H.max().round(), "mean", H.mean().round(1), f"{time.time() - t0:.0f} s", flush=True); k *= 1.0 if n > 256 else _G.TOP / H.max()
        h = H
    k = max((_G.TOP - 500) / (h.max() - 500), .1); h = np.where(h > 500, 500 + (h - 500) * k, h)                                                              # hills.pack ends at 1250 m
    # frost and ice: sharp above, rounded below; the U of the valleys
    s1, s2 = gaussian_filter(h, 1.0), gaussian_filter(h, 2.4); u = sst(260, 640, h); h = np.where(fixed, h, (.55 * h + .45 * s1) * u + (.35 * h + .35 * s1 + .30 * s2) * (1 - u)); np.savez(FILE + ".tmp.npz", h=h.astype(np.float32), flow=np.log1p(A / (SIZE / 1024) ** 2).astype(np.float32)); os.replace(FILE + ".tmp.npz", FILE); return h


# ---------------------------------------------------------------- rock
def _tables():
    s = np.arange(0, shape.L + 1, 1.0); o = {}
    for name in ("CUTS", "DROPS"):
        for side in (-1, 1): o[name, side] = gaussian_filter(np.max([np.zeros_like(s)] + [h * ((s >= a) & (s <= b)) for a, b, q, h in getattr(_G, name) if q == side], 0), 5.0)
    return s, o
_TS, _T = _tables()


def crags(P, D):
    """Bare rock that stands out of a mountainside: steps a few metres high, one above the other, in groups; higher up more of them."""
    x, y = P[:, 0], P[:, 1]; wx, wy = 9 * fbm(x / 40, y / 40, 71, 2), 9 * fbm(x / 40 + 7, y / 40, 72, 2); o = np.zeros(len(P))
    for k, (size, high, seed) in enumerate(((74, 6.5, 73), (31, 3.0, 74), (13, 1.1, 75))): f = fbm((x + wx) / size, (y + wy) / size, seed, 2); w = np.minimum(.9, 11.0 / size); o += high * (sst(.10, .10 + .16 * w, f) + .8 * sst(.34, .34 + .16 * w, f) - .7 * sst(-.16, -.16 - .16 * w, f))
    return o * sst((8.5), 26, D) * (.55 + .75 * np.clip(fbm(x / 190, y / 190, 76, 2) + .35, 0, 1))


def nose(P):
    """Height of the spur with the tunnel over the road's own level (< 0 = none here) and the distances from its middle along the road and across it."""
    q = _G.NOSE; i = int(q["s"] / shape.DS); a = _h[i]; v = P - ROAD[i]; along = v @ [np.sin(a), np.cos(a)]; across = v @ [np.cos(a), -np.sin(a)]; x, y = P[:, 0], P[:, 1]; far = np.abs(across)
    top = q["high"] + np.where(across > 0, q["up"], q["down"]) * across + 2.6 * fbm(x / 17, y / 17, 81, 3) + 1.0 * fbm(x / 5, y / 5, 82, 2); top = top * sst(150, 70, across) * sst(-95, -60, across); wide = q["half"] + .10 * np.clip(far - 8, 0, 60) + 1.6 * fbm(x / 9, y / 9, 83, 2) * sst(3, 9, far); steep = 6.0 * (1 - sst(10, 40, far)) + 1.5 * sst(10, 40, far); face = np.maximum(wide - np.abs(along), 0) * steep; return np.where(face > 0, top * np.clip(face / np.maximum(top, 1), 0, 1), -1.0), along, across


def _bed(points): q = np.array(points, float); return cKDTree(np.concatenate([a + (b - a) * np.linspace(0, 1, 40)[:, None] for a, b in zip(q, q[1:])]))
_beds = [(_bed(_G.FALL), 7.0, 4.5)]; _stream = np.concatenate([a + (b - a) * np.linspace(0, 1, 40)[:, None] for l in _G.STREAM for a, b in zip(np.array(l, float), np.array(l, float)[1:])]); _water = cKDTree(_stream[:, :2])                                                     # water digs: its line, half width, depth


def coast(P, z, D):
    """The land with everything: z = as it follows the road (env_build.py), further out the mountains; rock where the road was cut into them; the fjord."""
    D = away(P) if D is None else D; x, y = P[:, 0], P[:, 1]; o = np.array(z, float); u = sst(46, 116, D); k = u > 0
    if k.any(): o[k] = o[k] * (1 - u[k]) + mountains(P[k]) * u[k]
    o += crags(P, D); k = (D > 4.6) & (D < 40)
    if k.any():
        Q = P[k]; s, d = place(Q); ad = D[k]; a, b = Q[:, 0], Q[:, 1]; w = .75 * fbm(a / 7, b / 7, 77, 2) + .35 * fbm(a / 2.1, b / 2.1, 78, 2); ledge = .55 * fbm(a / 3.3, b / 3.3, 79, 2); fade = 1 - sst(13, 34, ad); T = lambda n: np.where(d < 0, np.interp(s, _TS, _T[n, -1]), np.interp(s, _TS, _T[n, 1])); up, down = T("CUTS"), T("DROPS")
        o[k] += (np.minimum(up * (1 + .22 * ledge), np.maximum(ad - 6.0 - w, 0) * 4.5) - np.minimum(down, np.maximum(ad - 5.7 - .3 * w, 0) * 4.0)) * fade
    h, along, across = nose(P); k = (h > 0) & (D > 4.7)
    if k.any(): q = _G.NOSE; i = int(q["s"] / shape.DS); o[k] = np.maximum(o[k], _Z[i] + h[k] * sst(4.7, 5.5, D[k]))
    for line, wide, deep in _beds: far = line.query(P, distance_upper_bound=4 * wide)[0]; k = np.isfinite(far); o[k] -= deep * np.exp(-(far[k] / wide) ** 2)
    far, i = _water.query(P, distance_upper_bound=16.0); k = np.isfinite(far); o[k] = np.minimum(o[k], _stream[i[k], 2] - .5 * sst(2.6, 1.2, far[k]) + .72 * np.maximum(far[k] - 1.7, 0))
    e = shore(P, D); k = e < 90
    if k.any(): bank = -6 + np.where(e[k] > 0, .30 * e[k] + .010 * e[k] ** 2, .42 * e[k]) + 60 * sst(20, 11, D[k]) + 26 * sst(-2, 6, h[k]); bank = np.maximum(bank, -34); t = 1.6; m = np.minimum(o[k], bank); q = np.clip(1 - np.abs(o[k] - bank) / t, 0, 1); o[k] = m - q * q * t / 4
    return o


def relief(P, D=None): return np.zeros(len(P))


def height(P):
    """The whole land without the road itself, for the picture."""
    D = away(P); z = np.zeros(len(P)); k = D < 130; z[k] = around(P[k]); return coast(P, z, D), D


_r = None
def tilt(P):
    """How steep the ground is, rise over run, from a grid of 1.5 m around the road."""
    global _r
    if _r is None:
        lo, hi = ROAD.min(0) - 150, ROAD.max(0) + 150; x, y = np.arange(lo[0], hi[0], 1.5), np.arange(lo[1], hi[1], 1.5); Q = np.stack(np.meshgrid(x, y, indexing="ij"), -1).reshape(-1, 2); z = np.concatenate([height(q)[0] for q in np.array_split(Q, 12)]).reshape(len(x), len(y)); gx, gy = np.gradient(z, 1.5); _r = lo, np.hypot(gx, gy).astype(np.float32)
    return map_coordinates(_r[1], ((P - _r[0]) / 1.5).T, order=1, mode="nearest")


def wood(P, z):
    """Where trees can stand, 0 .. 1: below the tree line, which runs higher in some places than in others."""
    a, b = _G.TREES; return sst(b, a - 8, z + 13 * fbm(P[:, 0] / 85, P[:, 1] / 85, 91, 3))


TREE = ("spruce_edge", "spruce_deep", "birch", "pine", "young_spruce", "small_birch", "rowan", "sapling", "stump", "log", "root_plate", "shrub")
def dry(q, name=""):
    """One class of plants without those in the fjord, on the walls of rock and in the tunnel; near the tree line the trees are fewer and smaller, spruces end earlier than birches."""
    P = q["p"][:, :2].astype(float); z = q["p"][:, 2].astype(float); D = away(P); r = np.random.default_rng(31); g = tilt(P); k = z > WATER_LEVEL + .3; h, along, across = nose(P); k &= ~((np.abs(along) < 28) & (np.abs(across) < 7.5))
    for a, b, stay in _G.VIEWS:
        if name in TREE: s, d = place(P); k &= ~((s > a) & (s < b) & (d < -3)) | (r.random(len(P)) < (min(1, 4 * stay) if name in ("shrub", "sapling") else stay))
    for line, wide in ((_beds[0][0], 6.3), (_water, 3.0)): k &= line.query(P)[0] > wide
    if name in TREE: line = wood(P, z + (16 if "spruce" in name else 6 if name == "pine" else -4 if name in ("rowan", "shrub") else 0)); k &= (r.random(len(P)) < line) & (g < (.95 if D.size else 1)); q = dict(q, scale=(q["scale"] * (.52 + .48 * line)).astype(np.float32))
    elif name != "leaf": k &= g < (1.5 if name in ("heather", "grass_tall", "moss", "stone") else 1.05)
    if name in ("grass_tall", "heather", "bracken", "sedge"): k &= (D < 19) | (r.random(len(P)) < sst(70, 100, z))                                                        # under trees nobody sees them from the road
    return {a: v[k] for a, v in q.items()}


def picture(path):
    from PIL import Image
    ims = []
    for mid, size in ((MID, SIZE), (np.array([150.0, 1180.0]), 2700.0)):
        n = 1100; X, Y = np.meshgrid(mid[0] - size / 2 + (np.arange(n) + .5) * size / n, mid[1] + size / 2 - (np.arange(n) + .5) * size / n); P = np.stack([X.ravel(), Y.ravel()], 1); z, D = height(P); z = z.reshape(n, n); D = D.reshape(n, n); gy, gx = np.gradient(z, size / n); N = np.stack([-gx, gy, np.ones_like(z)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = np.clip(N @ np.array([-.50, -.45, .74]), 0, 1); rock = sst(.32, .5, 1 - N[..., 2])[..., None]
        c = np.array([.24, .34, .12]) * (1 - sst(100, 150, z))[..., None] + np.array([.55, .40, .18]) * sst(100, 150, z)[..., None]; c = c * (1 - rock) + np.array([.45, .44, .44]) * rock; w = sst(_G.SNOW, _G.SNOW + 160, z)[..., None] * (1 - .7 * rock); c = c * (1 - w) + .95 * w; im = c * (.25 + .9 * L[..., None]); im[z < -6] = (.10, .25, .33); im[D < size / 700] = (1, .2, .1); ims.append((np.clip(im, 0, 1) ** (1 / 1.6) * 255).astype(np.uint8)); print("heights", z.min().round(1), z.max().round(1))
    Image.fromarray(np.concatenate(ims, 1)).save(path)


if __name__ == "__main__":
    if not os.path.exists(FILE) or "--new" in sys.argv: build()
    if len(sys.argv) > 1 and sys.argv[1] != "--new": picture(sys.argv[1])
