"""What people and water have made beside the road in Norway: the rock over the tunnel, guard stones along the drops, dry walls that hold the road up, the waterfall and the stream that leaves it. Places: GUARD, DROPS, NOSE, FALL and STREAM in the numbers of the road (roads/ravneskar.py). pipeline/dorset/things.py puts all of it into props.pack, among the solids and into the shadows, and calls places() and wall().

Colours as there, 12 bits; above them the material (props.wgsl, stuff()): CUT stone, DRY walls laid by hand, ROCK, WATER that runs along v (u = metres across a bed 7 or 4.2 m wide, from .5 on; v = metres along / 12)."""
import os, sys
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dorset"))
import route as R
import env_build as E
from things import Shape, T
from yard import axes, block, lay, outward, rock, round_
CUT, DRY, ROCK, WATER = (k << 12 for k in (1, 2, 3, 5)); N, RE = R._N, E.RELIEF
level = lambda s: np.interp(s, R.S, R.Z); DEEP = getattr(R, "DEEP", 0.0)                                           # metres of snow, 0 = none: what stands on the ground stands so deep in it


def tunnel():
    """The spur closes over the road: land.pack has the walls up to the top, this is the rock between them, with the rough vault that was blasted into it."""
    q = N.NOSE; p, right, ahead, h = axes(q["s"]); z0 = float(level(q["s"])); st = .60; long = q["half"] + 5; ax = [np.arange(-7.4, 7.4 + st, st), np.arange(-long, long + st, st), np.arange(1.0, q["high"] + 8, st)]; X, Y, Z = np.meshgrid(*ax, indexing="ij"); Q = p + X[:, :, 0].reshape(-1, 1) * right + Y[:, :, 0].reshape(-1, 1) * ahead
    cap = RE.nose(Q)[0].reshape(X.shape[:2])[:, :, None] - .12; road = (level(q["s"] + ax[1]) - z0)[None, :, None]; w = E.R.fbm(X / 2.2 + Y / 3.4, Z / 2.0 + Y / 2.6, 431, 3)
    vault = 5.9 - 3.7 * np.clip(np.abs(X) / 5.1, 0, 1.4) ** 2.5 + (.50 - .32 * np.clip(np.abs(X) / 5.1, 0, 1)) * w + road; f = np.minimum(np.minimum(cap - Z, Z - vault), 7.0 - np.abs(X)); P, n, c, uv, F, ao = rock(f, [a[0] for a in ax], st, lambda g: np.where(g[:, 2] < 6.8, .75, 1.0), 0x999)
    M = np.array([[np.cos(h), np.sin(h), 0], [-np.sin(h), np.cos(h), 0], [0, 0, 1.0]]); P = P @ M.T + [*p, z0]; print("tunnel:", len(F), "triangles, lowest rock over the road", round(float((P[:, 2] - level(E.sd(P[:, :2])[0]))[np.abs(E.sd(P[:, :2])[1]) < 3].min()), 2), "m"); return (P, n @ M.T, c, uv, F, ao)


def guards(r):
    """Rough stones on the outer edge, one every few metres: so were such roads kept safe before there were rails."""
    out, solid = [], []
    for a, b, side, _ in N.DROPS:
        for s in np.arange(a + 1, b, 2.7):
            s = s + r.normal(0, .15); d = side * (5.05 + r.normal(0, .06)); p, right, ahead, h = axes(s, d); l, w, c = r.uniform(.50, .74), r.uniform(.32, .44), r.uniform(.62, .84); z = float(E.height(p[None])[0]) - .22 - .6 * DEEP; t = h + r.normal(0, .10); out.append(lay(block(l * .9, w, c + .2, int((0xAA9, 0x999, 0xBBA, 0xAA9)[int(r.integers(4))]) | CUT, r), p, z, t + np.pi / 2)); solid.append((*p, .34, z + c + .2, T["boulder"]))
    return out, solid


def poles(r):
    """Tall orange sticks along the crest of both snowbanks: they tell the driver of the plough, and everybody else, where the road is."""
    out = []; step = getattr(N, "POLES", 0)
    if not step: return out
    for side in (-1, 1):
        for s in np.arange(9 if side > 0 else 9 + step / 2, R.L, step):
            if N.TUNNEL[0] - 4 < s < N.TUNNEL[1] + 4: continue
            s = s + r.normal(0, .5); d = side * (float(R.foot(s, side)) + .55 + .55 * float(R.bank_height(s, side)) + r.normal(0, .06)); p, right, ahead, h = axes(s, d); z = float(E.height(p[None])[0]); P, n, *q = block(.036, .036, 2.35, 0xD61, r); lean = r.normal(0, .035, 2); P = P.copy(); P[:, :2] *= .5; P[:, :2] += P[:, 2:] * lean; out.append(lay((P, n, *q), p, z - .55, h))
    return out


def holding():
    """Below the edge the road stands on a wall laid without mortar, as high as the ground falls away there."""
    out = []
    for a, b, side, deep in N.DROPS:
        s = np.arange(a, b + .1, 2.5); d = np.arange(5.2, 10.5, .1); G = np.stack([E.height(R.xy(np.full(len(d), k), side * d)) for k in s]); top = G[:, :3].max(1) - DEEP; low = np.minimum(G.min(1) + .0, top - .3); t = Shape(); hit = (G < (top - .80 * (top - G[:, d < 8.5].min(1)))[:, None]).argmax(1); foot = np.clip(d[hit] + .30, 5.9, 8.6); head = 5.52; tall = np.array([top[i] - G[i, min(hit[i] + 4, len(d) - 1)] for i in range(len(s))]); H = R.heading(s)
        P0, P1 = R.xy(s, np.full(len(s), side * head)), R.xy(s, side * foot)
        for i in range(len(s) - 1):
            if min(tall[i], tall[i + 1]) < .7: continue
            u = i * 2.5 % 12.5 + .5; q = np.array([[*P1[i], top[i] - tall[i] - .4], [*P1[i + 1], top[i + 1] - tall[i + 1] - .4], [*P0[i + 1], top[i + 1] - .10], [*P0[i], top[i] - .10]]); v = [(u, 0), (u + 2.5, 0), (u + 2.5, min(tall[i + 1] + .3, 15)), (u, min(tall[i] + .3, 15))]; flip = side > 0; q, v = (q, v) if flip else (q[::-1], v[::-1]); n = np.cross(q[1] - q[0], q[2] - q[0]); away = np.array([*(P1[i] - P0[i]), 0])
            if n @ away < 0: q, v = q[::-1], v[::-1]
            t.flat(q, 0x998 | DRY, v, [.7 if k[2] < top[i] - .5 else 1.0 for k in q])
        if t.at: out.append(t.done())
    return out


def run(points, wide, lift, seed, step=1.6, steep=False):
    """Water as a band of 7 points across that lies in its bed; the outer ones are stuck in the ground."""
    full = np.array(points, float); q = full[:, :2]; e = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; from scipy.interpolate import PchipInterpolator; f = PchipInterpolator(e, q); g = np.arange(0, e[-1], step); C = f(g); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True) + 1e-9; S = np.stack([-D[:, 1], D[:, 0]], 1); r = E.R.fbm(g / 9, 0 * g, seed, 3); half = wide(g / e[-1]) * (1 + .5 * r); k = np.linspace(-1, 1, 7); X = C[:, None] + (S[:, None] * (k * half[:, None])[..., None]); Z = E.height(X.reshape(-1, 2)).reshape(len(g), 7)
    mid = Z[:, 1:6].max(1) * .5 + Z[:, 1:6].mean(1) * .5 + lift; from scipy.ndimage import gaussian_filter1d; mid = gaussian_filter1d(np.minimum.accumulate(mid) if full.shape[1] == 2 else np.interp(g, e, full[:, 2]) + lift, 1.2); z = mid[:, None] - np.array([1.5, .22, .05, 0, .05, .22, 1.5]) * (1 + lift); P = np.concatenate([X, z[..., None]], -1); away = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.c_[C, mid], axis=0), axis=1))]
    i = np.arange((len(g) - 1) * 7).reshape(-1, 7)[:, :6].ravel(); F = np.concatenate([np.stack([i, i + 1, i + 8], 1), np.stack([i, i + 8, i + 7], 1)]); du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); n = np.cross(du, dv); n *= np.sign(n[..., 2:]); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; uv = np.stack([np.broadcast_to((k + 1) / 2 * (7.0 if steep else 4.2), P.shape[:2]) + .5, np.broadcast_to(away[:, None] / 12, P.shape[:2])], -1); m = len(g) * 7
    print("water:", round(float(away[-1])), "m, from", mid[0].round(1), "to", mid[-1].round(1)); assert away[-1] < 190; return outward((P.reshape(-1, 3), n.reshape(-1, 3), np.full(m, (0xFFF if steep else 0x888) | WATER), uv.reshape(-1, 2), F, np.ones(m)))


def places():
    r = np.random.default_rng(61); g, solid = guards(r); q = [(tunnel(), None, (0, 0, 0), "tunnel")] + [(k, None, (0, 0, 0), "guard stones") for k in g] + [(k, None, (0, 0, 0), "holding wall") for k in holding()] + [(k, None, (0, 0, 0), "snow pole") for k in poles(r)]
    q += [(run(N.FALL, lambda t: 2.3 + 2.6 * t, 1.1, 71, steep=True), None, (0, 0, 0), "waterfall"), *((run(l, lambda t: 2.1 + 0 * t, .10, 72 + i), None, (0, 0, 0), "stream") for i, l in enumerate(N.STREAM))]; return q, solid


def wall():
    """The foot of the rock as a row of cylinders where a car could come to it."""
    s = np.arange(2, R.L, 1.7); d = np.arange(4.4, 9.6, .2); a, b = np.meshgrid(s, d, indexing="ij"); out = []
    for side in (-1, 1):
        z = E.height(R.xy(a.ravel(), side * b.ravel())).reshape(a.shape); up = (z[:, 3:] - z[:, :-3]) > .85; k = np.nonzero(up.any(1))[0]; q = d[up[k].argmax(1)] + .35 + 1.5; p = R.xy(s[k], side * q); out += [(*x, 1.5, y + 3, T["boulder"]) for x, y in zip(p, E.height(p))]
    return out
