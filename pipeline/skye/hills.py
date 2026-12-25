"""The country around a road of Skye as the game draws it: hills.pack (one mesh from the edge of the land beside the road out to 7 km) and three pictures seen from above, hills_color.avif, hills_shape.avif (slope), hills_light.avif (both suns, open sky).

    FILM_DIR=<BUILD_DIR>/film BUILD_DIR=... STAGE_OUT=... RELIEF=... python hills.py [ground] [mesh] [pictures]

The mesh is one height field, split into triangles only where the eye would see the difference from the road (RTIN, after Evans, Kirkpatrick and Townsend; the errors as in mapbox/martini). It ends below the land of land.pack like a roof tile below the next one.
Behind both ends of the stage the land near the road is a mirror image (src/world/ends.ts); there the hills take the same heights and lose them slowly further out."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "stage"), os.path.join(os.environ["FILM_DIR"], "assets")]; sys.dont_write_bytecode = True
import numpy as np
from numba import njit, prange
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, map_coordinates
from film import BUILD, R, publish
import skye_relief as RE, env_build as E
OUT = os.environ["STAGE_OUT"]; T0 = time.time(); log = lambda *a: print(f"[{time.time() - T0:5.1f}s]", *a, flush=True); sst, fbm = RE.sst, RE.fbm
FINE = .0028, .25                                                                  # how far the mesh may lie beside the land: share of the distance to the road, metres at least
N = 4096; CELL = RE.SIZE / N; LO = RE.MID - RE.SIZE / 2; SEA = -6.0; UNIT = .02; LOW = -60.0; TILES = 14; L = R.L; SUNS = getattr(RE, "SUNS", ((212.0, 13.0), (-100.0, 8.0))); FLOOR = getattr(RE, "FLOOR", 8.0)                 # azimuth, elevation as in src/game/stage.ts
A0, A1 = R.centre(np.array([0.0, L]))[:, :2], R.ahead(np.array([0.0, L]))[:, :2]; PLANES = ((A0[0], -A1[0]), (A0[1], A1[1]))


def fold(P):
    P = P.copy()
    for c, a in PLANES: e = (P - c) @ a; P -= 2 * np.maximum(e, 0)[:, None] * a
    return P


def behind(P): return np.max([(P - c) @ a for c, a in PLANES], 0) > 0


def plain(P, D):
    """The land without mirrors: env_build.outer() far from the road, and a quiet floor of the glen where that knows nothing any more."""
    x, y = P[:, 0], P[:, 1]; u = sst(150, 900, D); return RE.coast(P, E.lerp(E.base, P) * (1 - u) + FLOOR * u + RE.relief(P, D) + 3.4 * R.fbm(x / 80, y / 80, 81, 2) + 1.0 * R.fbm(x / 19, y / 19, 82, 3), D)


def ground():
    """Heights on the grid (N + 1)², distance from the road, and how far inside the land beside the road each point lies (< 0 = outside)."""
    x = LO[0] + np.arange(N + 1) * CELL; y = LO[1] + np.arange(N + 1) * CELL; h = np.zeros((N + 1, N + 1), np.float32); D = np.zeros_like(h); cov = np.zeros((N + 1, N + 1), bool); lo, hi = RE.ALL.min(0) - 160, RE.ALL.max(0) + 160
    for i0 in range(0, N + 1, 256):
        X, Y = np.meshgrid(x[i0:i0 + 256], y, indexing="ij"); P = np.stack([X.ravel(), Y.ravel()], 1); d = RE.away(P); z = plain(P, d); b = behind(P) & (d < 520)
        if b.any(): Q = fold(P[b]); w = sst(140, 500, d[b]); z[b] = plain(Q, d[b]) * (1 - w) + z[b] * w
        q = (P[:, 0] > lo[0]) & (P[:, 0] < hi[0]) & (P[:, 1] > lo[1]) & (P[:, 1] < hi[1]) & (d < 150); c = np.zeros(len(P), bool)
        if q.any(): s, e = E.sd(fold(P[q])); c[q] = (np.abs(e) < 134) & (~behind(P[q]) | (s < 318) | (s > L - 322))
        h[i0:i0 + 256] = z.reshape(X.shape); D[i0:i0 + 256] = d.reshape(X.shape); cov[i0:i0 + 256] = c.reshape(X.shape)
    i0, i1 = ((lo - LO) / CELL).astype(int) - 20, ((hi - LO) / CELL).astype(int) + 20; k = np.s_[i0[0]:i1[0], i0[1]:i1[1]]; inside = np.full_like(h, -999); inside[k] = (distance_transform_edt(cov[k]) - distance_transform_edt(~cov[k])) * CELL
    far = np.load(os.path.join(os.environ["FILM_DIR"], "sim", "env_far.npz")); v = far["v"][np.abs(far["d"]) > 118]; v = v[~behind(v[:, :2])]; g = map_coordinates(h, ((v[:, :2] - LO) / CELL).T, order=1); log("height against the land beside the road, m:", np.percentile(g - v[:, 2], [1, 50, 99]).round(2))
    return h, D, inside


@njit(cache=True)
def errors(h, w, size):
    g = size + 1; e = np.zeros(g * g, np.float32); H = h.ravel(); W = w.ravel(); n = size * size * 2 - 2; parents = n - size * size
    for i in range(n - 1, -1, -1):
        k = i + 2; ax = ay = bx = by = cx = cy = 0
        if k & 1: bx = by = cx = size
        else: ax = ay = cy = size
        k >>= 1
        while k > 1:
            mx, my = (ax + bx) >> 1, (ay + by) >> 1
            if k & 1: bx, by, ax, ay = ax, ay, cx, cy
            else: ax, ay, bx, by = bx, by, cx, cy
            cx, cy = mx, my; k >>= 1
        mx, my = (ax + bx) >> 1, (ay + by) >> 1; cx, cy = mx + my - ay, my + ax - mx; m = my * g + mx; v = max(e[m], abs((H[ay * g + ax] + H[by * g + bx]) * .5 - H[m]) * W[m])
        if i < parents: v = max(v, e[((ay + cy) >> 1) * g + ((ax + cx) >> 1)], e[((by + cy) >> 1) * g + ((bx + cx) >> 1)])
        e[m] = v
    return e


@njit(cache=True)
def split(e, size, out):
    g = size + 1; st = np.empty((64, 6), np.int64); n = 0; k = 0
    for a in ((0, 0, size, size, size, 0), (size, size, 0, 0, 0, size)):
        st[0] = a; k = 1
        while k:
            k -= 1; ax, ay, bx, by, cx, cy = st[k]; mx, my = (ax + bx) >> 1, (ay + by) >> 1
            if abs(ax - cx) + abs(ay - cy) > 1 and e[my * g + mx] > 1: st[k] = (cx, cy, ax, ay, mx, my); st[k + 1] = (bx, by, cx, cy, mx, my); k += 2
            else: out[n] = (ay * g + ax, by * g + bx, cy * g + cx); n += 1
    return n


@njit(parallel=True, cache=True)
def shadow(h, cell, dx, dy, tan, reach):
    """Highest edge above the ray to the sun, as an angle: > 0 = in the shadow."""
    n = h.shape[0]; o = np.full((n, n), -1e3, np.float32); top = h.max()
    for i in prange(n):
        for j in range(n):
            t = 1.5; b = -1e3
            while t * cell < reach:
                x, y = i + dx * t, j + dy * t; a, c = int(x), int(y)
                if a < 0 or c < 0 or a >= n - 1 or c >= n - 1: break
                u, v = x - a, y - c; z = (h[a, c] * (1 - v) + h[a, c + 1] * v) * (1 - u) + (h[a + 1, c] * (1 - v) + h[a + 1, c + 1] * v) * u; b = max(b, (z - h[i, j]) / (t * cell) - tan)
                if h[i, j] + t * cell * tan > top: break
                t *= 1.02; t += .5
            o[i, j] = b
    return o


def avif(name, a, q): f = os.path.join(OUT, name); im = np.round(np.clip(a, 0, 1) * 255).astype(np.uint8).transpose(1, 0, 2); Image.fromarray(im).save(f + ".tmp.avif", quality=q, subsampling="4:4:4", speed=5); os.replace(f + ".tmp.avif", f); log(name, a.shape, os.path.getsize(f) // 1000, "kB")


def mesh(h, D, inside, more=()):
    """more: other shapes, each (points in metres of the world, triangles)"""
    wet = binary_dilation(h < SEA + .4, iterations=3) if RE.WATER is not None else np.zeros(h.shape, bool); z = np.maximum(h, SEA); z = z - np.where((inside > -25) & ~wet, .30 * sst(-25, -2, inside) + .16 * np.maximum(inside, 0), 0); core = (inside > 8) & ~wet                       # a loch beside the road goes on below the land: that is its water
    if getattr(RE, "CLIFFS", False): z = np.where(wet & (inside > 3), SEA, z)                 # the beach is that of land.pack alone
    tol = np.clip(FINE[0] * D, FINE[1], 16); w = (1 / tol).astype(np.float32); w[core] = 0; e = z.astype(np.float32); err = errors(e.T, w.T, N); ring = (inside > -4) & (inside < 13); ring[1::2] = False; ring[:, 1::2] = False; ring = ring.T.ravel()
    # the ring where both lands overlap is split finely: every larger triangle above it as well
    w2 = np.where(ring.reshape(N + 1, N + 1), 1e6, 0).astype(np.float32); bump = np.zeros((N + 1, N + 1), np.float32); bump[::2, ::2] = ((np.add.outer(np.arange(N // 2 + 1), np.arange(N // 2 + 1)) % 2) * 1.0); err = np.maximum(err, errors(bump, w2, N))
    tri = np.empty((4000000, 3), np.int64); n = split(err, N, tri); tri = tri[:n]; c = core.T.ravel(); tri = tri[~c[tri].all(1)]; Z = z.T.ravel(); sea = (Z[tri] <= SEA + 1e-3).all(1); log("triangles", len(tri), "of them water", int(sea.sum()))
    # tiles, near ones first
    ix, iy = tri % (N + 1), tri // (N + 1); q = (np.minimum(ix.mean(1) * TILES / N, TILES - 1).astype(int) * TILES + np.minimum(iy.mean(1) * TILES / N, TILES - 1).astype(int)); o = np.argsort(q, kind="stable"); tri, q = tri[o], q[o]; a = np.stack([tri % (N + 1), tri // (N + 1)], -1).astype(float); b, d = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; up = b[:, 0] * d[:, 1] - b[:, 1] * d[:, 0]; tri[up < 0] = tri[up < 0][:, [0, 2, 1]]
    u, first, inv = np.unique(tri.ravel(), return_index=True, return_inverse=True); rank = np.empty(len(u), int); order = np.argsort(first); rank[order] = np.arange(len(u)); u = u[order]; ib = rank[inv].reshape(-1, 3).astype(np.uint32); vz = np.round((Z[u] - LOW) / UNIT); assert vz.min() > 0 and vz.max() < 65535, (vz.min(), vz.max())
    vb = np.stack([u % (N + 1), u // (N + 1), vz, 0 * u], 1).astype(np.uint16); ch = []
    for t in np.unique(q): k = np.nonzero(q == t)[0]; p = vb[ib[k].ravel()].astype(float); ch.append([k[0] * 3, len(k) * 3, *(LO + p[:, :2].min(0) * CELL), p[:, 2].min() * UNIT + LOW, *(LO + p[:, :2].max(0) * CELL), p[:, 2].max() * UNIT + LOW])
    for V, F in more:
        a = (V[:, :2] - LO) / CELL; q = np.floor(a); f = np.minimum(((a - q) * 256).astype(int), 255); r = np.round((V[:, 2] - LOW) / UNIT); ch.append([ib.size, F.size, *V.min(0), *V.max(0)]); ib = np.concatenate([ib, (F + len(vb)).astype(np.uint32)]); vb = np.concatenate([vb, np.c_[q, r, f[:, 0] | f[:, 1] << 8].astype(np.uint16)])
    publish("hills.pack", dict(lo=LO.tolist(), cell=CELL, low=LOW, unit=UNIT, size=RE.SIZE, sea=SEA, tiles=len(ch), note="vb: x, y in cells from lo, height (times unit, from low), parts of a cell (x + 256 y, of 256). chunks: first index, count, box (x0 y0 z0 x1 y1 z1)."), dict(vb=vb, ib=ib.ravel(), chunks=np.array(ch, np.float32)), dict(vb="vertex", ib="index")); log("points", len(vb), "chunks", len(ch))


def pictures(h, D):
    n = 2048; x = LO[0] + (np.arange(n) + .5) * RE.SIZE / n; y = LO[1] + (np.arange(n) + .5) * RE.SIZE / n; X, Y = np.meshgrid(x, y, indexing="ij"); c = RE.SIZE / n; H = h[:-1, :-1]; H = (H[::2, ::2] + H[1::2, ::2] + H[::2, 1::2] + H[1::2, 1::2]) / 4; Dn = D[1::2, 1::2]; gl = 8 + 0 * H
    gx, gy = np.gradient(gaussian_filter(H, 1.0), c); steep = np.degrees(np.arctan(np.hypot(gx, gy))); flow = np.load(RE.FILE)["flow"]; flow = np.repeat(np.repeat(flow, 2, 0), 2, 1); flow = gaussian_filter(flow, 1.0)
    f = lambda k, s, o=4: fbm(X / k, Y / k, s, o); a, b, m = f(420, 51), f(130, 52), f(38, 53, 3); q = np.min([RE.segment(X, Y, p, r) for p, r in zip(RE.RIDGE[:-1], RE.RIDGE[1:])], 0); black = sst(2100, 1100, q + 300 * a)
    # bare rock where it is steep or high, crags in bands along the slope; scree below them, grass up to 350 m
    hi = H + 90 * b + 60 * a; rock = np.clip(sst(30, 43, steep + 9 * m + 5 * b) * sst(110, 300, hi) + .7 * sst(520, 760, hi) * (.55 + .5 * m), 0, 1); rock = np.maximum(rock, black * sst(170, 380, hi + 6 * (steep - 24))); rock = np.maximum(rock, sst(36, 47, steep + 6 * m) * sst(25, 70, hi)) if RE.EDGE is not None else rock; scree = (.75 * sst(23, 33, steep + 8 * b + 5 * m) * sst(230, 480, hi) + .5 * sst(380, 620, hi)) * (1 - rock)
    crag = np.abs(f(46, 54, 4)) * 1.7 + np.abs(f(17, 55, 3)) * .8; H2 = H - rock * crag * (9 + 7 * black) + scree * 1.0 * f(23, 56, 3) + (1 - rock) * (1.1 * f(30, 57, 3) * sst(200, 700, Dn)); nx, ny = np.gradient(H2, c); l = 1 / np.sqrt(nx * nx + ny * ny + 1); avif("hills_shape.avif", np.stack([-nx * l * .5 + .5, -ny * l * .5 + .5, rock], -1), 80); log("rock", rock.mean().round(3))
    C = lambda *v: np.array(v)[None, None]; mix = lambda p, r, k: p + (r - p) * np.clip(k, 0, 1)[..., None]; straw, rust, olive, dark = C(.245, .150, .046), C(.205, .092, .028), C(.118, .104, .036), C(.070, .046, .026)
    g = mix(straw * np.ones((n, n, 1)), rust, sst(-.18, .30, a + .55 * b + .3 * m)); g = mix(g, olive, .75 * sst(.10, .42, f(260, 58) + .4 * m) + .45 * sst(4.2, 6.5, flow)); g = mix(g, dark, .70 * sst(.12, .40, f(75, 59) + .3 * f(300, 60)) + .35 * sst(5.6, 7.5, flow) * (steep < 25)); g = mix(g, C(.118, .092, .046), .7 * sst(120, 420, hi)); g = mix(g, C(.085, .080, .034), .55 * sst(16, 30, steep)); g *= (1 + .22 * m)[..., None]
    r = mix(C(.150, .118, .100) * np.ones((n, n, 1)), C(.052, .054, .062), black); r *= (1 + .55 * f(60, 61, 4) - .35 * (crag - .5))[..., None]; s = mix(C(.150, .112, .088) * np.ones((n, n, 1)), C(.098, .096, .098), black) * (1 + .25 * m)[..., None]; col = mix(mix(g, s, scree), r, rock)
    col = np.clip(col, .004, 1); avif("hills_color.avif", np.where(col < .0031308, 12.92 * col, 1.055 * col ** (1 / 2.4) - .055), 72)
    h1 = np.maximum((H2[::2, ::2] + H2[1::2, ::2] + H2[::2, 1::2] + H2[1::2, 1::2]) / 4, SEA).astype(np.float32); lit = []
    for az, el in SUNS: t = np.radians(az); o = shadow(h1, 2 * c, np.sin(t), np.cos(t), np.tan(np.radians(el)), 6000.0); lit.append(1 - sst(-.012, .012, o)); far = Dn[::2, ::2] < 40; log("sun", az, "highest edge along the road", np.degrees(np.arctan(o[far].max() + np.tan(np.radians(el)))).round(1), "degrees, sun at", el)
    ao = np.ones_like(h1)
    for k in (2, 5, 12, 28): ao *= 1 - .55 * np.clip((gaussian_filter(h1, k) - h1) / (k * 2 * c) * 2.0, 0, .8)
    avif("hills_light.avif", np.stack([*lit, ao], -1), 80)


if __name__ == "__main__":
    F = os.path.join(BUILD, "hills_ground.npz"); steps = sys.argv[1:] or ["ground", "mesh", "pictures"]
    if "ground" in steps: h, D, inside = ground(); log("heights", h.min().round(1), h.max().round(1)); np.savez(F, h=h, D=D, inside=inside)
    else: q = np.load(F); h, D, inside = q["h"], q["D"], q["inside"]
    if "mesh" in steps: mesh(h, D, inside)
    if "pictures" in steps: pictures(h, D)
