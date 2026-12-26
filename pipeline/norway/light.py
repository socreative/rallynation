"""Light of the long road in Norway: what its trees leave of sun and sky, as in Finland (pipeline/finland/light.py does the work), under the sky with clouds of its own that hangs over Dorset (pipeline/dorset/sky.py). Below the rock the walls throw shadows too, as in the quarry; in the tunnel it is dark.

    FILM_DIR=<BUILD_DIR>/film BUILD_DIR=... STAGE_OUT=... python light.py [sun] [sky] [ground] [drive]"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True


def load(name, *path): s = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", *path)); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


sys.path.insert(0, os.path.join(HERE, "..", "dorset")); F = load("finland_light", "finland", "light.py"); SKY = load("clouds_of_dorset", "dorset", "sky.py")
import numpy as np
import skye_relief as RE
SK, N, L, hdr = F.SK, F.N, F.L, F.hdr; sst = SK.sst; F.LEAF, F.FLOOR = np.array([.230, .150, .042]), np.array([.105, .078, .034])                                # what golden crowns and brown grass throw back
if getattr(N, "WINTER", False): F.LEAF, F.ROAD, F.FLOOR = np.array([.215, .235, .245]), np.array([.560, .600, .640]), np.array([.700, .735, .780])                                          # spruces with snow on them, packed and lying snow
COVER = SHADE = None


def dark(P, up):
    """Share of the light that is left in the tunnel at points of the world, `up` metres over the ground; 1 outside."""
    q = N.NOSE; _, along, across = RE.nose(P); k = (N.TUNNEL[1] - N.TUNNEL[0]) / 2 - np.abs(along); return np.where((k > 0) & (np.abs(across) < 5.7) & (up < 7), .045 + .955 * np.exp(-k / 6.0), 1.0)


def put(name, meta, arrays):
    """The packs of Finland with what is different here: the number of the road for the shaders, the picture of the clouds."""
    if name == "light.pack": meta["params"][6] = 6.0 if getattr(N, "WINTER", False) else 5.0
    if name == "evening.pack": meta["shade"] = True; arrays = dict(arrays, clouds=COVER, shade=SHADE)
    SK.publish(name, meta, arrays)


def sky():
    global COVER, SHADE
    COVER, SHADE = SKY.clouds(*N.SUN); F.summer_sky = lambda d, clouds, reach: SKY.sky(d, COVER, SHADE, F.DIR); F.publish = put; old = F.nodes; g = F.Land()
    def nodes(ext, src, gs, D, d, P, six): old(ext, src, gs, D, d, P, six); six *= dark(P[:, :2] + [g.x0, g.y0], P[:, 2])[:, None, None, None]
    F.nodes = nodes; F.sky(F.Wood(), g)


def ground(g):
    """Walls throw shadows too: the ground itself in pieces of 16 m, those with something steep in them, not further from the road than the shadows are baked. It lies half a metre lower than it is, so that it does not darken itself."""
    from scipy.spatial import cKDTree
    z = g.z - .5; B = 16; tri, foot, size = [], [], []; road = cKDTree(np.stack([F.R.X[::20], F.R.Y[::20]], 1))
    for j in range(0, g.h - B - 1, B):
        for i in range(0, g.w - B - 1, B):
            h = z[j:j + B + 1, i:i + B + 1]
            if max(np.abs(np.diff(h, axis=0)).max(), np.abs(np.diff(h, axis=1)).max()) < .9 or road.query([g.x0 + i + B / 2, g.y0 + j + B / 2])[0] > 80: continue
            y, x = np.mgrid[0:B + 1, 0:B + 1] - B / 2; P = np.stack([x, y, h - h.min()], -1); a, b, c, d = P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]; tri += [np.concatenate(q, -1).reshape(-1, 9) for q in ((a, b, c), (a, c, d))]; foot.append((g.x0 + i + B / 2 - .8 * F.AHEAD[0], g.y0 + j + B / 2 - .8 * F.AHEAD[1], h.min())); size.append(np.ptp(h) + 1)
    return np.concatenate(tri).astype(np.float32), np.array(foot), np.array(size), 2 * B * B, B * .75


def sun():
    g = F.Land(); tri = np.zeros((0, 9), np.float32)
    if getattr(N, "THINGS", None): import things; tri = things.triangles()
    def wood(least, grass):
        w = F.Wood(least); m, _ = F.plain("scatter.pack", os.path.join(F.OUT, "scatter.pack")); t, f, h, k, r = ground(g); n = len(f); print("walls that throw shadows:", n, "pieces")
        if not grass: q = ~np.isin(w.var, [i for i, a in enumerate(m["variants"]) if a.startswith("grass")]); w.var, w.foot, w.turn, w.size, w.wide = (a[q] for a in (w.var, w.foot, w.turn, w.size, w.wide))
        for T, feet, hh, each, wide in ((t, f, h, k, np.full(n, r)), *([(tri, np.zeros((1, 3)), np.array([1e5]), len(tri), np.array([1e5]))] if len(tri) else [])):
            n = len(feet); at = len(w.tri) + each * np.arange(n); w.var = np.append(w.var, len(w.first) + np.arange(n)); w.first, w.far_first = (np.append(q, at) for q in (w.first, w.far_first)); w.count, w.far_count = (np.append(q, np.full(n, each)) for q in (w.count, w.far_count)); w.tri = np.concatenate([w.tri, T.astype(np.float32)]); w.foot = np.concatenate([w.foot, feet]); w.turn = np.concatenate([w.turn, np.repeat(np.eye(3)[None], n, 0)]); w.size, w.wide = np.append(w.size, hh), np.append(w.wide, wide)
        return w
    F.sun(wood(1.2, False), g, wood(.45, True))


if __name__ == "__main__": [dict(sun=sun, sky=sky, drive=SK.drive)[k]() for k in (sys.argv[1:] or ["sky", "sun", "drive"])]
