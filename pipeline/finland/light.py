"""Light of a road in Finland: what the trees that really stand there leave of the sun and of the sky. No Blender, no graphics card: numpy and numba, about a minute.

    FILM_DIR=<BUILD_DIR>/film BUILD_DIR=... STAGE_OUT=... SKYE_ROAD=... python light.py [sun] [sky] [drive]
        sun      sun.pack sun_volume.avif sun_ground.avif      shadows: every leaf triangle of the game's middle level is drawn as seen from the sun, 5 cm fine; then rays through the disc of the sun
        sky      light.pack evening.pack ground_light.avif     the crowns as a fog of leaves (1 m cells), rays to all sides from every node of the light volume; the closed sky of the film and a summer day ("evening" of the game)
        drive    run.pack                                      as on Skye

The shadows lie in tiles along the road, turned to the sun: `tiles` in sun.pack, sun_tile() in sun.wgsl."""
import importlib.util, json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(HERE, "..", ".."); sys.dont_write_bytecode = True; os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.environ["BUILD_DIR"], "numba"))
spec = importlib.util.spec_from_file_location("skye_light", os.path.join(HERE, "..", "skye", "light.py")); SK = importlib.util.module_from_spec(spec); spec.loader.exec_module(SK)
import numpy as np
from numba import njit, prange
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
R, N, L, hdr, Grid, publish, read_pack = SK.R, SK.N, SK.L, SK.hdr, SK.Grid, SK.publish, SK.read_pack; OUT = os.environ["STAGE_OUT"]; ASSETS = os.path.join(GAME, "public", "assets"); T0 = time.time()
AZ, EL = np.radians(N.SUN); AHEAD, RIGHT = np.array([np.sin(AZ), np.cos(AZ)]), np.array([np.cos(AZ), -np.sin(AZ)]); DIR = np.array([AHEAD[0] * np.cos(EL), AHEAD[1] * np.cos(EL), np.sin(EL)]); UP = np.array([-AHEAD[0] * np.sin(EL), -AHEAD[1] * np.sin(EL), np.cos(EL)])
SUN = np.array([1, .93, .79]) * 4.5                                                                                             # third sun of src/app/frame.ts
TILE, VOL, VOL_TEXEL, GND, GND_IN, LAYERS, STEP = 24.0, 32, .75, 256, 240, 28, .12; WIDE, MEAN = 4.0, 8.0; PER_ROW, GND_ROW = 40, 16; NEAR, ON_ROAD, DISC = 45.0, 14.0, np.radians(.5)
say = lambda *a: print(f"{time.time() - T0:5.1f} s", *a, flush=True)


def plain(name, path):
    """A pack of the game as arrays; unpacked once."""
    d = os.path.join(os.environ["BUILD_DIR"], "plain"); os.makedirs(d, exist_ok=True); f = os.path.join(d, name)
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(path): subprocess.run(["node", os.path.join(HERE, "../lib/unsqueeze.mjs"), path, f], check=True)
    return read_pack(f)


# ---------------------------------------------------------------- the wood
class Wood:
    """Trees and shrubs of the game: feet, turns, and the triangles of their middle level (`tri` = 9 numbers each, one list for all kinds)."""
    def __init__(w, least=1.2):
        m, a = plain("veg.pack", os.path.join(ASSETS, "veg", "veg.pack")); n, b = plain("scatter.pack", os.path.join(OUT, "scatter.pack")); vb, ib = np.ascontiguousarray(a["vb"]), a["ib"]; inst = np.ascontiguousarray(b["inst"]); u, x = inst.view(np.uint32).reshape(-1, 4), inst.view(np.float32).reshape(-1, 4)
        kinds = [m["variants"].get(k) or {"height": 0} for k in n["variants"]]; tall = np.array([k["height"] > least for k in kinds]); var = u[:, 3] >> 24; ok = tall[var]; u, x, var = u[ok], x[ok].astype(np.float64), var[ok].astype(np.int64)
        tris, w.first, w.count, w.far_first, w.far_count, w.height, w.reach = [], *(np.zeros(len(kinds), np.int64) for _ in range(4)), *(np.zeros(len(kinds)) for _ in range(2)); at = 0
        for i, k in enumerate(kinds):
            if not tall[i]: continue
            for lod, f, c in ((min(1, len(k["lods"]) - 1), w.first, w.count), (len(k["lods"]) - 1, w.far_first, w.far_count)):
                j = np.concatenate([ib[p["first"]:p["first"] + p["count"]] for p in k["lods"][lod]["parts"]]); p = vb[j, :6].copy().view(np.uint16).astype(np.float32) / 65535 * np.array(k["size"], np.float32) + np.array(k["lo"], np.float32); tris.append(p.reshape(-1, 9)); f[i], c[i] = at, len(p) // 3; at += len(p) // 3
            w.height[i], w.reach[i] = k["height"], np.abs(tris[-2]).reshape(-1, 3)[:, :2].max() * 1.42
        w.tri = np.concatenate(tris).astype(np.float32); w.var = var; w.foot = x[:, :3]; q = u[:, 3]; a = (q & 255) * (2 * np.pi / 256); sc = ((q >> 8) & 255) * .01; tx, ty = (((q >> 16) & 15).astype(float) - 8) * .04, (((q >> 20) & 15).astype(float) - 8) * .04
        cz, sz, cx, sx, cy, sy = np.cos(a), np.sin(a), np.cos(tx), np.sin(tx), np.cos(ty), np.sin(ty); O, I = np.zeros_like(a), np.ones_like(a); M = lambda *r: np.stack(r, -1).reshape(-1, 3, 3)
        w.turn = (M(cz, -sz, O, sz, cz, O, O, O, I) @ M(cy, O, sy, O, I, O, -sy, O, cy) @ M(I, O, O, O, cx, -sx, O, sx, cx)) * sc[:, None, None]; w.size = w.height[var] * sc; w.wide = w.reach[var] * sc; say(len(var), "trees and shrubs,", round(w.count[var].sum() / 1e6), "million triangles")


class Land:
    """Height of the ground on a 1 m grid of the world, from the corners of its mesh."""
    def __init__(g):
        m, a = plain("land.pack", os.path.join(OUT, "land.pack")); vb, c = a["vb"], a["chunks"]; p = np.ascontiguousarray(vb[:, :6]).view(np.int16).reshape(-1, 3) / 32767.0; owner = np.zeros(len(vb), np.int64); ib = a["ib"]
        for i, k in enumerate(c):
            for f in (6 + 4, 12, 14)[1:]: pass
        # which corner belongs to which chunk: by the triangles of the finest level
        for i, k in enumerate(c): j = ib[int(k[10]):int(k[10]) + int(k[11])]; owner[j] = i
        P = p * c[owner, 3:4] + c[owner, :3]; used = np.zeros(len(vb), bool); [used.__setitem__(ib[int(k[10]):int(k[10]) + int(k[11])], True) for k in c]; P = P[used]; ds = np.arange(0, L, .5); hx = np.interp(ds, R.S, R.X), np.interp(ds, R.S, R.Y), np.interp(ds, R.S, R.Z); P = np.concatenate([P, np.stack(hx, 1)])
        g.x0, g.y0 = np.floor(P[:, 0].min()) - 2, np.floor(P[:, 1].min()) - 2; g.w, g.h = int(P[:, 0].max() - g.x0) + 3, int(P[:, 1].max() - g.y0) + 3; i, j = np.round(P[:, 0] - g.x0).astype(int), np.round(P[:, 1] - g.y0).astype(int)
        n = np.zeros((g.h, g.w)); z = np.zeros((g.h, g.w)); np.add.at(n, (j, i), 1); np.add.at(z, (j, i), P[:, 2]); have = n > 0; near = distance_transform_edt(~have, return_distances=False, return_indices=True); z = np.where(have, z / np.maximum(n, 1), 0)[tuple(near)]; g.z = gaussian_filter(z, 1.0); say("land", g.w, "x", g.h, "m, height", g.z.min().round(1), g.z.max().round(1))
    def at(g, x, y): return map_coordinates(g.z, [np.asarray(y, float).ravel() - g.y0, np.asarray(x, float).ravel() - g.x0], order=1, mode="nearest").reshape(np.shape(x))


def road_line(step=1.0): s = np.arange(0, L + .5, step); return s, np.interp(s, R.S, R.X), np.interp(s, R.S, R.Y), np.interp(s, R.S, R.HEAD)


# ---------------------------------------------------------------- the sun
@njit(fastmath=True, cache=True)
def draw(m, u0, v0, px, tri, first, count, turn, foot, U, V, D, jobs):
    """Largest t (distance towards the sun) of every texel of the map m."""
    H, W = m.shape
    for o in jobs:
        A = turn[o]; f = foot[o]; bu = f[0] * U[0] + f[1] * U[1]; bv = f[0] * V[0] + f[1] * V[1] + f[2] * V[2]; bt = f[0] * D[0] + f[1] * D[1] + f[2] * D[2]
        q = np.empty((3, 3))
        for c in range(3):
            q[0, c] = (U[0] * A[0, c] + U[1] * A[1, c]) / px; q[1, c] = (V[0] * A[0, c] + V[1] * A[1, c] + V[2] * A[2, c]) / px; q[2, c] = D[0] * A[0, c] + D[1] * A[1, c] + D[2] * A[2, c]
        bu = (bu - u0) / px; bv = (bv - v0) / px
        for k in range(first[o], first[o] + count[o]):
            x0 = q[0, 0] * tri[k, 0] + q[0, 1] * tri[k, 1] + q[0, 2] * tri[k, 2] + bu; y0 = q[1, 0] * tri[k, 0] + q[1, 1] * tri[k, 1] + q[1, 2] * tri[k, 2] + bv
            x1 = q[0, 0] * tri[k, 3] + q[0, 1] * tri[k, 4] + q[0, 2] * tri[k, 5] + bu; y1 = q[1, 0] * tri[k, 3] + q[1, 1] * tri[k, 4] + q[1, 2] * tri[k, 5] + bv
            x2 = q[0, 0] * tri[k, 6] + q[0, 1] * tri[k, 7] + q[0, 2] * tri[k, 8] + bu; y2 = q[1, 0] * tri[k, 6] + q[1, 1] * tri[k, 7] + q[1, 2] * tri[k, 8] + bv
            i0 = max(int(np.ceil(min(x0, x1, x2) - .5)), 0); i1 = min(int(np.floor(max(x0, x1, x2) - .5)), W - 1); j0 = max(int(np.ceil(min(y0, y1, y2) - .5)), 0); j1 = min(int(np.floor(max(y0, y1, y2) - .5)), H - 1)
            if i1 < i0 or j1 < j0: continue
            det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(det) < 1e-9: continue
            t = q[2, 0] * tri[k, 0] + q[2, 1] * tri[k, 1] + q[2, 2] * tri[k, 2] + bt; r = 1 / det; tb = q[2, 0] * (tri[k, 3] - tri[k, 0]) + q[2, 1] * (tri[k, 4] - tri[k, 1]) + q[2, 2] * (tri[k, 5] - tri[k, 2]); tc = q[2, 0] * (tri[k, 6] - tri[k, 0]) + q[2, 1] * (tri[k, 7] - tri[k, 1]) + q[2, 2] * (tri[k, 8] - tri[k, 2])
            for j in range(j0, j1 + 1):
                for i in range(i0, i1 + 1):
                    dx, dy = i + .5 - x0, j + .5 - y0; b = (dx * (y2 - y0) - (x2 - x0) * dy) * r; c = ((x1 - x0) * dy - dx * (y1 - y0)) * r
                    if b >= 0 and c >= 0 and b + c <= 1: m[j, i] = max(m[j, i], t + b * tb + c * tc)


@njit(fastmath=True, cache=True)
def seen(m, u, v, t, px, cu, cv, disc, n, turn, bias):
    """Share of the sun that a cell of the size cu x cv (metres on the map) around (u, v) sees: n rays, each to another place of the disc."""
    H, W = m.shape; free = 0.0; far = 0.0; hit = 0
    for k in range(6):                                                                                                       # how far away is what throws the shadow?
        a = k * 2.399963 + turn; r = disc * 14 * np.sqrt((k + .5) / 6); i = int((u + r * np.cos(a)) / px); j = int((v + r * np.sin(a)) / px)
        if 0 <= i < W and 0 <= j < H and m[j, i] > t + bias: far += m[j, i] - t; hit += 1
    r0 = disc * (far / hit if hit else 3.0); g = 0.0
    for k in range(n):
        a = k * 2.399963 + turn; r = r0 * np.sqrt((k + .5) / n); g = (g + .618034) % 1.0; i = int((u + r * np.cos(a) + ((k + .5) / n - .5) * cu) / px); j = int((v + r * np.sin(a) + (g - .5) * cv) / px)
        if not (0 <= i < W and 0 <= j < H) or m[j, i] <= t + bias: free += 1
    return free / n


@njit(parallel=True, fastmath=True, cache=True)
def tiles(at, u0, a0, tri, first, count, turn, foot, box, size, wide, U, V, D, disc, z, zx, zy, ahead, want, vol, gnd, px, tile, nv, ng, gin, layers, step, wet):
    """Volume and ground of every tile. at = numbers of the tiles; want = 1: ground too."""
    H, W = z.shape; vt = tile / nv; gt = tile / gin; pad = (ng - gin) // 2; se, ce = D[2], V[2]
    for q in prange(len(at)):
        # corner of the map: the tile with a border, from its lowest ground to the top of the volume
        ut, at_ = u0 + at[q, 0] * tile, a0 + at[q, 1] * tile; lo, hi = 1e9, -1e9; zz = np.empty((ng, ng))
        for j in range(ng):
            for i in range(ng):
                u = ut + (i - pad + .5) * gt; a = at_ + (j - pad + .5) * gt; x = u * U[0] + a * ahead[0] - zx; y = u * U[1] + a * ahead[1] - zy; x = min(max(x, 0), W - 1.001); y = min(max(y, 0), H - 1.001); ix, iy = int(x), int(y); fx, fy = x - ix, y - iy
                h = (z[iy, ix] * (1 - fx) + z[iy, ix + 1] * fx) * (1 - fy) + (z[iy + 1, ix] * (1 - fx) + z[iy + 1, ix + 1] * fx) * fy; zz[j, i] = h; lo = min(lo, h); hi = max(hi, h)
        top = hi + np.exp(step * (layers - 1)); b = 1.6; mu, mv = ut - b, -(at_ + tile + b) * se + (lo - .5) * ce; w, h = int((tile + 2 * b) / px), int((-(at_ - b) * se + top * ce - mv) / px) + 1; m = np.full((h, w), -1e9, np.float32)
        jobs = np.empty(len(foot), np.int64); n = 0; mu1, mv1 = mu + w * px, mv + h * px
        for o in range(len(foot)):
            if box[o, 0] + wide[o] < mu or box[o, 0] - wide[o] > mu1: continue
            if box[o, 1] + size[o] * ce + wide[o] * se < mv or box[o, 1] - wide[o] * se - 1 > mv1: continue
            jobs[n] = o; n += 1
        draw(m, mu, mv, px, tri, first, count, turn, foot, U, V, D, jobs[:n])
        for k in range(layers):
            hk = np.exp(step * k) - 1
            for j in range(nv + 2):
                for i in range(nv + 2):
                    u = ut + (i - .5) * vt; a = at_ + (j - .5) * vt; gi = min(max(int((i - .5) * vt / gt) + pad, 0), ng - 1); gj = min(max(int((j - .5) * vt / gt) + pad, 0), ng - 1); hh = zz[gj, gi] + hk + .04
                    vol[q, k, j, i] = seen(m, u - mu, -a * se + hh * ce - mv, a * ce + hh * se, px, vt, vt * se, disc, 24, ((i * 7 + j * 13 + k * 5) % 16) * .3927, .10)
        if want[q] >= 0:
            for j in range(ng):
                for i in range(ng): u = ut + (i - pad + .5) * gt; a = at_ + (j - pad + .5) * gt; hh = zz[j, i] + .02; gnd[want[q], j, i] = seen(m, u - mu, -a * se + hh * ce - mv, a * ce + hh * se, px, gt, gt * se, disc, 20, ((i * 5 + j * 3) % 8) * .7854, .10)


@njit(parallel=True, fastmath=True, cache=True)
def wide_volume(m, mu, mv, px, u0, a0, cell, z, zx, zy, U, ahead, se, ce, disc, step, out):
    K, A, B = out.shape; H, W = z.shape
    for j in prange(A):
        for i in range(B):
            u = u0 + (i + .5) * cell; a = a0 + (j + .5) * cell; x = min(max(int(u * U[0] + a * ahead[0] - zx + .5), 0), W - 1); y = min(max(int(u * U[1] + a * ahead[1] - zy + .5), 0), H - 1)
            for k in range(K): hh = z[y, x] + np.exp(step * k) - 1 + .05; out[k, j, i] = seen(m, u - mu, -a * se + hh * ce - mv, a * ce + hh * se, px, cell, cell * se, disc, 48, ((i * 7 + j * 13 + k * 5) % 16) * .3927, .3)


def avif(name, a, q): f = os.path.join(OUT, name); Image.fromarray(np.round(np.sqrt(np.clip(a, 0, 1)) * 255).astype(np.uint8)).save(f + ".tmp.avif", quality=q, subsampling="4:4:4", speed=6); os.replace(f + ".tmp.avif", f); say(name, a.shape, os.path.getsize(f))


def sun(w, g, low=None):
    """low: other things for the ground, with the grass that would only darken itself in the volume."""
    se, ce = np.sin(EL), np.cos(EL); U, V, D = np.array([*RIGHT, 0.]), UP, DIR; s, x, y, head = road_line(); X, Y = np.meshgrid(np.arange(g.w) + g.x0, np.arange(g.h) + g.y0); cu, ca = X * RIGHT[0] + Y * RIGHT[1], X * AHEAD[0] + Y * AHEAD[1]
    # ---- tiles that touch the road and its surroundings
    u0, a0 = np.floor(cu.min() / TILE) * TILE, np.floor(ca.min() / TILE) * TILE; cols, rows = int((cu.max() - u0) / TILE) + 1, int((ca.max() - a0) / TILE) + 1; cx = u0 + (np.arange(cols) + .5) * TILE; cy = a0 + (np.arange(rows) + .5) * TILE; ru, ra = x * RIGHT[0] + y * RIGHT[1], x * AHEAD[0] + y * AHEAD[1]
    d = np.sqrt((np.maximum(np.abs(cx[None, :, None] - ru) - TILE / 2, 0)) ** 2 + (np.maximum(np.abs(cy[:, None, None] - ra) - TILE / 2, 0)) ** 2).min(-1); at = np.argwhere(d < NEAR)[:, ::-1]; on = d[at[:, 1], at[:, 0]] < ON_ROAD; want = np.where(on, np.cumsum(on) - 1, -1); say(len(at), "tiles of", cols, "x", rows, "-", on.sum(), "with ground")
    vol = np.zeros((len(at), LAYERS, VOL + 2, VOL + 2), np.float32); gnd = np.zeros((on.sum(), GND, GND), np.float32); f = w.foot; box = np.stack([f @ U, f @ V], 1)
    tiles(at.astype(np.int64), u0, a0, w.tri, w.first[w.var], w.count[w.var], w.turn, f, box, w.size, w.wide, U, V, D, DISC, g.z, g.x0, g.y0, AHEAD, want, vol, gnd, .05, TILE, VOL, GND, GND_IN, LAYERS, STEP, 0)
    if low: o = np.stack([low.foot @ U, low.foot @ V], 1); k = np.nonzero(on)[0]; tiles(at[k].astype(np.int64), u0, a0, low.tri, low.first[low.var], low.count[low.var], low.turn, low.foot, o, low.size, low.wide, U, V, D, DISC, g.z, g.x0, g.y0, AHEAD, want[k], np.zeros((len(k), 1, VOL + 2, VOL + 2), np.float32), gnd, .05, TILE, VOL, GND, GND_IN, 1, STEP, 0)
    say("tiles: mean sun on the ground", gnd.mean().round(3), "in the volume, bottom to top", vol.mean((0, 2, 3))[[0, 9, 18, 27]].round(2).tolist())
    # ---- the rest of the wood, coarse
    px = .25; mu, mv = u0 - 4, (f @ V).min() - 20; m = np.full((int(((f @ V + w.size).max() - mv) / px) + 60, int((cols * TILE + 8) / px)), -1e9, np.float32); draw(m, mu, mv, px, w.tri, w.far_first[w.var], w.far_count[w.var], w.turn, f, U, V, D, np.arange(len(f))); nu, na = int(cols * TILE / WIDE), int(rows * TILE / WIDE); far = np.zeros((LAYERS, na, nu), np.float32)
    wide_volume(m, mu, mv, px, u0, a0, WIDE, g.z, g.x0, g.y0, RIGHT, AHEAD, se, ce, DISC, STEP, far); mean = np.stack([gaussian_filter(k, 2.0) for k in far])[:, :na // 2 * 2, :nu // 2 * 2]; mean = mean.reshape(LAYERS, na // 2, 2, nu // 2, 2).mean((2, 4)); say("wide", far.shape, far.mean((1, 2))[[0, 9, 18, 27]].round(2).tolist())
    # ---- one texture: wide, mean, tiles
    x0 = nu + 2 + nu // 2 + 2 + 1; PER_ROW = min(40, (2048 - x0) // (VOL + 2)); W, H = x0 + PER_ROW * (VOL + 2), max(na + 2, -(-len(at) // PER_ROW) * (VOL + 2)); A = np.zeros((LAYERS, H, W), np.float32); A[:, 1:na + 1, 1:nu + 1] = far; A[:, 0, 1:nu + 1], A[:, na + 1, 1:nu + 1], A[:, :na + 2, 0], A[:, :na + 2, nu + 1] = far[:, 0], far[:, -1], A[:, :na + 2, 1], A[:, :na + 2, nu]
    mx = nu + 3; A[:, 1:na // 2 + 1, mx:mx + nu // 2] = mean
    for q in range(len(at)): X_, Y_ = x0 + q % PER_ROW * (VOL + 2), q // PER_ROW * (VOL + 2); A[:, Y_:Y_ + VOL + 2, X_:X_ + VOL + 2] = vol[q]
    P = np.pad(A, ((0, -LAYERS % 3), (0, 0), (0, 0))); n3 = len(P) // 3; columns = 2; sheet = np.zeros((-(-n3 // columns) * H, columns * W, 3), np.float32)
    for k in range(n3): sheet[k // columns * H:(k // columns + 1) * H, k % columns * W:(k % columns + 1) * W] = P[3 * k:3 * k + 3].transpose(1, 2, 0)
    avif("sun_volume.avif", sheet, 62); gr = -(-len(gnd) // GND_ROW); G = np.zeros((gr * GND, GND_ROW * GND), np.float32)
    for q in range(len(gnd)): G[q // GND_ROW * GND:(q // GND_ROW + 1) * GND, q % GND_ROW * GND:(q % GND_ROW + 1) * GND] = gnd[q]
    avif("sun_ground.avif", G, 60)
    # ---- heights of the ground every 2 m, below them the table: number of the tile + 1, first for the volume, then for the ground
    hw, hh = int(cols * TILE / 2), int(rows * TILE / 2); hu, ha = np.meshgrid(u0 + (np.arange(hw) + .5) * 2, a0 + (np.arange(hh) + .5) * 2); T = np.zeros((hh + rows, max(hw, 2 * cols)), np.float32); T[:hh, :hw] = g.at(hu * RIGHT[0] + ha * AHEAD[0], hu * RIGHT[1] + ha * AHEAD[1]); T[hh + at[:, 1], at[:, 0]] = np.arange(len(at)) + 1; T[hh + at[on, 1], cols + at[on, 0]] = want[on] + 1
    whole = [u0, a0, u0 + cols * TILE, a0 + rows * TILE]; place = dict(box=whole, vol=[1, 1, nu, na], height=[0, 0, hw, hh])
    s0 = dict(name="summer", azimuth=N.SUN[0], elevation=N.SUN[1], dir=DIR.tolist(), right=RIGHT.tolist(), ahead=AHEAD.tolist(), wide=place, mean=dict(place, vol=[mx, 1, nu // 2, na // 2]), fine=place, tiles=dict(size=TILE, cols=cols, rows=rows, volume=dict(x0=x0, texels=VOL, row=PER_ROW), ground=dict(texels=GND_IN, cell=GND, row=GND_ROW)))
    publish("sun.pack", dict(layers=LAYERS, step=STEP, look=.7, volume=dict(size=[W, H, LAYERS], file="volume.avif", columns=columns, tiles=n3), ground=dict(size=[GND_ROW * GND, gr * GND], file="ground.avif"), height=[T.shape[1], T.shape[0]], suns=[s0]), dict(height=T.astype(np.float16).view(np.uint16)))


# ---------------------------------------------------------------- the sky
CELL, CZ = 3, 2; CLUMP = .75; LEAF, ROAD, FLOOR = np.array([.100, .175, .052]), np.array([.215, .185, .147]), np.array([.060, .090, .030])                      # what crowns, road and floor of the wood throw back


@njit(fastmath=True, cache=True)
def fill(out, pts, area, var, turn, foot, x0, y0, z, zx, zy):
    """Leaf area (one side, half of it faces any direction) of all trees in cells of 1 m."""
    K, H, W = out.shape
    for o in range(len(var)):
        A, f, P = turn[o], foot[o], pts[var[o]]; s = A[0, 0] ** 2 + A[1, 0] ** 2 + A[2, 0] ** 2; a = area[var[o]] / len(P) * s * .5; zf = z[min(max(int(f[1] - zy + .5), 0), z.shape[0] - 1), min(max(int(f[0] - zx + .5), 0), z.shape[1] - 1)]
        for k in range(len(P)):
            x = f[0] + A[0, 0] * P[k, 0] + A[0, 1] * P[k, 1] + A[0, 2] * P[k, 2] - x0; y = f[1] + A[1, 0] * P[k, 0] + A[1, 1] * P[k, 1] + A[1, 2] * P[k, 2] - y0; h = f[2] + A[2, 0] * P[k, 0] + A[2, 1] * P[k, 1] + A[2, 2] * P[k, 2] - zf; i, j, l = int(x), int(y), int(h)
            if 0 <= i < W and 0 <= j < H and 0 <= l < K: out[l, j, i] += a


@njit(fastmath=True, cache=True)
def ray(ext, src, gsrc, sky, x, y, h, d, start, out):
    """Light of all skies that arrives from the direction d: sky between the leaves, leaves, floor. out = (skies, 3); -> share of the sky that can be seen"""
    K, H, W = ext.shape; n = sky.shape[0]; T = 1.0; t = start; out[:] = 0
    while t < 110:
        px, py, pz = x + d[0] * t, y + d[1] * t, h + d[2] * t
        if pz < 0:
            i, j = int(px) // CELL, int(py) // CELL
            if 0 <= i < gsrc.shape[2] and 0 <= j < gsrc.shape[1]:
                for q in range(n):
                    for c in range(3): out[q, c] += T * gsrc[q, j, i, c]
            return 0.0
        if pz >= K: break
        if px < 0 or py < 0 or px >= W or py >= H: break
        i, j, k = int(px), int(py), int(pz); e = ext[k, j, i]
        if e > 1e-4:
            a = T * (1 - np.exp(-e))
            for q in range(n):
                for c in range(3): out[q, c] += a * src[q, k // CZ, j // CELL, i // CELL, c]
            T -= a
            if T < .008: return 0.0
        t += 1.0
    if d[2] <= 0: return 0.0
    for q in range(n):
        for c in range(3): out[q, c] += T * sky[q, c]
    return T


@njit(parallel=True, fastmath=True, cache=True)
def cells(ext, src, gsrc, sky, dirs, l, esun, leaf, floor, isroad, new, gnew):
    """What leaves and floor give away: one step more of the light that goes from leaf to leaf."""
    n, K, H, W, _ = src.shape; m = len(dirs); up = dirs[:, 2]
    for j in prange(H):
        a = np.empty((n, 3)); s = np.empty((n, 3)); g = np.empty((n, 3))
        for i in range(W):
            for k in range(K):
                x, y, h = (i + .5) * CELL, (j + .5) * CELL, (k + .5) * CZ if k else .4; s[:] = 0; g[:] = 0
                for b in range(m):
                    ray(ext, src, gsrc, sky[:, b], x, y, h, dirs[b], .5 + (b * .618 % 1.0), a)
                    for q in range(n):
                        for c in range(3): s[q, c] += a[q, c]; g[q, c] += a[q, c] * max(up[b], 0)
                T = 1.0; t = .5                                                                                                 # the sun itself
                while t < 60 and T > .01:
                    X, Y, Z = int(x + l[0] * t), int(y + l[1] * t), int(h + l[2] * t)
                    if not (0 <= X < ext.shape[2] and 0 <= Y < ext.shape[1] and 0 <= Z < ext.shape[0]): break
                    T *= np.exp(-ext[Z, Y, X]); t += 1
                for q in range(n):
                    for c in range(3):
                        new[q, k, j, i, c] = leaf[c] * (s[q, c] / m + esun[q, c] * T / (4 * np.pi))
                        if k == 0: gnew[q, j, i, c] = (floor[0, c] if isroad[j, i] else floor[1, c]) * (g[q, c] * 4 / m + esun[q, c] * T * l[2] / np.pi)


@njit(parallel=True, fastmath=True, cache=True)
def nodes(ext, src, gsrc, sky, dirs, P, six):
    """Six sides at the places P: irradiance / pi. six = (n, skies, 6, 3)"""
    m = len(dirs)
    for p in prange(len(P)):
        a = np.empty((sky.shape[0], 3))
        for b in range(m):
            ray(ext, src, gsrc, sky[:, b], P[p, 0], P[p, 1], P[p, 2], dirs[b], .4 + (b * .618 % 1.0) * .8, a)
            for c in range(3):
                v = dirs[b, c]; k = 2 * c + (1 if v < 0 else 0)
                for q in range(a.shape[0]):
                    for r in range(3): six[p, q, k, r] += a[q, r] * abs(v) * 4 / m


def summer_sky(d, clouds, reach):
    """summer_sky() of ambient.wgsl."""
    sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); z = np.maximum(d[..., 2], 0); k = .55 / (reach * (z + .10)); qx, qy = np.clip((d[..., 0] * AHEAD[1] - d[..., 1] * AHEAD[0]) * k, -.999, .999), np.clip((d[..., 0] * AHEAD[0] + d[..., 1] * AHEAD[1]) * k, -.999, .999); h, w = clouds.shape
    den = sm(clouds[((qy * .5 + .5) * h).astype(int), ((qx * .5 + .5) * w).astype(int)] / 255.0, .56, .95) * sm(d[..., 2], .02, .16); c = np.maximum(d @ DIR, 0); pale = np.exp(-4.2 * z)[..., None]; V = lambda *a: np.array(a, float); E = lambda a: a[..., None]
    blue = V(.040, .125, .375) * (1 - pale) + V(.195, .340, .560) * pale + V(1, .95, .86) * E(.05 * c ** 4 + .24 * c ** 16 + 1.1 * c ** 64); m = E(den * den * .75); white = (V(.80, .79, .77) * (1 - m) + V(.38, .43, .51) * m) * E(.92 + .5 * c ** 8); m = E(den * .92); return blue * (1 - m) + white * m


def sphere(n): k = np.arange(n) + .5; z = 1 - 2 * k / n; a = k * 2.399963229728653; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def sky(w, g):
    # ---- crowns
    rng = np.random.default_rng(1); pts, area = np.zeros((len(w.first), 900, 3), np.float32), np.zeros(len(w.first))
    for v in np.unique(w.var):
        t = w.tri[w.first[v]:w.first[v] + w.count[v]].reshape(-1, 3, 3).astype(float); a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; area[v] = a.sum(); i = rng.choice(len(t), 900, p=a / a.sum()); b = rng.random((900, 2)); b = np.where(b.sum(1, keepdims=True) > 1, 1 - b, b); pts[v] = t[i, 0] + b[:, :1] * (t[i, 1] - t[i, 0]) + b[:, 1:] * (t[i, 2] - t[i, 0])
    x0, y0 = g.x0, g.y0; nx, ny = -(-g.w // CELL) * CELL, -(-g.h // CELL) * CELL; ext = np.zeros((26, ny, nx), np.float32); fill(ext, pts, area, w.var, w.turn, w.foot, x0, y0, g.z, g.x0, g.y0); ext *= CLUMP; say("leaves", ext.shape, "mean depth from above", ext.sum(0).mean().round(2))
    # ---- skies: closed (sky.pack) and summer
    m, k = read_pack(os.path.join(ASSETS, "sky", "sky.pack")); e, E = read_pack(os.path.join(ASSETS, "sky", "evening.pack")); up = np.array(m["openUp"]); pic = hdr.rgb9e5_decode(k["rgb9e5"][:1024 // 32 * 32]).reshape(32, 32, 64, 32, 3).mean((1, 3)); reach = e["clouds"]["reach"]
    def skies(d): v = np.clip(((.5 - np.arcsin(d[:, 2]) / np.pi) * 32).astype(int), 0, 31); u = np.clip(((.5 - np.arctan2(d[:, 1], d[:, 0]) / (2 * np.pi)) * 64).astype(int), 0, 63); return np.stack([pic[v, u], summer_sky(d, E["clouds"], reach)]).astype(np.float64) * (d[None, :, 2:] > 0)
    fine = sphere(20000); plate = (skies(fine) * np.maximum(fine[None, :, 2:], 0)).sum(1) * 4 / len(fine); up2 = plate[1]; say("plate under the open sky: closed", plate[0].round(3).tolist(), "in the pack", up.round(3).tolist(), "summer", up2.round(3).tolist(), "sun on it", (SUN * DIR[2] / np.pi).round(3).tolist())
    # ---- light from leaf to leaf, twice
    ds, rx, ry, _ = road_line(.5); isroad = np.zeros((ny // CELL, nx // CELL), bool); isroad[((ry - y0) / CELL).astype(int), ((rx - x0) / CELL).astype(int)] = True; src = np.zeros((2, 26 // CZ, ny // CELL, nx // CELL, 3)); gs = np.zeros((2, ny // CELL, nx // CELL, 3)); es = np.stack([0 * SUN, SUN]); d = sphere(72)
    for _ in range(2): new, gn = np.zeros_like(src), np.zeros_like(gs); cells(ext, src, gs, skies(d), d, DIR, es, LEAF, np.stack([ROAD, FLOOR]), isroad, new, gn); src, gs = new, gn
    say("leaves give", src.mean((1, 2, 3)).round(4).tolist())
    # ---- the light volume of the game
    G = Grid(S=int(L / N.LIGHT["ds"]) + 1, ds=N.LIGHT["ds"]); d = sphere(400); D = skies(d); s = G.s; X, Y, H = np.interp(s, R.S, R.X), np.interp(s, R.S, R.Y), np.interp(s, R.S, R.HEAD); q = np.empty((G.S, G.D, G.H, 3)); q[..., 0] = (X[:, None] + np.cos(H)[:, None] * G.d - x0)[..., None]; q[..., 1] = (Y[:, None] - np.sin(H)[:, None] * G.d - y0)[..., None]; q[..., 2] = G.h
    six = np.zeros((G.n, 2, 6, 3)); nodes(ext, src, gs, D, d, q.reshape(-1, 3), six); six = six.reshape(G.S, G.D, G.H, 2, 6, 3); say("nodes")
    fl = q[:, :, 0].copy(); fl[..., 2] = .03; f6 = np.zeros((G.S * G.D, 2, 6, 3)); nodes(ext, src, gs, D, d, fl.reshape(-1, 3), f6); floor = f6[:, :, 4].reshape(G.S, G.D, 2, 3) * .80
    low = 1 - .38 * np.exp(-G.h / .45)[None, None] * SK.sst(2.6, 3.6, np.abs(G.d))[None, :, None]; T = np.zeros((2, 6, G.H + 1, G.D, G.S, 3), np.float32); T[:, :, :G.H] = (six * low[..., None, None, None]).transpose(3, 4, 2, 1, 0, 5); T[:, 5, G.H] = floor.transpose(2, 1, 0, 3)
    from make_pack import shorter
    amb = [shorter(hdr.rgb9e5(t.reshape(-1, G.D, G.S, 3))) for t in T]; mid = G.D // 2; share = float(floor[:, :, 1, 1].mean() / six[:, :, 2, 1, 4, 1].mean()); say("over the road / open, closed and summer:", (six[:, mid, 2, :, 4, 1].mean(0) / [up[1], up2[1]]).round(2).tolist(), "share", round(share, 2))
    # ---- packs
    old, _ = read_pack(os.path.join(ASSETS, "stage", "light.pack")); o = np.load(os.path.join(os.environ["FILM_DIR"], "sim", "env_open.npz")); a = o["open"].T; h_, w_ = a.shape; P = list(old["params"]); P[:4], P[6], P[14] = G.params()[:4], -1.0, share; P[16:20] = [float(o["x0"]), float(o["y0"]), 1 / (3 * w_), 1 / (3 * h_)]; P[28:31] = up.tolist()
    meta = dict(old, open=dict(old["open"], x0=float(o["x0"]), y0=float(o["y0"]), w=w_, h=h_), params=[float(x) for x in P]); meta["ground"] = dict(old["ground"], up=up.tolist(), strips=N.LIGHT["strips"]); meta["amb"] = dict(old["amb"], ds=G.ds, S=G.S); publish("light.pack", meta, dict(open=np.round(np.clip(a, 0, 1) * 255).astype(np.uint8), amb=amb[0]))
    e = dict(e, up=up2.tolist(), sun=dict(azimuth=N.SUN[0], elevation=N.SUN[1]), amb=dict(e["amb"], s0=0.0, ds=G.ds, S=G.S), ground=dict(s0=L, strips=N.LIGHT["strips"] + 1, top=up2.tolist())); publish("evening.pack", e, dict(clouds=E["clouds"], banks=np.zeros((h_, w_), np.uint8), amb=amb[1]))
    # ---- light on the ground: how much of the plate is left between the trees (both skies together), and the small plants
    gs_, gd = np.arange(0, L, 1.0), np.arange(-15, 15.1, .5); X, Y, H = np.interp(gs_, R.S, R.X), np.interp(gs_, R.S, R.Y), np.interp(gs_, R.S, R.HEAD); q = np.empty((len(gs_), len(gd), 3)); q[..., 0] = X[:, None] + np.cos(H)[:, None] * gd - x0; q[..., 1] = Y[:, None] - np.sin(H)[:, None] * gd - y0; q[..., 2] = .03
    f = np.zeros((q.size // 3, 2, 6, 3)); nodes(ext, src, gs, D, d, q.reshape(-1, 3), f); f = f[:, :, 4].reshape(len(gs_), len(gd), 2, 3); f = np.sqrt((f[:, :, 0] / up)[..., 1] * (f[:, :, 1] / up2)[..., 1]); n = int(L / SK.TEXEL); J, I = np.meshgrid((np.arange(SK.ROWS) + .5) * SK.TEXEL / .5, (np.arange(n) + .5) * SK.TEXEL); f = map_coordinates(f, [I, J], order=1, mode="nearest"); p = SK.plants(); v = np.sqrt(np.clip(f * (1 - .62 * p) * .985, 0, 1))
    def strip(a): i = np.clip(np.arange(SK.W) - SK.PAD + round(a / SK.TEXEL), 0, len(v) - 1); return v[i].T
    SK.avif("ground_light.avif", np.repeat(np.concatenate([strip(k * SK.STRIP) for k in range(N.LIGHT["strips"])])[..., None], 3, 2)); say("light on the road / open", (v[:, 100:140] ** 2).mean().round(3), "beside it", (v[:, 40:80] ** 2).mean().round(3))


if __name__ == "__main__":
    what = sys.argv[1:] or ["sun", "sky", "drive"]
    if "sun" in what or "sky" in what: w, g = Wood(), Land()
    if "sun" in what: sun(w, g)
    if "sky" in what: sky(w, g)
    if "drive" in what: SK.drive()
