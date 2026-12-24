"""Step 5 of another car: its pictures. Colour, roughness, metal and relief of the model go into the new atlas, the car's own module puts its colours on the paint (colours(q)), and the road throws a little dirt on it. The light is done by pipeline/car2/paint.py (what=light).

    python3 -I pipeline/cars/paint.py sierra model.glb work_folder out_folder [look=file prefix for PNGs] [donor=another.glb]"""
import importlib, os, sys
from types import SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../car2")]
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from glb import Glb
from inks import lin, srgb
from lib import NR

unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-20)
MUD = np.float32([.082, .061, .042])


def raster(uv, S, grow):
    """Number of the triangle at every texel and its weights; grow: so many texels past the edge."""
    I = np.full((S, S), -1, np.int32); W = np.zeros((S, S, 2), np.float32); near = np.full((S, S), -9.0, np.float32); q = uv.astype(float) * S - .5
    for i in range(len(q)):
        a, b, c = q[i]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-6: continue
        x0, y0 = np.maximum(np.floor(q[i].min(0) - grow).astype(int), 0); x1, y1 = np.minimum(np.ceil(q[i].max(0) + grow).astype(int) + 1, S); x, y = np.arange(x0, x1) - a[0], (np.arange(y0, y1) - a[1])[:, None]
        w1 = (x * (c[1] - a[1]) - y * (c[0] - a[0])) / d; w2 = (y * (b[0] - a[0]) - x * (b[1] - a[1])) / d; w0 = 1 - w1 - w2; ad = abs(d); dist = np.minimum(np.minimum(w0 * ad / max(np.hypot(*(c - b)), 1e-9), w1 * ad / max(np.hypot(*(c - a)), 1e-9)), w2 * ad / max(np.hypot(*(b - a)), 1e-9)); old = near[y0:y1, x0:x1]; m = (dist > -grow) & (dist > old) & (old < 0)
        if m.any(): old[m] = dist[m]; I[y0:y1, x0:x1][m] = i; w = W[y0:y1, x0:x1]; w[m] = np.stack([np.broadcast_to(w1, m.shape)[m], np.broadcast_to(w2, m.shape)[m]], 1)
    return I, W
def look(pic, u):
    """Bilinear, repeating."""
    h, w = pic.shape[:2]; x, y = (u[:, 0] % 1) * w - .5, (u[:, 1] % 1) * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); f, e = (x - i)[:, None].astype(np.float32), (y - j)[:, None].astype(np.float32); p = lambda b, a: pic[b % h, a % w].astype(np.float32); return (p(j, i) * (1 - f) + p(j, i + 1) * f) * (1 - e) + (p(j + 1, i) * (1 - f) + p(j + 1, i + 1) * f) * e
def slopes(p, u):
    """Along u and along v (downwards in the picture) for every triangle, metres per picture."""
    e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; d = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; d = np.where(abs(d) < 1e-14, 1e-14, d)[:, None]; return unit((e1 * b[:, 1:] - e2 * a[:, 1:]) / d), unit((e2 * a[:, :1] - e1 * b[:, :1]) / d)
def frames(P, N, T, uv):
    """The tangent that mesh.py writes into every corner, and which way the third axis runs."""
    c = T.reshape(-1); q = uv.reshape(-1, 2).astype(float); key = np.c_[np.round(P[c] * 2e4), np.round(N[c] * 120), np.round(q * 32768)].astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); I = inv.ravel().reshape(-1, 3); n = unit(N[c][first]); tu, tv = slopes(P[T], uv.astype(float)); A, B = np.zeros((len(first), 3)), np.zeros((len(first), 3))
    for k in range(3): np.add.at(A, I[:, k], tu); np.add.at(B, I[:, k], tv)
    A -= n * (A * n).sum(1, keepdims=True); alt = np.cross(n, np.where(abs(n[:, 2:]) < .9, (0, 0, 1), (1, 0, 0))); A = unit(np.where(np.linalg.norm(A, axis=1, keepdims=True) > 1e-6, A, alt)); return A[I], np.where((np.cross(n, A) * B).sum(1) >= 0, 1, -1)[I]


def main(car, src, work, out, *opt):
    car = importlib.import_module(car); opt = dict(a.split("=", 1) for a in opt); shot = opt.get("look"); os.makedirs(out, exist_ok=True); s = np.load(f"{work}/shape.npz"); uv = np.load(f"{work}/uv.npz")["uv"]; P, N, T, UV, mat, name, node, part, tex, obj = (s[k] for k in ("P", "N", "T", "UV", "mat", "name", "node", "part", "src", "obj")); names, objs = [str(n) for n in s["names"]], [str(n) for n in s["objs"]]; S = 4096
    Own = Glb(src); Lent = Glb(opt["donor"]) if opt.get("donor") else None; I, W = raster(uv, S, 1.5); print("texels", round(float((I >= 0).mean()), 3), flush=True); base, orm = np.zeros((S, S, 3), np.float32), np.zeros((S, S, 3), np.float32); orm[..., 1] = .6; nrm = np.full((S, S, 2), .5, np.float32); emit = np.zeros((S // 2, S // 2, 3), np.float32); A, HAND = frames(P, N, T, uv); tu, tv = slopes(P[T], UV[T])
    rng = np.random.default_rng(4); noise = sum(nd.zoom(rng.random((n, n, n)), 128 / n, order=1, mode="grid-wrap", grid_mode=True) * a for n, a in ((8, .5), (32, .3), (64, .2))).astype(np.float32); noise = (noise - noise.mean()) / noise.std()
    for m in np.unique(tex):
        G = Lent if m >= 100 else Own; pics = {}; d = G.g["materials"][m % 100] if m >= 0 else {}; r = d.get("pbrMetallicRoughness", {})
        if m >= 0:
            for k, w, mode in (("base", r.get("baseColorTexture"), "RGBA"), ("mr", r.get("metallicRoughnessTexture"), "RGB"), ("nrm", d.get("normalTexture"), "RGB")):
                if w: pics[k] = np.asarray(G.picture(w["index"]).convert(mode))
        yy, xx = np.nonzero((I >= 0) & (tex[np.maximum(I, 0)] == m))                # parts lent by the donor have 100 more
        for z in range(0, len(yy), 3000000):
            y, x = yy[z:z + 3000000], xx[z:z + 3000000]; t, w = I[y, x], W[y, x]; w = np.stack([1 - w.sum(1), w[:, 0], w[:, 1]], 1); at = lambda a: np.einsum("nij,ni->nj", a[T[t]].astype(np.float32), w); u = at(UV); q = SimpleNamespace(c=np.ones((len(t), 3), np.float32), alpha=np.ones(len(t), np.float32), rough=np.full(len(t), r.get("roughnessFactor", 1.0), np.float32), metal=np.full(len(t), r.get("metallicFactor", 1.0), np.float32), coat=np.zeros(len(t), np.float32), glow=np.zeros((len(t), 3), np.float32), p=at(P), n=unit(at(N)), src=int(m), surf=mat[t], part=part[t], node=node[t], names=names, objs=objs, name=name[t], obj=obj[t])
            if "base" in pics: a = look(pics["base"], u) / 255; q.c = lin(a[:, :3]).astype(np.float32); q.alpha = a[:, 3]
            f = r.get("baseColorFactor", [1, 1, 1, 1]); q.c = q.c * np.float32(f[:3]); q.alpha = q.alpha * f[3]; q.was = q.c.copy()
            if "mr" in pics: a = look(pics["mr"], u) / 255; q.rough *= a[:, 1]; q.metal *= a[:, 2]
            q.is_ = lambda *s: np.isin(q.surf, [NR[i] for i in s]); q.of = lambda *s: np.isin(q.obj, [i for i, o in enumerate(objs) if o.startswith(s)]); q.called = lambda *s: np.isin(q.name, [i for i, o in enumerate(names) if o in s]); q.relief = np.ones(len(t), np.float32); q.bump = np.zeros((len(t), 3), np.float32); q.bump[:, 2] = 1
            if "nrm" in pics: a = look(pics["nrm"], u) / 127.5 - 1; q.bump = a                             # the second axis runs downwards in the picture, as the tangents in the files of Sketchfab say (glTF has it the other way round)
            q.noise = noise[tuple((np.round(q.p * 40).astype(int) % 128).T)] * .6 + noise[tuple((np.round(q.p * 160).astype(int) % 128).T)] * .4; q.dirty = np.ones(len(t), np.float32); car.colours(q); c, rough, metal, coat, n3, p = q.c, q.rough, q.metal, q.coat, q.noise, q.p
            # thrown up by the wheels: thick at the bottom and behind the arches, in the lee of the tail, nearly nothing on the roof
            wheel = q.node > 0; low = 1 - np.clip((p[:, 2] - .16) / .50, 0, 1); behind = np.maximum(np.exp(-((p[:, 1] - .70) / .20) ** 2), np.exp(-((p[:, 1] + 1.75) / .22) ** 2)) * (1 - np.clip((p[:, 2] - .25) / .45, 0, 1)); tail = (p[:, 1] < -1.7) * (1 - np.clip((p[:, 2] - .3) / .7, 0, 1)) * .35; amount = np.where(wheel, np.where(q.is_("tyre"), .16, .10), .42 * low ** 2 + .45 * behind + tail); amount = np.clip(amount * (1 + .55 * n3) + .02 * n3, 0, .8) * q.dirty * np.where(q.is_("glass", "cabin", "cage", "mirror"), 0, np.where(q.is_("light", "lamp"), .35, 1))
            c = c * (1 - amount[:, None]) + MUD * amount[:, None]; coat = coat * (1 - np.clip(amount * 1.7, 0, 1)); rough = rough + (.85 - rough) * np.clip(amount * 1.3, 0, 1); metal = metal * (1 - amount); g = q.is_("glass")
            if g.any():                                                         # panes: orm.r = how much of them is covered, base = the colour of that; what the car prints on them comes in q.cover
                lamp = np.isin(q.name, [i for i, o in enumerate(names) if "head" in o or "tail" in o]); front = q.called("glass_windscreen"); film = np.clip(.05 * (1 + .5 * n3) + .10 * np.clip((1.0 - p[:, 2]) / .2, 0, 1), 0, .4); k = np.where(lamp, .02, np.where(front, film * .6, film + .22)); cover = getattr(q, "cover", np.zeros(len(t))); c = np.where(g[:, None], np.where(cover[:, None] > .5, c, np.where((lamp | front)[:, None], MUD, np.float32([.012, .013, .015]))), c); coat = np.where(g, np.maximum(k, cover), coat); rough = np.where(g, .1, rough)
            base[y, x] = srgb(np.clip(c, 0, 1)); orm[y, x] = np.stack([coat, np.clip(rough, .05, 1), np.clip(metal, 0, 1)], 1); e = q.glow.any(1); emit[y[e] // 2, x[e] // 2] = q.glow[e]
            # relief: from the axes of the model's picture into those of the atlas
            b = q.bump * np.stack([q.relief, q.relief, np.ones(len(t))], 1); X, Y = tu[t], tv[t]; X = unit(X - q.n * (X * q.n).sum(1, keepdims=True)); Y = Y - q.n * (Y * q.n).sum(1, keepdims=True); Y = unit(Y - X * (Y * X).sum(1, keepdims=True)); o = unit(X * b[:, :1] + Y * b[:, 1:2] + q.n * np.maximum(b[:, 2:], .05)); X = np.einsum("nij,ni->nj", A[t], w); X = unit(X - q.n * (X * q.n).sum(1, keepdims=True)); Y = np.cross(q.n, X) * HAND[t][:, :1]; nrm[y, x] = np.stack([(o * X).sum(1), (o * Y).sum(1)], 1) * .5 + .5
    del W; ok = I >= 0; to8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); b8, o8, n8 = to8(base), to8(orm), to8(np.dstack([nrm, np.ones((S, S))])); del base, orm, nrm; d, i = nd.distance_transform_edt(~ok, return_indices=True); far = d > 12; del d; b8, o8, n8 = (a[i[0], i[1]] for a in (b8, o8, n8)); del i; b8[far] = (16, 16, 17); o8[far] = (0, 150, 0); n8[far] = (128, 128, 255); e8 = to8(srgb(nd.maximum_filter(emit, (3, 3, 1))))
    if shot: [Image.fromarray(a).save(f"{shot}_{n}.png", compress_level=1) for n, a in (("base", b8), ("orm", o8), ("nrm", n8))]
    if out != "-":
        for n, a, k in (("base", b8, 82), ("orm", o8, 76), ("nrm", n8, 82), ("emit", e8, 70)): f = f"{out}/exterior_{n}.avif"; Image.fromarray(a).save(f, quality=k, speed=6, **({} if n == "emit" else dict(subsampling="4:4:4"))); print(n, a.shape, round(os.path.getsize(f) / 1e6, 2), "MB", flush=True)


if __name__ == "__main__": main(*sys.argv[1:])
