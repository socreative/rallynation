"""Step 5 of the second car: the pictures of the game. Colours, roughness and metal of the model go into the new atlas, a little dirt from the road on top; light maps get their borders filled.

    python3 -I pipeline/car2/paint.py model.glb work_folder out_folder [what=color,light]     -> exterior_base, orm, nrm, emit, prt0...7.avif, work/scales.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from glb import Glb
SRC, WORK, OUT = sys.argv[1:4]; WHAT = dict(a.split("=") for a in sys.argv[4:]).get("what", "color,light").split(","); os.makedirs(OUT, exist_ok=True); s = np.load(f"{WORK}/shape.npz"); uv = np.load(f"{WORK}/uv.npz")["uv"]; T, P, N, UV, mat, kind, name, node = (s[k] for k in ("T", "P", "N", "UV", "mat", "kind", "name", "node")); names = [str(n) for n in s["names"]]; S = 4096
def save(n, a, q, **k): f = f"{OUT}/exterior_{n}.avif"; Image.fromarray(a).save(f, quality=q, speed=6, **k); print(n, a.shape, round(os.path.getsize(f) / 1e6, 2), "MB", flush=True)


def raster(S, grow):
    """Number of the triangle at every texel and its weights; grow: so many texels past the edge."""
    I = np.full((S, S), -1, np.int32); W = np.zeros((S, S, 2), np.float32); near = np.full((S, S), -9.0, np.float32); q = uv.astype(float) * S - .5
    for i in range(len(q)):
        a, b, c = q[i]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-6: continue
        x0, y0 = np.maximum(np.floor(q[i].min(0) - grow).astype(int), 0); x1, y1 = np.minimum(np.ceil(q[i].max(0) + grow).astype(int) + 1, S); x, y = np.arange(x0, x1) - a[0], (np.arange(y0, y1) - a[1])[:, None]
        w1 = (x * (c[1] - a[1]) - y * (c[0] - a[0])) / d; w2 = (y * (b[0] - a[0]) - x * (b[1] - a[1])) / d; w0 = 1 - w1 - w2; ad = abs(d); dist = np.minimum(np.minimum(w0 * ad / max(np.hypot(*(c - b)), 1e-9), w1 * ad / max(np.hypot(*(c - a)), 1e-9)), w2 * ad / max(np.hypot(*(b - a)), 1e-9)); old = near[y0:y1, x0:x1]; m = (dist > -grow) & (dist > old) & (old < 0); m |= (dist >= 0) & (old < 0)
        if m.any(): old[m] = dist[m]; I[y0:y1, x0:x1][m] = i; w = W[y0:y1, x0:x1]; w[m] = np.stack([np.broadcast_to(w1, m.shape)[m], np.broadcast_to(w2, m.shape)[m]], 1)
    return I, W


if "color" in WHAT:
    G = Glb(SRC); g = G.g; I, W = raster(S, 1.5); print("texels", round(float((I >= 0).mean()), 3), flush=True); base, orm = np.zeros((S, S, 3), np.float32), np.zeros((S, S, 3), np.float32); orm[..., 1] = .6; emit = np.zeros((S // 2, S // 2, 3), np.float32)
    lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
    def look(pic, u):
        """Bilinear, repeating."""
        h, w = pic.shape[:2]; x, y = (u[:, 0] % 1) * w - .5, (u[:, 1] % 1) * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); f, e = (x - i)[:, None].astype(np.float32), (y - j)[:, None].astype(np.float32); p = lambda b, a: pic[b % h, a % w]; return (p(j, i) * (1 - f) + p(j, i + 1) * f) * (1 - e) + (p(j + 1, i) * (1 - f) + p(j + 1, i + 1) * f) * e
    rng = np.random.default_rng(4); noise = sum(nd.zoom(rng.random((n, n, n)), 128 / n, order=1, mode="grid-wrap", grid_mode=True) * a for n, a in ((8, .5), (32, .3), (64, .2))).astype(np.float32); noise = (noise - noise.mean()) / noise.std()
    # clear coat, roughness, metal where the file is silent or does not suit the light of the game
    COAT = {3: (.92, .42, .25), 1: (.45, .42, 0), 14: (.7, .4, 0), 0: (0, .92, 0), 17: (1, .2, 0), 10: (.8, .3, .4), 99: (0, .8, 0), 2: (0, .3, .9), 6: (0, .3, .8), 20: (.4, .4, 0), 7: (0, .75, 0), 13: (0, .85, 0), 4: (0, .7, 0)}
    MUD = np.float32([.082, .061, .042])
    for m in sorted({int(q) for q in mat}):
        k = (I >= 0) & (mat[np.maximum(I, 0)] == m); y, x = np.nonzero(k); t, w = I[y, x], W[y, x]; w = np.stack([1 - w.sum(1), w[:, 0], w[:, 1]], 1); at = lambda a: np.einsum("nij,ni->nj", a[T[t]].astype(np.float32), w); d = g["materials"][m] if m < 99 else {}; r = d.get("pbrMetallicRoughness", {}); u = at(UV); c = np.ones((len(t), 3), np.float32); alpha = np.ones(len(t), np.float32)
        if "baseColorTexture" in r: pic = np.asarray(G.picture(r["baseColorTexture"]["index"]).convert("RGBA")).astype(np.float32) / 255; q = look(pic, u); c = lin(q[:, :3]); alpha = q[:, 3]
        f = r.get("baseColorFactor", [1, 1, 1, 1]); c = c * np.float32(f[:3]); alpha = alpha * f[3]; rough, metal = np.full(len(t), r.get("roughnessFactor", 1.0), np.float32), np.full(len(t), r.get("metallicFactor", 1.0), np.float32)
        if "metallicRoughnessTexture" in r: q = look(np.asarray(G.picture(r["metallicRoughnessTexture"]["index"]).convert("RGB")).astype(np.float32) / 255, u); rough, metal = rough * q[:, 1], metal * q[:, 2]
        coat = np.zeros(len(t), np.float32); p = at(P)
        if m in COAT: coat[:], rough[:], metal[:] = COAT[m]
        if m == 99: c[:] = .012
        if m == 0: c = np.maximum(c, .012)
        if m == 3: c = np.maximum(c, np.float32([.027, .028, .031]))                 # black paint is not a hole: graphite, so that the light of a grey day still shows its shape
        if m in (7, 25, 24): c = np.minimum(c, .03)
        if m == 13: c = c * .55
        if m == 17:
            o = names.index; what = name[t]; red = (c[:, 0] > 2.2 * c[:, 1]) & ((what == o("rear")) | (what == o("brake"))); e = np.where(red[:, None], np.float32([1.0, .035, .012]) * np.clip(c[:, :1] * 6, .15, 1), 0); emit[y // 2, x // 2] = np.where((what == o("rear"))[:, None], .62 * e, e)
        # thrown up by the wheels: thick at the bottom and behind the arches, in the lee of the tail, nearly nothing on the roof
        n3 = noise[tuple((np.round(p * 40).astype(int) % 128).T)] * .6 + noise[tuple((np.round(p * 160).astype(int) % 128).T)] * .4
        wheel = node[t] > 0; low = 1 - np.clip((p[:, 2] - .16) / .50, 0, 1); behind = np.maximum(np.exp(-((p[:, 1] - .70) / .20) ** 2), np.exp(-((p[:, 1] + 1.75) / .22) ** 2)) * (1 - np.clip((p[:, 2] - .25) / .45, 0, 1)); tail = (p[:, 1] < -1.7) * (1 - np.clip((p[:, 2] - .3) / .7, 0, 1)) * .35; amount = np.where(wheel, .16 if m == 0 else .10, .42 * low ** 2 + .45 * behind + tail); amount = np.clip(amount * (1 + .55 * n3) + .02 * n3, 0, .8)
        if m in (4, 5, 11, 17, 22, 23, 25, 15, 16): amount = amount * (.35 if m == 17 else .15 if m == 11 else 0)
        c = c * (1 - amount[:, None]) + MUD * amount[:, None]; coat = coat * (1 - np.clip(amount * 1.7, 0, 1)); rough = rough + (.85 - rough) * np.clip(amount * 1.3, 0, 1); metal = metal * (1 - amount)
        if m == 5:                                                              # panes: orm.r = how much of them is covered, base = the colour of that; those of the lamps are clear
            lamp = np.isin(name[t], [i for i, q in enumerate(names) if "head" in q or "tail" in q]); front = name[t] == names.index("glass_windscreen"); film = np.clip(.05 * (1 + .5 * n3) + .10 * np.clip((1.0 - p[:, 2]) / .2, 0, 1), 0, .4); coat = np.where(lamp, .02, np.where(front, film * .6, film + .22)); c = np.where((lamp | front)[:, None], MUD, np.float32([.012, .013, .015])); rough[:] = .1
        if m == 11: coat = np.clip(alpha, 0, 1); c = np.full_like(c, .014)
        base[y, x] = srgb(np.clip(c, 0, 1)); orm[y, x] = np.stack([coat, np.clip(rough, .05, 1), np.clip(metal, 0, 1)], 1)
    def spread(a, ok, far=10): d, i = nd.distance_transform_edt(~ok, return_indices=True); a = a[i[0], i[1]]; a[d > far] = 0; return a
    ok = I >= 0; to8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); b8, o8 = to8(base), to8(orm); del base, orm, W; d, i = nd.distance_transform_edt(~ok, return_indices=True); far = d > 12; del d; b8, o8 = b8[i[0], i[1]], o8[i[0], i[1]]; del i; b8[far] = (16, 16, 17); o8[far] = (0, 150, 0); del far
    save("base", b8, 82, subsampling="4:4:4"); Image.fromarray(b8).resize((1400, 1400)).save(f"{WORK}/base.png"); del b8; save("orm", o8, 76, subsampling="4:4:4"); del o8; e8 = to8(srgb(nd.maximum_filter(emit, (3, 3, 1)))); save("emit", e8, 70); save("nrm", np.full((16, 16, 3), (128, 128, 255), np.uint8), 100, subsampling="4:4:4")
if "light" in WHAT:
    scale = []; ok = None
    for k in range(8):
        a = np.load(f"{WORK}/prt_{k}.npy").astype(np.float32); ok = (a[..., 0] >= 0); p = a.shape[0]; a[~ok] = 0; w = ok.astype(np.float32)
        # the noise goes: a small blur that stays inside the islands
        f = nd.gaussian_filter(w, .8, truncate=2.5); a = np.stack([nd.gaussian_filter(a[..., c], .8, truncate=2.5) / np.maximum(f, 1e-4) for c in range(3)], -1); sc = [float(np.percentile(a[ok][:, c], 99.95)) * 1.03 for c in range(3)]; scale += sc; i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); a = np.sqrt(np.clip(a[i[0], i[1]] / np.float32(sc), 0, 1)); save(f"prt{k}", np.round(a * 255).astype(np.uint8), 62)
    json.dump(dict(prtScale=[round(x, 5) for x in scale]), open(f"{WORK}/scales.json", "w"))
