"""Step 3 of the second car: puts the islands of unwrap.py into one square atlas. Tiny ones go into dense blocks, the rest one after the other wherever they fit, also into the holes of others.

    python3 -I pipeline/car2/pack.py work_folder            shape.npz, islands.npz -> uv.npz (triangles, 3, 2), 0 ... 1, v downwards"""
import sys, time
import numpy as np
from PIL import Image, ImageDraw
from scipy.fft import irfft2, rfft2
WORK = sys.argv[1]; z = np.load(f"{WORK}/islands.npz"); U, isl = z["uv"], z["isl"]; s = np.load(f"{WORK}/shape.npz"); mat, P, T = s["mat"], s["P"], s["T"]; S, CELL, GAP = 4096, 8, 5; G = S // CELL
# islands much longer than the thing itself have no width in the layout of the model: they become slivers (see below)
for i in range(isl.max() + 1):
    k = isl == i; q, r = U[k].reshape(-1, 2), P[T[k]].reshape(-1, 3)
    if np.linalg.norm(np.ptp(q, 0)) > 2.6 * np.linalg.norm(np.ptp(r, 0)): isl[k] = -1
isl[isl >= 0] = np.unique(isl[isl >= 0], return_inverse=True)[1]; K = isl.max() + 1; o = np.argsort(isl, kind="stable"); at = np.searchsorted(isl[o], np.arange(K + 1)); of = [o[at[i]:at[i + 1]] for i in range(K)]
# every island lies flat in the smallest box
box = np.zeros((K, 2))
for i in range(K):
    q = U[of[i]].reshape(-1, 2); best = None
    for a in np.radians(np.arange(0, 90, 3 if len(q) < 3000 else 6)):
        c, sn = np.cos(a), np.sin(a); r = q @ np.array([[c, -sn], [sn, c]]); w = np.ptp(r, 0)
        if best is None or w[0] * w[1] < best[0] - 1e-12: best = (w[0] * w[1], r, w)
    r, w = best[1], best[2]; r = r - r.min(0)
    if w[1] > w[0]: r = np.stack([r[:, 1], w[0] - r[:, 0]], 1); w = w[::-1]
    U[of[i]] = r.reshape(-1, 3, 2); box[i] = w


def attempt(d):
    """d texels per metre; returns the place (and quarter turn) of every island or None."""
    px = box * d; place = np.zeros((K, 2)); turn = np.zeros(K, bool); group = np.full(K, -1); BW = 512; small = np.nonzero((px[:, 0] < BW - 2 * GAP) & (px[:, 1] < 40))[0]; small = small[np.lexsort((-px[small, 0], -np.ceil(px[small, 1] / 2)))]; y = b = 0; H = []
    rows = []                                                                   # shelves of one width; each new island goes on the first with room for it
    for i in small:
        w, e = px[i, 0] + GAP, px[i, 1] + GAP
        for r in rows[-40:]:
            if r[1] + w <= BW and e <= r[2] + .5: break
        else: r = [len(rows), 0, e]; rows.append(r)
        place[i] = r[1], r[0]; r[1] += w
    hs = np.array([r[2] for r in rows]); ys = np.zeros(len(rows)); blk = np.zeros(len(rows), int); y = 0
    for j, e in enumerate(hs):
        if y + e > 256: H.append(y); b += 1; y = 0
        ys[j], blk[j] = y, b; y += e
    H.append(y); group[small] = blk[place[small, 1].astype(int)]; place[small, 1] = ys[place[small, 1].astype(int)]
    items = []
    for i in np.setdiff1d(np.arange(K), small):
        w, e = np.ceil((px[i] + GAP) / CELL).astype(int) + 1; im = Image.new("1", (w * 4, e * 4)); D = ImageDraw.Draw(im); q = (U[of[i]] * d + GAP / 2) / CELL * 4
        for t in q: D.polygon([tuple(p) for p in t], 1, 1)
        m = np.asarray(im).reshape(e, 4, w, 4).any((1, 3)); g = np.pad(m, 1); m = m | g[:-2, 1:-1] | g[2:, 1:-1] | g[1:-1, :-2] | g[1:-1, 2:] if min(w, e) > 3 else m; items.append((i, m))
    for j, e in enumerate(H): items.append((-1 - j, np.ones((int(np.ceil(e / CELL)), BW // CELL), bool)))
    items.sort(key=lambda t: -t[1].sum() - 2 * max(t[1].shape)); full = np.zeros((G, G), np.float32); F = None; bp = {}
    for i, m in items:
        if F is None: F = rfft2(full, (2 * G, 2 * G), workers=4)
        best = None
        for t in (0, 1):
            k = np.rot90(m) if t else m; h, w = k.shape
            if h > G or w > G: continue
            c = irfft2(F * np.conj(rfft2(k.astype(np.float32), (2 * G, 2 * G), workers=4)), (2 * G, 2 * G), workers=4)[:G - h + 1, :G - w + 1] < .5; yy = c.any(1).argmax()
            if not c[yy].any(): continue
            xx = c[yy].argmax(); v = (yy + h, xx)
            if best is None or v < best[0]: best = (v, t, yy, xx, k)
        if best is None: return None
        _, t, yy, xx, k = best; full[yy:yy + k.shape[0], xx:xx + k.shape[1]] += k; F = None; bp[i] = (t, xx * CELL, yy * CELL, m.shape[1] * CELL)
    q = U * d
    for i in range(K):
        r = q[of[i]] + GAP / 2; key = i
        if group[i] >= 0: r = r + place[i]; key = -1 - group[i]
        t, xx, yy, wide = bp[key]
        if t: r = np.stack([r[..., 1], wide - r[..., 0]], -1)
        q[of[i]] = r + [xx, yy]
    return q / S, full.mean()


t0 = time.time(); lo, hi, got = 330, 1100 if "t_dens" in s else 760, None
while hi / lo > 1.03:
    d = (lo * hi) ** .5; r = attempt(d); print(round(d), "texels per metre", "fits" if r else "does not fit", round(time.time() - t0, 1), flush=True)
    if r: got, lo = r, d
    else: hi = d
uv = got[0]; bad = isl < 0; a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; bad |= abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) * S * S < .02; mid = P[T].mean(1)
for i in np.unique(mat[bad]):                                                   # slivers without a width in the layout: one texel of the same material
    src = np.nonzero(~bad & (mat == i))[0]
    for j in np.nonzero(bad & (mat == i))[0]: uv[j] = uv[src[np.argmin(((mid[src] - mid[j]) ** 2).sum(1))]].mean(0)
print("islands", K, "slivers", int(bad.sum()), "cells in use", round(float(got[1]), 2), "range", uv.min((0, 1)), uv.max((0, 1))); np.savez(f"{WORK}/uv.npz", uv=uv.astype(np.float32), density=lo)
