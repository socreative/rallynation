"""Last step of the second car: one flat colour, no letters, numbers or badges. Works on the finished pictures, so neither Blender nor the light maps are needed again.

    node pipeline/car2/unpack.mjs public/assets/car2/exterior.pack work/ext        (work/shape.npz comes from shape.py)
    python3 pipeline/car2/plain.py work_folder car_folder [r,g,b]                  changes car_folder/exterior_base.avif

Which triangle is paint stands only in the model: every triangle of the finished mesh is looked up there by its place."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree
WORK, OUT = sys.argv[1:3]; COLOUR = np.float32([int(v) for v in (sys.argv[3] if len(sys.argv) > 3 else "24,98,205").split(",")]) / 255; S = 4096; PAINT, BADGE, RIM = 3, 10, 1; MUD = np.float32([.082, .061, .042])
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
s = np.load(f"{WORK}/shape.npz"); m = json.load(open(f"{WORK}/ext/head.json"))["meta"]; vb = np.fromfile(f"{WORK}/ext/vb.bin", np.uint8).reshape(-1, 20); ib = np.fromfile(f"{WORK}/ext/ib.bin", "<u4").astype(np.int64)
q = vb[:, :6].copy().view("<u2") / 65535.0; uv = vb[:, 16:20].copy().view("<u2") / 65535.0; tri, place, seen = [], [], set()
for n in m["nodes"]:
    for d in n["draws"]:
        if d["lod"] == 0 and d["first"] not in seen: seen.add(d["first"]); t = ib[d["first"]:d["first"] + d["count"]].reshape(-1, 3); tri.append(t); place.append(q[t] * np.array(n["size"]) + np.array(n["lo"]))
tri, place = np.concatenate(tri), np.concatenate(place); far, k = cKDTree(s["P"][s["T"]].mean(1)).query(place.mean(1)); mat = np.where(far < .004, s["mat"][k], -1); print("triangles", len(tri), "not found", int((mat < 0).sum()), "paint", int((mat == PAINT).sum()), "badge", int((mat == BADGE).sum()))

# number of the triangle at every texel, half a texel past its edge
I = np.full((S, S), -1, np.int32); X = np.zeros((S, S, 3), np.float32); u = uv[tri] * S - .5
for i in np.nonzero(np.isin(mat, (PAINT, BADGE, RIM)))[0]:
    a, b, c = u[i]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(d) < 1e-6: continue
    x0, y0 = np.maximum(np.floor(u[i].min(0) - 1.5).astype(int), 0); x1, y1 = np.minimum(np.ceil(u[i].max(0) + 1.5).astype(int) + 1, S); x, y = np.arange(x0, x1) - a[0], (np.arange(y0, y1) - a[1])[:, None]
    w1 = (x * (c[1] - a[1]) - y * (c[0] - a[0])) / d; w2 = (y * (b[0] - a[0]) - x * (b[1] - a[1])) / d; w0 = 1 - w1 - w2; e = np.minimum(np.minimum(w0 * abs(d) / max(np.hypot(*(c - b)), 1e-9), w1 * abs(d) / max(np.hypot(*(c - a)), 1e-9)), w2 * abs(d) / max(np.hypot(*(b - a)), 1e-9)); old = I[y0:y1, x0:x1]; g = (e >= 0) | ((e > -1.5) & (old < 0))
    old[g] = i; p = place[i]; X[y0:y1, x0:x1][g] = (w0[..., None] * p[0] + w1[..., None] * p[1] + w2[..., None] * p[2])[g]
kind = np.where(I >= 0, mat[np.maximum(I, 0)], 0); f = f"{OUT}/exterior_base.avif"; base = np.asarray(Image.open(f).convert("RGB")).copy(); paint = np.isin(kind, (PAINT, BADGE))

# the dirt of the road stays: the same numbers as in paint.py
rng = np.random.default_rng(4); noise = sum(nd.zoom(rng.random((n, n, n)), 128 / n, order=1, mode="grid-wrap", grid_mode=True) * a for n, a in ((8, .5), (32, .3), (64, .2))).astype(np.float32); noise = (noise - noise.mean()) / noise.std(); p = X[paint]
n3 = noise[tuple((np.round(p * 40).astype(int) % 128).T)] * .6 + noise[tuple((np.round(p * 160).astype(int) % 128).T)] * .4; low = 1 - np.clip((p[:, 2] - .16) / .50, 0, 1); behind = np.maximum(np.exp(-((p[:, 1] - .70) / .20) ** 2), np.exp(-((p[:, 1] + 1.75) / .22) ** 2)) * (1 - np.clip((p[:, 2] - .25) / .45, 0, 1)); tail = (p[:, 1] < -1.7) * (1 - np.clip((p[:, 2] - .3) / .7, 0, 1)) * .35
amount = np.clip((.42 * low ** 2 + .45 * behind + tail) * (1 + .55 * n3) + .02 * n3, 0, .8)[:, None]; base[paint] = np.round(srgb(lin(COLOUR) * (1 - amount) + MUD * amount) * 255).astype(np.uint8)

# red letters on the white covers of the brakes: filled from beside them
rim = kind == RIM; b = base.astype(np.int16); red = nd.binary_dilation(rim & (b[..., 0] - b[..., 1] > 12), iterations=5) & rim; i = nd.distance_transform_edt(~(rim & ~red), return_distances=False, return_indices=True); base[red] = base[i[0][red], i[1][red]]; print("texels of paint", round(float(paint.mean()), 3), "of letters", int(red.sum()))

# what lies between the islands takes the colour of the nearest one, or the edge would keep the old one
gap = nd.binary_dilation(paint, iterations=10) & ~paint; pic = Image.new("L", (S, S)); draw = ImageDraw.Draw(pic); [draw.polygon([tuple(v) for v in u[j]], fill=255, outline=255) for j in np.nonzero(~np.isin(mat, (PAINT, BADGE)))[0]]
gap &= ~nd.binary_dilation(np.asarray(pic) > 0, iterations=2); i = nd.distance_transform_edt(~paint, return_distances=False, return_indices=True); base[gap] = base[i[0][gap], i[1][gap]]
Image.fromarray(base).save(f, quality=86, speed=6, subsampling="4:4:4"); print(f, round(os.path.getsize(f) / 1e6, 2), "MB")
