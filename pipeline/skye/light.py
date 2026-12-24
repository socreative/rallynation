"""Light, sun and the drive of the computer for a road of Skye, in the formats of Trollvei. There the light of a dense wood had to be traced; on open moor the whole sky is free, so a formula is enough:
half of the sky for a plate that stands upright, what the ground throws back from below, and darker ground between the plants (a blurred picture of where they stand).

    FILM_DIR=<BUILD_DIR>/film BUILD_DIR=... STAGE_OUT=... python light.py            light.pack ground_light.avif evening.pack sun.pack sun_volume.avif sun_ground.avif run.pack"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "light"), os.path.join(HERE, "..", "stage")]; sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from film import BUILD, GAME, R, publish, read_pack, sim
import side_plan as PL
from grid import Grid
import hdr, evening as EV
EV.SUN.update(azimuth=-100.0, elevation=8.0); EV.DIR = EV.sun_dir(-100.0, 8.0)                                                       # the second sun of src/game/stage.ts
OUT = os.environ["STAGE_OUT"]; A = os.path.join(GAME, "public", "assets"); L = float(R.L); N = R._N; TEXEL, PAD, ROWS, STRIP, HALF, W = .125, 16, 240, 508, 15.0, 4096
MOOR = np.array([.125, .080, .036]); SIDES = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
sst = R.sst


def avif(name, a, q=85): f = os.path.join(OUT, name); Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f + ".tmp.avif", quality=q, subsampling="4:4:4", speed=4); os.replace(f + ".tmp.avif", f); print(name, a.shape, os.path.getsize(f))


def plants():
    """How much of the sky the plants take from the ground at (s, d): (8 per metre, 240), 0 .. 1."""
    q = sim("env_scatter"); man = json.load(open(os.path.join(os.path.dirname(PL.__file__), "veg_manifest.json"))); n = int(L / TEXEL); g = np.zeros((n, ROWS)); wide = np.zeros((n, ROWS))
    for c, k in dict(grass_short=.10, grass_tall=.34, sedge=.30, heather=.55, bracken=.50, fern=.4, berry=.4, moss=.05, boulder=1.6, rowan=1.0).items():
        if c + "|s" not in q or not len(q[c + "|s"]): continue
        rad = np.array([man.get(v, {}).get("radius", .2) for v in PL.CLASSES[c]])[q[c + "|pick"] % len(PL.CLASSES[c])] * q[c + "|scale"]; i, j = (q[c + "|s"] / TEXEL).astype(int), ((q[c + "|d"] + HALF) / TEXEL).astype(int); ok = (i >= 0) & (i < n) & (j >= 0) & (j < ROWS); np.add.at(wide if c in ("boulder", "rowan", "bracken") else g, (i[ok], j[ok]), k * (rad[ok] / TEXEL) ** 2)
    return 1 - np.exp(-(gaussian_filter(g, 1.6) * .9 + gaussian_filter(g, 6) * .5 + gaussian_filter(wide, 4) * .8))


def cube(sky6, up, sun=0.0):
    """Six sides (6, 3): sky from above and the light that the moor throws back."""
    out = []
    for k, n in enumerate(SIDES): out.append(sky6[k] + MOOR * (up + sun) * (.5 if n[2] == 0 else 0 if n[2] > 0 else 1))
    return np.array(out)


def volume(c, S, g, open_=1.0):
    """The same light everywhere, less of it down between the plants."""
    h = g.h[None, None, :, None, None]; d = np.abs(g.d)[None, :, None, None, None]; low = 1 - .38 * np.exp(-h / .45) * sst(2.6, 3.6, d); V = np.broadcast_to(c[None, None, None] * low, (S, g.D, g.H, 6, 3)); T = np.zeros((6, g.H + 1, g.D, S, 3), np.float32); T[:, :g.H] = V.transpose(3, 2, 1, 0, 4); T[5, g.H] = c[4] * .80
    from make_pack import shorter
    return shorter(hdr.rgb9e5(T.reshape(-1, g.D, S, 3)))


def light():
    m, sky = read_pack(os.path.join(A, "sky", "sky.pack")); up = np.array(m["openUp"]); six = np.array([(hdr.sh9(np.array(n, float))[:, None] * sky["sh_up"]).sum(0) for n in SIDES]); six[5] = 0; six[4] = up; six = np.maximum(six, 0); g = Grid(S=int(L / N.LIGHT["ds"]) + 1, ds=N.LIGHT["ds"]); c = cube(six, up); print("sides", c.round(3).tolist())
    old, _ = read_pack(os.path.join(A, "stage", "light.pack")); o = np.load(os.path.join(os.environ["FILM_DIR"], "sim", "env_open.npz")); a = o["open"].T; h, w = a.shape; P = list(old["params"]); P[:2] = g.params()[:2]; P[16:20] = [float(o["x0"]), float(o["y0"]), 1 / (3 * w), 1 / (3 * h)]; P[6] = 1.0; P[14] = .80; P[28:31] = up.tolist()
    meta = dict(old, open=dict(old["open"], x0=float(o["x0"]), y0=float(o["y0"]), w=w, h=h), params=[float(x) for x in P]); meta["ground"] = dict(old["ground"], up=up.tolist(), strips=N.LIGHT["strips"]); meta["amb"] = dict(old["amb"], ds=g.ds, S=g.S); publish("light.pack", meta, dict(open=np.full((h, w), 255, np.uint8), amb=volume(c, g.S, g)))
    # ---- evening: the sky of the last part of the drive, a warm sun low in the west
    d, dw = hdr.directions(256, 512); s = EV.sky(d); s = s * (d[..., 2:] > 0); up2 = hdr.irradiance(s, d, dw, [0, 0, 1]); six2 = np.array([hdr.irradiance(s, d, dw, n) for n in SIDES]); six2[5] = 0; sun = np.array(EV.SUN["color"]) * EV.SUN["power"] / np.pi * np.sin(np.radians(EV.SUN["elevation"])); c2 = cube(six2, up2, sun); print("evening", c2.round(3).tolist())
    e, E = read_pack(os.path.join(A, "sky", "evening.pack")); f = np.stack(np.meshgrid(float(o["x0"]) + (np.arange(w) + .5) * 3, float(o["y0"]) + (np.arange(h) + .5) * 3), -1); banks = EV.banks(f); s0 = L - STRIP; e = dict(e, amb=dict(e["amb"], s0=N.LIGHT["evening"], ds=g.ds, S=round((L - N.LIGHT["evening"]) / g.ds) + 1), ground=dict(e["ground"], s0=s0, strips=N.LIGHT["strips"] + 1)); publish("evening.pack", dict(e, up=up2.tolist()), dict(clouds=E["clouds"], banks=np.round(np.clip(banks, 0, 1) * 255).astype(np.uint8), amb=volume(c2, e["amb"]["S"], g)))
    # ---- light on the ground: strips of 508 m by day, one for the evening
    p = plants(); bank = 1 - .10 * np.exp(-((np.abs(np.arange(ROWS) * TEXEL - HALF) - 4.6) / .8) ** 2); f = (1 - .62 * p) * bank * .985; v = np.sqrt(f); top = np.array(e["ground"]["top"])
    def strip(v, a): i = np.clip(np.arange(W) - PAD + round(a / TEXEL), 0, len(v) - 1); return v[i].T
    day = np.concatenate([strip(v, k * STRIP) for k in range(N.LIGHT["strips"])]); late = strip(v, s0); im = np.concatenate([np.repeat(day[..., None], 3, 2), late[..., None] * np.sqrt(np.minimum(up2 / top, 1))]); avif("ground_light.avif", im); print("mean light on the ground", f.mean().round(3), "beside the road", f[:, 60:75].mean().round(3))


def sun():
    """Nothing stands before the sun but the car: no baked shadows, only the smallest pictures that the loader accepts."""
    meta = dict(layers=3, step=.12, look=0, volume=dict(size=[8, 8, 3], file="volume.avif", columns=1, tiles=1), ground=dict(size=[64, 64], file="ground.avif"), height=[8, 8], suns=[]); publish("sun.pack", meta, dict(height=np.zeros((8, 8), np.uint16).view(np.uint16))); avif("sun_volume.avif", np.ones((8, 8, 3))); avif("sun_ground.avif", np.ones((64, 64, 3)))


def frames(q, t):
    """Car to world as src/app/film.ts builds it: T(x, y, zb) Rz(-yaw) Rx(pitch) Ry(roll)."""
    f = lambda k: np.interp(t, q["t"], q[k]); y, p, r = -f("yaw"), f("pitch"), f("roll"); n = len(t); I = np.zeros((n, 4, 4)); I[:] = np.eye(4); A_, B, C = I.copy(), I.copy(), I.copy()
    A_[:, 0, 0], A_[:, 0, 1], A_[:, 1, 0], A_[:, 1, 1] = np.cos(y), -np.sin(y), np.sin(y), np.cos(y); B[:, 1, 1], B[:, 1, 2], B[:, 2, 1], B[:, 2, 2] = np.cos(p), -np.sin(p), np.sin(p), np.cos(p); C[:, 0, 0], C[:, 0, 2], C[:, 2, 0], C[:, 2, 2] = np.cos(r), np.sin(r), -np.sin(r), np.cos(r)
    M = A_ @ B @ C; M[:, 0, 3], M[:, 1, 3], M[:, 2, 3] = f("x"), f("y"), f("zb"); return M


def drive():
    m, O = read_pack(os.path.join(A, "stage", "run.pack")); q = sim("run"); k = slice(None, None, 2); D = {n: q[n][k].astype(np.float32) for n in O if n in q}; s = D["s"]
    wet = np.interp(s, *np.array(N.RAIN, float).T); D["rain"] = wet.astype(np.float32); D["spray"] = (wet * np.clip(D["v"] / 30, 0, 1)).astype(np.float32); D["ground"] = q["ground"][k].astype(np.float32) if "ground" in q else D["wz"]
    h = m["shots"]["hero"]; t = h["t0"] + np.arange(h["n"]) / h["fps"]; rel = np.linalg.inv(frames(O, t)) @ O["cam_hero"].reshape(-1, 4, 4).transpose(0, 2, 1); D["cam_hero"] = (frames(q, t) @ rel).transpose(0, 2, 1).reshape(-1, 16).astype(np.float32); at = lambda a: float(np.interp(a, q["t"], q["s"]))
    h = dict(h, s0=round(at(t[0]), 3), s1=round(at(t[-1]), 3)); h["sun"] = dict(h["sun"], keys=[dict(x, s=round(at(x["t"]), 2)) for x in h["sun"]["keys"]]); print("missing", set(O) - set(D) - {n for n in O if n.startswith(("cam_", "fov_", "focus_"))}, "duration", q["t"][-1]); publish("run.pack", dict(hz=120, n=len(D["t"]), duration=round(float(q["t"][-1]), 6), note=m["note"], shots=dict(hero=h), hero=h), D)


if __name__ == "__main__": [dict(light=light, sun=sun, drive=drive)[k]() for k in (sys.argv[1:] or ["light", "sun", "drive"])]
