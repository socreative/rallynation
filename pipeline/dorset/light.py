"""Light and the drive of the computer for a road in Dorset: nothing stands before the sky, so the formula of Skye (pipeline/skye/light.py) does, with two skies: the closed one of the film, and a summer day with clouds of its own (sky.py), which takes the place of the evening as in Finland.

    FILM_DIR=<BUILD_DIR>/film BUILD_DIR=... STAGE_OUT=... python light.py [light] [sun] [drive]"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; _s = importlib.util.spec_from_file_location("skye_light", os.path.join(HERE, "..", "skye", "light.py")); SK = importlib.util.module_from_spec(_s); _s.loader.exec_module(SK)
import numpy as np
sys.path.insert(0, HERE); import sky as SKY; hdr, N, L, A = SK.hdr, SK.N, SK.L, SK.A; PIT = getattr(N, "QUARRY", False); SK.MOOR = np.array([.33, .31, .26] if PIT else [.30, .22, .13] if getattr(N, "SAND", False) else [.105, .135, .042])                                 # what the grass throws back
AZ, EL = np.radians(N.SUN); AHEAD = np.array([np.sin(AZ), np.cos(AZ)]); DIR = np.array([AHEAD[0] * np.cos(EL), AHEAD[1] * np.cos(EL), np.sin(EL)]); SUN = np.array([1, .93, .79]) * 4.5       # third sun of src/app/frame.ts


def light():
    m, sky = SK.read_pack(os.path.join(A, "sky", "sky.pack")); up = np.array(m["openUp"]); six = np.array([(hdr.sh9(np.array(n, float))[:, None] * sky["sh_up"]).sum(0) for n in SK.SIDES]); six[5] = 0; six[4] = up; six = np.maximum(six, 0); g = SK.Grid(S=int(L / N.LIGHT["ds"]) + 1, ds=N.LIGHT["ds"]); c = SK.cube(six, up); print("closed", c.round(3).tolist())
    e, E = SK.read_pack(os.path.join(A, "sky", "evening.pack")); d, dw = hdr.directions(256, 512); cover, shade = SKY.clouds(*N.SUN); s = SKY.sky(d, cover, shade, DIR) * (d[..., 2:] > 0); up2 = hdr.irradiance(s, d, dw, [0, 0, 1]); six2 = np.array([hdr.irradiance(s, d, dw, n) for n in SK.SIDES]); six2[5] = 0; c2 = SK.cube(six2, up2, SUN * DIR[2] / np.pi); print("summer", c2.round(3).tolist())
    old, _ = SK.read_pack(os.path.join(A, "stage", "light.pack")); o = np.load(os.path.join(os.environ["FILM_DIR"], "sim", "env_open.npz")); h, w = o["open"].T.shape; P = list(old["params"]); P[:4], P[6], P[14] = g.params()[:4], 4.0 if PIT else 3.0 if getattr(N, "SAND", False) else 2.0, .80; P[16:20] = [float(o["x0"]), float(o["y0"]), 1 / (3 * w), 1 / (3 * h)]; P[28:31] = up.tolist()
    meta = dict(old, open=dict(old["open"], x0=float(o["x0"]), y0=float(o["y0"]), w=w, h=h), params=[float(x) for x in P]); meta["ground"] = dict(old["ground"], up=up.tolist(), strips=N.LIGHT["strips"]); meta["amb"] = dict(old["amb"], ds=g.ds, S=g.S); SK.publish("light.pack", meta, dict(open=np.full((h, w), 255, np.uint8), amb=SK.volume(c, g.S, g)))
    e = dict(e, up=up2.tolist(), shade=True, sun=dict(azimuth=N.SUN[0], elevation=N.SUN[1]), amb=dict(e["amb"], s0=0.0, ds=g.ds, S=g.S), ground=dict(s0=L, strips=N.LIGHT["strips"] + 1, top=up2.tolist())); SK.publish("evening.pack", e, dict(clouds=cover, shade=shade, banks=np.zeros((h, w), np.uint8), amb=SK.volume(c2, g.S, g)))
    p = SK.plants(); v = np.sqrt((1 - .62 * p) * .985); strip = lambda a: v[np.clip(np.arange(SK.W) - SK.PAD + round(a / SK.TEXEL), 0, len(v) - 1)].T
    SK.avif("ground_light.avif", np.repeat(np.concatenate([strip(k * SK.STRIP) for k in range(N.LIGHT["strips"])])[..., None], 3, 2)); print("light on the ground beside the road", (v[:, 60:75] ** 2).mean().round(3))



def ground(g):
    """Walls throw shadows too: the ground itself in pieces of 16 m, those with something steep in them. It lies half a metre lower and further from the sun than it is, so that it does not darken itself. -> triangles around the foot of their piece, feet, height, reach."""
    z = g.z - .5; B = 16; tri, foot, size = [], [], []
    for j in range(0, g.h - B - 1, B):
        for i in range(0, g.w - B - 1, B):
            h = z[j:j + B + 1, i:i + B + 1]
            if max(np.abs(np.diff(h, axis=0)).max(), np.abs(np.diff(h, axis=1)).max()) < .75: continue                  # flatter than the sun is high: no shadow
            y, x = np.mgrid[0:B + 1, 0:B + 1] - B / 2; P = np.stack([x, y, h - h.min()], -1); a, b, c, d = P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]; tri += [np.concatenate(q, -1).reshape(-1, 9) for q in ((a, b, c), (a, c, d))]; foot.append((g.x0 + i + B / 2 + .8 * AHEAD[0] * -1, g.y0 + j + B / 2 - .8 * AHEAD[1], h.min())); size.append(np.ptp(h) + 1)
    return np.concatenate(tri).astype(np.float32), np.array(foot), np.array(size), 2 * B * B, B * .75


def sun():
    """No shadows on the open downs. On a beach they are what lets rocks, huts and tufts of grass stand on the sand, in a quarry what makes the walls high: baked as in the wood (pipeline/finland/light.py)."""
    if not (getattr(N, "THINGS", None) or PIT): return SK.sun()
    s = importlib.util.spec_from_file_location("finland_light", os.path.join(HERE, "..", "finland", "light.py")); F = importlib.util.module_from_spec(s); sys.modules["finland_light"] = F; s.loader.exec_module(F); g = F.Land(); tri = np.zeros((0, 9), np.float32)
    if getattr(N, "THINGS", None): import things; tri = things.triangles()
    def wood(least, grass):
        w = F.Wood(least); m, _ = F.plain("scatter.pack", os.path.join(F.OUT, "scatter.pack"))
        if not grass: k = ~np.isin(w.var, [i for i, n in enumerate(m["variants"]) if n.startswith("grass")]); w.var, w.foot, w.turn, w.size, w.wide = (q[k] for q in (w.var, w.foot, w.turn, w.size, w.wide))
        w.first, w.far_first = (np.append(q, len(w.tri)) for q in (w.first, w.far_first)); w.count, w.far_count = (np.append(q, len(tri)) for q in (w.count, w.far_count)); w.tri = np.concatenate([w.tri, tri]); w.var = np.append(w.var, len(w.first) - 1); w.foot = np.concatenate([w.foot, np.zeros((1, 3))]); w.turn = np.concatenate([w.turn, np.eye(3)[None]]); w.size, w.wide = np.append(w.size, 1e5), np.append(w.wide, 1e5)
        if PIT:
            t, f, h, k, r = ground(g); n = len(f); at = len(w.tri) + k * np.arange(n); print("walls that throw shadows:", n, "pieces"); w.var = np.append(w.var, len(w.first) + np.arange(n)); w.first, w.far_first = (np.append(q, at) for q in (w.first, w.far_first)); w.count, w.far_count = (np.append(q, np.full(n, k)) for q in (w.count, w.far_count)); w.tri = np.concatenate([w.tri, t]); w.foot = np.concatenate([w.foot, f]); w.turn = np.concatenate([w.turn, np.repeat(np.eye(3)[None], n, 0)]); w.size, w.wide = np.append(w.size, h), np.append(w.wide, np.full(n, r))
        return w
    F.sun(wood(.2, False), g, wood(.2, True))


if __name__ == "__main__": [dict(light=light, sun=sun, drive=SK.drive)[k]() for k in (sys.argv[1:] or ["light", "sun", "drive"])]
