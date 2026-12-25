"""What people have put on a beach: huts, groynes of timber, rowing boats, small flags on canes that show where the stage runs; and the foot of the cliff, which a car cannot climb. Places: THINGS in the numbers of the road (roads/hive.py).
Everything is made here from boxes and a few curves, in paint and wood without pictures: the colour stands in the vertex (props.wgsl, painted()). pipeline/skye/move.py calls solids() and mesh(), light.py asks triangles() for the shadows."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.environ["FILM_DIR"], "assets"))
import route as R
import env_build as E
from film import BUILD, oct_encode, publish, read_pack, snorm
import solids as SO
N = getattr(R._N, "THINGS", {}); YARD = N.get("BUILDER") or ("yard" if hasattr(R._N, "YARD") else None); RELIEF = E.RELIEF; T = SO.T; WOOD, OLD, FELT, WHITE, CANE, RED = 0x986, 0xA97, 0x445, 0xEEE, 0xCA6, 0xC22                               # colours, 4 bits each for red, green and blue as they look on the screen
HUT = dict(w=2.05, l=2.45, up=.42, wall=2.0, ridge=.92)


class Shape:
    """Triangles with their normals, colours and the place on the wood: u across the boards (0 = no boards), v along them, in metres."""
    def __init__(t): t.p, t.n, t.c, t.uv, t.f, t.ao, t.at = [], [], [], [], [], [], 0
    def add(t, p, n, c, uv, f, ao=1.0): p = np.asarray(p, float); k = len(p); t.p.append(p); t.n.append(np.broadcast_to(np.asarray(n, float), (k, 3))); t.c.append(np.broadcast_to(c, k)); t.uv.append(np.broadcast_to(np.asarray(uv, float), (k, 2))); t.ao.append(np.broadcast_to(ao, k)); t.f.append(np.asarray(f) + t.at); t.at += k
    def flat(t, q, c, uv=(0, 0), ao=1.0):
        """A plane face with 3 or 4 corners, against the clock as seen from outside."""
        q = np.asarray(q, float); n = np.cross(q[1] - q[0], q[2] - q[0]); t.add(q, n / np.linalg.norm(n), c, uv, [[0, 1, 2], [0, 2, 3]][:len(q) - 2], ao)
    def box(t, a, b, c, grain=None, ao=1.0, M=None, under=False):
        """From corner a to corner b. grain = 0, 1, 2: boards along x, y or z."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            for side in (0, 1):
                if k == 2 and side == 0 and not under: continue
                q = np.empty((4, 3)); q[:, k] = b[k] if side else a[k]; q[:, i] = [a[i], b[i], b[i], a[i]]; q[:, j] = [a[j], a[j], b[j], b[j]]; q = q if side else q[::-1]; uv = np.zeros((4, 2))
                if grain is not None and grain != k: o = 3 - k - grain; uv = np.stack([q[:, o] - a[o] + .07, q[:, grain]], 1)
                t.flat(q if M is None else M(q), c, uv, ao)
    def done(t): return tuple(np.concatenate(x) for x in (t.p, t.n, t.c, t.uv, t.f, t.ao))


def hut(c, door):
    """A beach hut, its front towards -y, floor on two bearers."""
    t, (w, l, up, h, r) = Shape(), HUT.values(); x, y, z0, z1 = w / 2, l / 2, up, up + h; e = .13; slope = r / x
    for q in (-.62, .62): t.box((q * x - .06, -y - .75, -.35), (q * x + .06, y, up - .12), OLD, 1, .5)
    t.box((-x, -y - .80, up - .12), (x, y, up), WOOD, 0, .8, under=True); t.box((-x * .55, -y - 1.12, up - .27), (x * .55, -y - .80, up - .20), WOOD, 0, .8, under=True)
    lo, hi = .55, .72                                                                                             # less sky under the roof and near the floor
    for s in (-1, 1): q = np.array([(s * x, -y * s, z0), (s * x, y * s, z0), (s * x, y * s, z1), (s * x, -y * s, z1)]); t.flat(q, c, np.stack([np.abs(q[:, 1] + 9), q[:, 2]], 1), np.array([hi, hi, lo, lo]))
    for s in (-1, 1): q = np.array([(s * x, s * y, z0), (-s * x, s * y, z0), (-s * x, s * y, z1), (0, s * y, z1 + r), (s * x, s * y, z1)]); q = q[::-1] if s < 0 and False else q; n = (0, s, 0); t.add(q, n, c, np.stack([np.abs(q[:, 0] + 9), q[:, 2]], 1), [[0, 1, 2], [0, 2, 4], [2, 3, 4]] if s > 0 else [[0, 1, 2], [0, 2, 4], [2, 3, 4]], np.array([hi, hi, lo, lo + .1, lo]))
    f, b = -y - .30, y + .12; d = .055; ex, ez = x + e, z1 - e * slope                                               # roof: two slabs of felt, boards under the edge
    for s in (-1, 1):
        q = np.array([(0, f, z1 + r + d), (s * ex, f, ez + d), (s * ex, b, ez + d), (0, b, z1 + r + d)]); t.flat(q[::s], FELT); q = q - [0, 0, d]; t.flat(q[::-s], WOOD, (0, 0), .45); t.flat(np.array([(s * ex, f, ez), (s * ex, b, ez), (s * ex, b, ez + d), (s * ex, f, ez + d)])[::s], WHITE)
        for yy, g in ((f, -1), (b, 1)): q = np.array([(0, yy, z1 + r - .12), (s * ex, yy, ez - .12), (s * ex, yy, ez + d), (0, yy, z1 + r + d)]); t.flat(q[::-s * g] if False else (q if s * g < 0 else q[::-1]), WHITE)
    for s in (-1, 1): t.box((s * x - .045, -y - .03, z0), (s * x + .045, -y + .03, z1), WHITE, None, .8)
    dw, dh = .56, 1.72; t.box((-dw - .08, -y - .035, z0), (dw + .08, -y + .02, z0 + dh + .08), WHITE, None, .75)                      # doors with a frame, half closed boards above
    for s in (-1, 1): t.box((min(s * .015, s * dw), -y - .06, z0 + .02), (max(s * .015, s * dw), -y - .03, z0 + dh), door, 2, .75)
    t.box((-.30, -y - .05, z1 + .12), (.30, -y - .01, z1 + .40), WHITE, None, .7); t.box((-.24, -y - .06, z1 + .17), (.24, -y - .045, z1 + .35), 0x345, None, .7); return t.done()


def boat(c, inside, over=False):
    """An open rowing boat, 3.9 m, planks along the hull. over = keel up."""
    t = Shape(); L, B, H = 3.9, 1.5, .56; u = np.linspace(-1, 1, 17); v = np.linspace(0, 1, 8); wide = np.where(u < 0, 1 - .34 * u ** 2, 1 - np.abs(u) ** 2.7); sheer = H + .17 * u ** 2 + .05 * u; keel = .02 + .20 * np.clip(u, 0, 1) ** 3
    def skin(off): a = v[None] * np.pi / 2; x = (B / 2 * wide[:, None] - off) * np.sin(a) ** .72; z = keel[:, None] + off + (sheer - keel - off)[:, None] * (1 - np.cos(a)) ** 1.05; return np.stack([np.maximum(x, .012), np.repeat(u[:, None] * (L / 2 - off), 8, 1), z], -1)
    for off, col, out in ((0, c, 1), (.03, inside, -1)):
        P = skin(off); girth = np.concatenate([np.zeros((17, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        for s in (-1, 1):
            k = np.arange(17 * 8).reshape(17, 8); a, b, d, e = k[:-1, :-1].ravel(), k[1:, :-1].ravel(), k[1:, 1:].ravel(), k[:-1, 1:].ravel(); F = np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, e], 1)]); Q = P.reshape(-1, 3) * [s, 1, 1]; m = n.reshape(-1, 3) * [s, 1, 1]; m = m * np.where((m * [s, 0, -1]).sum(1) * out < 0, -1, 1)[:, None]
            g = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); F = np.where(((g * m[F].sum(1)).sum(1) < 0)[:, None], F[:, ::-1], F); t.add(Q, m, col, np.stack([girth.ravel() + .07, Q[:, 1] + 4], 1), F, 1.0 if out > 0 else np.repeat((.35 + .5 * v)[None], 17, 0).ravel())
    O, I = skin(-.02)[:, -1], skin(.06)[:, -1]                                                                       # gunwale, transom, seats, keel
    for s in (-1, 1):
        for k in range(16): q = np.array([I[k], O[k], O[k + 1], I[k + 1]]) * [s, 1, 1] + [0, 0, .012]; t.flat(q if s > 0 else q[::-1], WOOD)
    x, z = B / 2 * wide[0], sheer[0]; arc = skin(0)[0]; q = np.concatenate([arc[::-1] * [-1, 1, 1], arc[1:]]); m = len(q)
    for y, n in ((-L / 2, -1), (-L / 2 + .035, 1)): p = q * [1, 0, 1] + [0, y, 0]; F = [[0, i, i + 1] for i in range(1, m - 1)]; F = np.array(F); g = np.cross(p[F[2, 1]] - p[F[2, 0]], p[F[2, 2]] - p[F[2, 0]])[1]; t.add(p, (0, n, 0), inside if n > 0 else c, (0, 0), F if g * n > 0 else F[:, ::-1], .8)
    for y in (-1.15, -.1, .95): i = np.abs(u * L / 2 - y).argmin(); x = B / 2 * wide[i] - .05; t.box((-x, y - .13, sheer[i] - .17), (x, y + .13, sheer[i] - .14), WOOD, 0, .9, under=True)
    t.box((-.02, -L / 2, -.05), (.02, L / 2 * .82, .04), c, None, .6, under=True); p, n, *rest = t.done(); lean = np.radians(-9 if over else 13); C, S_ = np.cos(lean), np.sin(lean); M = np.array([[C, 0, S_], [0, 1, 0], [-S_, 0, C]]); M = M @ np.diag([-1, 1, -1]) if over else M; p = p @ M.T; return (p - [0, 0, np.percentile(p[:, 2], 3) + .03], n @ M.T, *rest)


def groyne(s, d0):
    """Piles and planks from d0 down the beach into the sea, along the normal of the road; world coordinates."""
    side = np.sign(d0); d = np.arange(abs(d0), 34, 1.6) * side; P = R.xy(np.full(len(d), float(s)), d); keep = RELIEF.shore(P) > -13; P, d = P[keep], d[keep]; z = E.height(P); h = R.heading(np.array([float(s)]))[0]; along = np.array([np.sin(h), np.cos(h)]); out = np.array([np.cos(h), -np.sin(h)]) * side; r = np.random.default_rng(int(s)); t = Shape(); rows = []
    top = np.maximum(z + .72 - .20 * np.linspace(0, 1, len(z)), RELIEF.SEA + .38) + r.normal(0, .05, len(z))
    for i in range(len(P)): t.box((-.12, -.12, z[i] - .7), (.12, .12, top[i] + .16), OLD, 2, .85, M=lambda q, i=i: np.c_[P[i] + q[:, :1] * along + q[:, 1:2] * out, q[:, 2]])
    for i in range(len(P) - 1):
        for k in range(4):
            if r.random() < .10 and k == 3: continue
            hi = [top[j] - .02 - .235 * k for j in (i, i + 1)]; g = r.normal(0, .012, 2)
            def lay(q, i=i, hi=hi, g=g): w = q[:, 1:2]; return np.c_[P[i] * (1 - w) + P[i + 1] * w + q[:, :1] * along, hi[0] + (hi[1] - hi[0]) * w[:, 0] + q[:, 2] + np.where(w[:, 0] > .5, g[1], g[0])]
            t.box((.12, -.06, -.215), (.185, 1.06, 0), OLD, 1, .8, M=lay, under=True)
        for w in (0, .33, .67): q = P[i] * (1 - w) + P[i + 1] * w; rows.append((*q, .20, top[i], T["log"]))
    return t.done(), rows


def builder():
    """The module that makes the rest: the quarry of Dorset, or tunnel and water of Norway."""
    import importlib; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "norway")); return importlib.import_module(YARD)


def places():
    """(shape, turn, foot in the world, name) of everything that stands firm, and the cylinders that the car hits."""
    out, rows = [], []; r = np.random.default_rng(4); paint = N.get("PAINT", []); last = -1
    for a, n, d, step in N.get("HUTS", []):
        s = a + np.arange(n) * step + r.normal(0, .08, n); q = d + r.normal(0, .12, n); P = R.xy(s, q); z = E.height(P); h = R.heading(s) + np.sign(d) * np.pi / 2 + r.normal(0, .02, n)          # the back of the hut looks away from the road
        for i in range(n):
            k = int(r.integers(len(paint))); k = (k + 1) % len(paint) if k == last else k; last = k; c, door = paint[k]; f = np.array([np.sin(h[i]), np.cos(h[i])]); g = np.array([f[1], -f[0]]); out.append((hut(c, door), h[i], (*P[i], z[i]), "hut"))
            for x, y in ((-.62, -.95), (.62, -.95), (-.62, .8), (.62, .8), (0, 0)): rows.append((*(P[i] + g * x + f * y), .48, z[i] + 2.6, T["log"]))
    for s, d, turn, c, inside, over in N.get("BOATS", []):
        P = R.xy(np.array([float(s)]), np.array([float(d)]))[0]; z = E.height(P[None])[0]; h = R.heading(np.array([float(s)]))[0] + np.radians(turn); f = np.array([np.sin(h), np.cos(h)]); out.append((boat(c, inside, over), h, (*P, z - .03), "boat"))
        for y, w in ((-1.45, .45), (-.7, .62), (.1, .66), (.9, .52), (1.6, .25)): rows.append((*(P + f * y), w, z + .55, T["log"]))
    for s, d in N.get("GROYNES", []): q, w = groyne(s, d); out.append((q, None, (0, 0, 0), "groyne")); rows += w
    if YARD: q, w = builder().places(); out += q; rows += w
    return out, rows


def flags():
    """Canes with a small flag on both sides of the course: they give way."""
    if not N.get("FLAGS"): z = np.zeros(0); return z, z, np.zeros((0, 2)), z, z, z.astype(int)
    s = np.concatenate([np.arange(a, b + 1, step) for a, b, step in N["FLAGS"]]).astype(float); s = np.repeat(s, 2); side = np.tile([-1.0, 1.0], len(s) // 2); r = np.random.default_rng(12); s += r.normal(0, .5, len(s)); d = side * (N["FLAG_D"] + r.normal(0, .15, len(s))); P = R.xy(s, d); return s, d, P, E.height(P), r.uniform(1.25, 1.45, len(s)), np.where(side < 0, RED, WHITE)


def wall():
    """The foot of the cliff as a row of cylinders where a car could come to it."""
    if YARD: return builder().wall()
    s = np.arange(2, R.L, 1.9); d = np.arange(5.5, 27, .5); a, b = np.meshgrid(s, d, indexing="ij"); out = []
    for side in (-1, 1):
        P = R.xy(a.ravel(), side * b.ravel()); _, _, f, _, hard = RELIEF.strand(P, RELIEF.shore(P), b.ravel()); hit = ((f > .7) & (hard > .6)).reshape(a.shape); k = np.nonzero(hit.any(1))[0]; q = b[k, hit[k].argmax(1)] + 1.5
        if len(k): p = R.xy(s[k], side * q); out += [(*x, 1.5, y + 3, T["boulder"]) for x, y in zip(p, E.height(p))]
    return out


def solids():
    _, rows = places(); s, d, P, z, h, _ = flags(); w = wall(); print("beside the road:", len(rows), "cylinders of firm things,", len(s), "flags,", len(w), "at the foot of the cliff"); return rows + [(p[0], p[1], .014, a + b, T["pole"]) for p, a, b in zip(P, z, h)] + w


def placed(q, turn, foot):
    p, n, *rest = q
    if turn is None: return p, n, *rest
    c, s = np.cos(turn), np.sin(turn); M = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]); return p @ M.T + foot, n @ M.T, *rest


def triangles():
    """All of it in the world, for the shadows: (n, 9)."""
    tri = [(lambda p, f: p[f].reshape(-1, 9))(*(lambda q: (q[0], q[4]))(placed(q, turn, foot))) for q, turn, foot, _ in places()[0]]; s, d, P, z, h, _ = flags()
    for p, a, b in zip(P, z, h): x = np.array([p[0], p[1], a]); tri.append(np.array([[*x, *(x + [.012, .012, b]), *(x + [-.012, -.012, b])], [*x, *(x + [-.012, -.012, b]), *(x + [.012, .012, b])]]))
    tri = np.concatenate(tri); mid = tri.reshape(-1, 3, 3).mean(1); return tri[E.height(mid[:, :2]) < mid[:, 2] + .05].astype(np.float32)             # what is stuck in the ground throws no shadow on it


def mesh():
    """Puts everything into the props.pack that move.py has just written."""
    from scipy.spatial import cKDTree
    m, A = read_pack(os.path.join(BUILD, "props.pack")); _, TR = read_pack(os.path.join(BUILD, "track.pack")); so = TR["solids"].astype(float); VB, WH, IB, pieces = [A["vb"]], [A["wh"]], [A["ib"]], [A["pieces"]]; base, first, count = len(A["vb"]), len(A["ib"]), len(A["pieces"]); kinds = m["pieceTypes"].index("pole")
    def put(name, p, n, c, uv, f, ao, piece=None, stick=None, kind="opaque", tangent=None):
        nonlocal base, first
        s, d = E.sd(p[:, :2]); lo = p.min(0) - .06; size = p.max(0) + .06 - lo; vb = np.zeros((len(p), 20), np.uint8); u = vb.view("<u2").reshape(-1, 10); u[:, :3] = np.round((p - lo) / size * 65535); u[:, 3] = np.round(np.clip(ao, 0, 1) * 63) if piece is None else (np.asarray(piece) + 1) << 6
        t = np.cross(n, np.where(np.abs(n[:, 2:]) > .9, [[1.0, 0, 0]], [[0, 0, 1.0]])); vb.view("<i2").reshape(-1, 10)[:, 4:6] = snorm(oct_encode(n), 16); b = vb.view("i1").reshape(-1, 20); b[:, 12:14] = snorm(oct_encode(t), 8); b[:, 14] = 127; b[:, 15] = 0 if stick is None else round(stick * 2000); u[:, 8:] = np.round(np.clip(uv / 16, 0, 1) * 65535)
        wh = np.zeros((len(p), 4), np.int16); wh[:, 0] = np.round(np.clip(s, 0, R.L) * 20).astype(np.int32).astype(np.int16); wh[:, 1] = np.round(np.clip(d, -160, 160) * 200); wh[:, 2] = np.round(np.clip(p[:, 2] - E.height(p[:, :2]), 0, 40) * 100); wh[:, 3] = 2048 + c; VB.append(vb); WH.append(wh); i = (f + base).astype(np.uint32).ravel(); IB.append(i)
        draws = [dict(kind=kind, lod=l, first=first, count=len(i)) for l in (0, 1)]; base += len(p); first += len(i); m["nodes"].append(dict(name=name, parent=None, lo=lo.round(5).tolist(), size=size.round(5).tolist(), draws=draws)); return len(i) // 3
    def join(parts): at = np.cumsum([0] + [len(q[0]) for q in parts[:-1]]); return [np.concatenate([q[k] + (o if k == 4 else 0) for q, o in zip(parts, at)]) for k in range(len(parts[0]))]
    todo = places()[0]; groups = {}; tris = 0
    for q, turn, foot, name in todo: w = placed(q, turn, foot); groups.setdefault((name, int(E.sd(w[0][:1, :2])[0][0] // 25)), []).append(w)
    for (name, b), parts in groups.items(): tris += put(f"{name} {b * 25}", *join(parts))
    s, d, P, z, h, col = flags(); tree = cKDTree(so[:, :2]); rows = []; sticks, cloth = {}, {}
    for i in range(len(s)):
        r, at = tree.query(P[i]); assert r < .02; foot = np.array([*P[i], z[i]]); a = R.heading(s[i:i + 1])[0]; f = np.array([np.sin(a), np.cos(a), 0]); w = np.array([f[1], -f[0], 0]); no = count + i; rows.append([*foot, at, kinds, .012, 0, 0, h[i], *w]); up = np.array([0, 0, h[i]])
        k = np.arange(6) * np.pi / 3; n = np.concatenate([np.cos(k)[:, None] * f + np.sin(k)[:, None] * w] * 2); p = np.concatenate([np.repeat([foot - [0, 0, .1]], 6, 0), np.repeat([foot + up], 6, 0)]); j = np.arange(6); e = (j + 1) % 6; F = np.concatenate([np.stack([j, e, e + 6], 1), np.stack([j, e + 6, j + 6], 1)]); g = np.cross(n[F[0, 1]] - n[F[0, 0]], up); F = F if g @ (n[F[0, 0]] + n[F[0, 1]]) > 0 else F[:, ::-1]
        b = int(s[i] // 50); sticks.setdefault(b, []).append((p, n, np.full(12, CANE), np.zeros((12, 2)), F, np.ones(12), np.full(12, no)))
        o = np.sign(d[i]) * w * .36 + f * .05; q = np.array([foot + up, foot + up - [0, 0, .24], foot + up - [0, 0, .15] + o]); c = Shape(); c.flat(q, col[i]); c.flat(q[::-1], col[i]); c = c.done(); cloth.setdefault(b, []).append((*c, np.full(6, no)))
    for b, v in sticks.items(): q = join(v); tris += put(f"canes {b * 50}", *q[:6], piece=q[6], stick=.011, kind="thin")
    for b, v in cloth.items(): q = join(v); tris += put(f"flags {b * 50}", *q[:6], piece=q[6])
    pieces.append(np.array(rows, np.float32).reshape(-1, A["pieces"].shape[1])); assert count + len(rows) < 1024; publish("props.pack", m, dict(vb=np.concatenate(VB), wh=np.concatenate(WH), ib=np.concatenate(IB), pieces=np.concatenate(pieces)), dict(vb="vertex", wh="vertex", ib="index", pieces="vertex")); print("on the beach:", tris, "triangles,", len(m["nodes"]), "nodes in all")
