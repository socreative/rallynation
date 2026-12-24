"""The country around a road in Dorset as the game draws it: the same files as on Skye (pipeline/skye/hills.py does the mesh), other colours, and rocks that no height field can hold: stacks and an arch, one more shape each in hills.pack.

    FILM_DIR=<BUILD_DIR>/film BUILD_DIR=... STAGE_OUT=... python hills.py [ground] [mesh] [pictures]

hills_shape.avif: x, y of the normal of the grass as if the land had no edge; blue = metres to the water line, 0 .. 255 = -100 .. 100 (the shader knows the cliffs by their steepness, and needs this one for beach, surf and shallow water)."""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); _s = importlib.util.spec_from_file_location("skye_hills", os.path.join(HERE, "..", "skye", "hills.py")); H = importlib.util.module_from_spec(_s); sys.modules[_s.name] = H; _s.loader.exec_module(H)
import numpy as np
from scipy.ndimage import gaussian_filter
RE, R, SEA, LO, sst, fbm, log = H.RE, H.R, H.SEA, H.LO, H.sst, H.fbm, H.log; N = R._N


# ---------------------------------------------------------------- rocks in the sea
def surface(f, lo, step):
    """Surface nets: the surface f = 0 of a field (inside > 0) as points and triangles that look outwards."""
    s = f > 0; n = np.array(f.shape); P = np.zeros((*(n - 1), 3)); c = np.zeros(n - 1); g = np.indices(n - 1).transpose(1, 2, 3, 0).astype(float); at = lambda a, o: a[o[0]:n[0] - 1 + o[0], o[1]:n[1] - 1 + o[1], o[2]:n[2] - 1 + o[2]]
    for ax in range(3):
        for u in (0, 1):
            for v in (0, 1):
                o = np.insert([u, v], ax, 0); e = o.copy(); e[ax] = 1; a, b = at(f, o), at(f, e); m = (a > 0) != (b > 0); t = np.where(m, a / np.where(m, a - b, 1), 0); q = g + o; q[..., ax] += t; P[m] += q[m]; c += m
    on = c > 0; ids = np.full(n - 1, -1); ids[on] = np.arange(on.sum()); V = lo + P[on] / c[on][:, None] * step; F = []
    for ax in range(3):
        d = np.eye(3, dtype=int)[ax]; a, b = s, np.roll(s, -1, ax); m = a != b; m[tuple(slice(None) if i != ax else -1 for i in range(3))] = False; i = np.argwhere(m); u, v = np.eye(3, dtype=int)[(ax + 1) % 3], np.eye(3, dtype=int)[(ax + 2) % 3]; i = i[(i[:, (ax + 1) % 3] > 0) & (i[:, (ax + 2) % 3] > 0) & (i < n - 1).all(1)]
        q = np.stack([ids[tuple((i - x).T)] for x in (u + v, v, 0 * u, u)], 1); k = s[tuple(i.T)]; q[~k] = q[~k][:, ::-1]; F += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    F = np.concatenate(F); return smooth(V, F), F


def lumps(x, y, z, seed): return fbm(x / 9 + z / 17, y / 9 - z / 21, seed, 2) + .45 * fbm((x + y) / 9, z / 5.2, seed + 5, 1) + .45 * fbm((x - y) / 9, z / 5.2 + 9, seed + 6, 1)      # nothing finer than three steps of the mesh: the shader does the rest


def smooth(V, F, rounds=6):
    """Takes the steps out of the points (Taubin: in and out again, so that the rock keeps its size). Every triangle is shaded flat."""
    from scipy.sparse import coo_matrix
    i = F[:, [0, 1, 2]].ravel(); j = F[:, [1, 2, 0]].ravel(); A = coo_matrix((np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, i])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; w = np.maximum(np.asarray(A.sum(1)), 1)
    for _ in range(rounds):
        for k in (.60, -.62): V = V + k * (A @ V / w - V)
    return V


def stack(x, y, r, top, seed):
    """A pillar: washed out at its foot, steep, with a round cap."""
    st = max(1.0, r / 10); k = r * 1.7; ax = [np.arange(-k, k + st, st)] * 2 + [np.arange(-3, top + 4, st)]; X, Y, Z = np.meshgrid(*ax, indexing="ij"); w = lumps(X + x, Y + y, Z, seed); lean = .05 * Z
    wide = r * (1 - .22 * np.clip(Z / top, 0, 1) - .12 * np.exp(-((Z - 1.5) / 2.2) ** 2)); f = np.minimum(wide - np.hypot((X - lean) * 1.12, Y * .92) + .22 * r * w, (top * (1 - .20 * ((X / r) ** 2 + (Y / r) ** 2)) - Z) * .9 + .8 * w); f[0] = f[-1] = f[:, 0] = f[:, -1] = f[:, :, 0] = f[:, :, -1] = -1; return surface(f, np.array([x - k, y - k, SEA - 3]), st)


def arch(x, y, turn, long, wide, top, seed):
    """A wall of rock that runs out into the sea from (x, y), towards `turn`, with a gate that the waves have cut: neck, arch, outer foot."""
    st = 1.25; ax = [np.arange(-24, long + 8, st), np.arange(-wide * 1.6, wide * 1.6 + st, st), np.arange(-3, top + 5, st)]; U, V, Z = np.meshgrid(*ax, indexing="ij"); a = np.radians(turn); ex, ey = np.sin(a), np.cos(a); w = lumps(x + U * ex + V * ey, y + U * ey - V * ex, Z, seed); q = np.clip(U / long, 0, 1)
    back = top * (1.02 - .10 * np.sin(q * 9) - .16 * q - .75 * sst(.86, 1.04, q)); half = wide * (.92 - .42 * np.clip(Z / top, 0, 1) - .10 * np.sin(q * 7 + 1)); body = np.minimum(np.minimum(half - np.abs(V - 1.6 * np.sin(q * 5)), (back - Z) * .8), (long * (1 - .10 * Z / top) - U) * .9)
    gate = (1 - np.sqrt(((U - .70 * long) / (.135 * long)) ** 2 + (np.maximum(Z - .10 * top, 0) / (.66 * top)) ** 2)) * .14 * long; f = np.minimum(body + 1.5 * w, -gate + 1.0 * w); f[0] = f[-1] = f[:, 0] = f[:, -1] = f[:, :, 0] = f[:, :, -1] = -1; P, F = surface(f, np.array([ax[0][0], ax[1][0], SEA - 3]), st)
    return np.stack([x + P[:, 0] * ex + P[:, 1] * ey, y + P[:, 0] * ey - P[:, 1] * ex, P[:, 2]], 1), F[:, ::-1]


def rocks():
    out = [stack(*q, 70 + i) for i, q in enumerate(N.STACKS)] + [arch(*q, 90 + i) for i, q in enumerate(N.ARCHES)]; log("rocks", [(len(v), len(f)) for v, f in out]); return out


# ---------------------------------------------------------------- pictures from above
def fields(X, Y, D, steep):
    """Which field a point belongs to (a number 0..1 for its crop, another one for its tone) and how near its hedge is, metres. Fields are cells around scattered points, a little turned to each other."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(5); g = 210.0; n = int(RE.SIZE / g) + 2; i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij"); p = np.stack([LO[0] + (i + .5 * (j % 2) + r.uniform(-.27, .27, i.shape)) * g, LO[1] + (j + r.uniform(-.27, .27, i.shape)) * g * 1.15], -1).reshape(-1, 2); q = np.stack([X + 14 * fbm(X / 160, Y / 160, 21, 2), Y + 14 * fbm(X / 160, Y / 160, 22, 2)], -1).reshape(-1, 2)
    d, k = cKDTree(p).query(q, k=2, workers=-1); a, b = p[k[:, 0]], p[k[:, 1]]; e = np.abs(((q - (a + b) / 2) * (b - a)).sum(1)) / np.hypot(*(b - a).T); c, t = r.random(len(p)), r.random(len(p)); return c[k[:, 0]].reshape(X.shape), t[k[:, 0]].reshape(X.shape), e.reshape(X.shape)


def pictures(h, D):
    n = 2048; c = RE.SIZE / n; x = LO[0] + (np.arange(n) + .5) * c; y = LO[1] + (np.arange(n) + .5) * c; X, Y = np.meshgrid(x, y, indexing="ij"); Dn = D[1::2, 1::2]; P = np.stack([X.ravel(), Y.ravel()], 1); e = RE.shore(P).reshape(n, n)
    for (x0, y0, r0, *_) in N.STACKS: e = np.maximum(e, 1.05 * r0 - np.hypot(X - x0, Y - y0))                                             # surf around the rocks as well
    for x0, y0, turn, long, wide, *_ in N.ARCHES:
        for u in (*np.linspace(0, .52, 6), .90): e = np.maximum(e, .9 * wide - np.hypot(X - x0 - u * long * np.sin(np.radians(turn)), Y - y0 - u * long * np.cos(np.radians(turn))))
    land = RE.shore(P).reshape(n, n); coast, RE.coast = RE.coast, lambda P, z, D: z; top = np.concatenate([H.plain(q, d) for q, d in zip(np.array_split(P, 16), np.array_split(Dn.ravel(), 16))]).reshape(n, n); RE.coast = coast                                      # the land as if there were no sea
    f = lambda k, s, o=4: fbm(X / k, Y / k, s, o); a, b, m = f(420, 51), f(130, 52), f(38, 53, 3); T = top + .8 * f(34, 57, 3) * sst(150, 500, Dn); gx, gy = np.gradient(gaussian_filter(T, .8), c); l = 1 / np.sqrt(gx * gx + gy * gy + 1); steep = np.degrees(np.arctan(np.hypot(gx, gy)))
    H.avif("hills_shape.avif", np.stack([-gx * l * .5 + .5, -gy * l * .5 + .5, np.clip(.5 + e / 200, 0, 1)], -1), 88)
    C = lambda *v: np.array(v)[None, None]; mix = lambda p, r, k: p + (r - p) * np.clip(k, 0, 1)[..., None]; one = np.ones((n, n, 1))
    # the open down: short grass, greener where it stays damp, straw where it is thin, gorse in drifts
    g = mix(C(.142, .165, .050) * one, C(.105, .145, .038), sst(-.15, .30, a + .5 * b)); g = mix(g, C(.195, .185, .070), .6 * sst(.05, .40, b + .5 * m) * sst(6, 18, steep)); gorse = sst(.16, .30, f(95, 58) + .45 * m) * sst(60, 160, Dn) * sst(1500, 700, Dn) * sst(3, 9, steep); bloom = sst(-.1, .35, f(20, 59, 2)); g = mix(g, C(.050, .070, .018) + (C(.330, .235, .012) - C(.050, .070, .018)) * (.55 * bloom[..., None]), .80 * gorse)
    # farmland behind it and on flat ground
    crop, tone, edge = fields(X, Y, Dn, steep); farm = sst(330, 420, Dn + 60 * b) * sst(12.5, 9.5, steep + 2 * m) * sst(70, 130, land); K = np.array([(.0, .118, .165, .042), (.34, .155, .190, .060), (.52, .205, .205, .082), (.66, .260, .225, .095), (.78, .085, .135, .036), (.88, .240, .230, .070), (.96, .230, .190, .135)]); i = np.searchsorted(K[:, 0], crop, side="right") - 1; col = K[i][..., 1:] * (.88 + .24 * tone[..., None]) * (1 + .10 * m[..., None]); g = mix(g, col, farm)
    hedge = sst(7.0, 3.0, edge) * (f(60, 60, 2) < .30) * farm; wood = sst(.20, .26, f(520, 61, 3) + .12 * m) * sst(450, 700, Dn) * sst(160, 300, land); g = mix(g, C(.038, .062, .018), .9 * np.maximum(hedge, wood)); g = g * C(1.12, .97, .92) * (1 + .10 * m + .08 * b)[..., None]
    g = np.clip(np.where((land < -4)[..., None], C(.13, .135, .05), g), .004, 1); H.avif("hills_color.avif", np.where(g < .0031308, 12.92 * g, 1.055 * g ** (1 / 2.4) - .055), 74); log("gorse", gorse.mean().round(4), "farm", farm.mean().round(2), "wood", wood.mean().round(2))
    # light: shadows of a few clouds far from the road, open sky
    half = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4; h1 = np.maximum(half(h[:-1:2, :-1:2]), SEA); cloud = 1 - .72 * sst(.10, .34, half(f(1500, 62, 4))) * sst(500, 1300, half(Dn)); ao = np.ones_like(h1)
    for k in (2, 5, 12): ao *= 1 - .45 * np.clip((gaussian_filter(h1, k) - h1) / (k * 2 * c) * 2.0, 0, .8)
    H.avif("hills_light.avif", np.stack([cloud, cloud, ao], -1), 80)


if __name__ == "__main__":
    F = os.path.join(H.BUILD, "hills_ground.npz"); steps = sys.argv[1:] or ["ground", "mesh", "pictures"]
    if "ground" in steps: h, D, inside = H.ground(); log("heights", h.min().round(1), h.max().round(1)); np.savez(F, h=h, D=D, inside=inside)
    else: q = np.load(F); h, D, inside = q["h"], q["D"], q["inside"]
    if "mesh" in steps: H.mesh(h, D, inside, rocks())
    if "pictures" in steps: pictures(h, D)
