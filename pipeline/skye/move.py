"""Signs, posts, fences, tape and the small stones on the tarmac of a road of Skye. They are those of Trollvei: every thing is taken from its place (s, d) there and put to a place on the new road, on a long road more than once. No Blender, no pictures of the film needed.

    FILM_ROAD=<film project> FILM_DIR=<BUILD_DIR>/film ... python move.py furniture     before make_track.py:   BUILD_DIR/stage/furniture.npy (solids.py puts it into track.pack) and litter.npz (make_scatter.py)
    ... python move.py props                                                            after make_track.py:    props.pack

BUILD_DIR/old/props.pack and scatter.pack are the packs of the game, opened with lib/unsqueeze.mjs."""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "stage")]; sys.dont_write_bytecode = True
import numpy as np
from film import BUILD, GAME, R, oct_encode, publish, read_pack, snorm
from ground import Ground
_s = importlib.util.spec_from_file_location("route_old", os.path.join(os.environ["FILM_ROAD"], "assets", "route.py")); R0 = importlib.util.module_from_spec(_s); _s.loader.exec_module(R0)
OLD = os.path.join(os.path.dirname(BUILD), "old"); L, L0 = float(R.L), 1604.0; PLANS = R._N.PLAN; assert PLANS[0][0] == 0


def stage_of(X, Y, P):
    """(s, d) of world points on a road given by its two lines."""
    from scipy.spatial import cKDTree
    i = cKDTree(np.stack([X, Y], 1)).query(P)[1]; Q = R0 if X is R0.X else R; h = Q.HEAD[i]; v = P - np.stack([X[i], Y[i]], 1); return Q.S[i] + (v * np.stack([np.sin(h), np.cos(h)], 1)).sum(1), (v * np.stack([np.cos(h), -np.sin(h)], 1)).sum(1)


class Things:
    """The pieces of props.pack with their old places, their new ones and the turn between them. more, plan: a line of PLAN; what belongs to the race comes with the first one."""
    def __init__(t, more, plan):
        t.meta, t.A = read_pack(os.path.join(OLD, "props.pack")); t.p = t.A["pieces"].astype(float); t.type = [t.meta["pieceTypes"][int(k)] for k in t.p[:, 4]]; beyond = (t.p[:, 1] < 0) | ((t.p[:, :2] - [R0.X[-1], R0.Y[-1]]) @ [np.sin(R0.HEAD[-1]), np.cos(R0.HEAD[-1])] > 0)
        t.s, t.d = stage_of(R0.X, R0.Y, t.p[:, :2]); t.race = (t.p[:, 3] >= 10104) & (t.p[:, 3] < 10121); t.s2, t.d2 = t.s + np.where(t.race, (L - L0) * (t.s > 800), more), t.d.copy(); keep = ~beyond & ~t.race & np.isin(t.type, ("post", "fence")); keep &= getattr(R._N, "POSTS", True); keep |= t.race & (more == 0)
        for kind, a, b, to, d in plan:
            k = (np.array(t.type) == kind) & (t.s >= a) & (t.s <= b) & ~t.race & ~beyond; assert k.any(), (kind, a); t.s2[k] += to - more - (a if kind == "tape" else (a + b) / 2); keep |= k
            if d is not None: m = np.abs(t.d[k]).mean(); t.d2[k] = np.sign(d) * (np.abs(t.d[k]) - m) + d
        t.keep = keep; t.g = Ground(); t.foot = np.c_[R.xy(t.s2, t.d2), R._i(t.s2, R.Z) + t.g.top(t.s2, t.d2)]; t.turn = R.heading(t.s2) - R0._i(t.s, R0.HEAD)
        for i in np.nonzero(keep)[0]:                                                                         # nothing beside the board of a corner or a sign: posts give way
            if t.type[i] == "post" and any(keep[j] and t.type[j] in ("board", "sign") and abs(t.s2[j] - t.s2[i]) < 3 and t.d2[j] * t.d2[i] > 0 for j in range(len(keep))): keep[i] = False


def turned(v, a):
    """Vectors (n, 2 or 3) turned clockwise by a (n,)."""
    c, s = np.cos(a), np.sin(a); o = np.array(v, float); o[..., 0], o[..., 1] = v[..., 0] * c + v[..., 1] * s, -v[..., 0] * s + v[..., 1] * c; return o


def furniture():
    sys.path.insert(0, os.path.join(GAME, "pipeline", "stage")); _, T = read_pack(os.path.join(GAME, "public/assets/stage/track.pack")); old = T["solids"].astype(float); rows, kinds = [], []
    for t in (Things(*p) for p in PLANS):
        for i in np.nonzero(t.keep & ~t.race)[0]: kinds.append(t.type[i]); q = old[int(t.p[i, 3])]; rows.append([t.foot[i, 0], t.foot[i, 1], q[2], t.foot[i, 2] + q[3] - t.p[i, 2], q[4]])
    if hasattr(R._N, "THINGS"): rows += things().solids()
    np.save(os.path.join(BUILD, "furniture.npy"), np.array(rows)); print("furniture", {k: kinds.count(k) for k in sorted(set(kinds))})
    # ---- what lies on the tarmac
    m, A = read_pack(os.path.join(OLD, "scatter.pack")); W, sd = A["inst"].reshape(-1, 16).copy().view("<u4").reshape(-1, 4), A["sd"].reshape(-1, 2); r = np.random.default_rng(8); out = {"classes": []}; share = dict(litter_leaf=.10, litter_twig=.35, litter_spray=0) | getattr(R._N, "LITTER", {})
    for c in m["classes"]:
        if c["name"] not in m["litter"] or share.get(c["name"], 1) == 0: continue
        a, b = c["cell"][-m["firstCell"]], c["cell"][-m["firstCell"] + 161]; n = c["name"]; u = c["tilt"]; parts = []; out["classes"].append(n); out[n + "|variants"] = np.array([m["variants"][v] for v in c["variants"]]); out[n + "|tilt"] = u
        for more, _ in PLANS:
            w = W[a:b]; s, d = sd[a:b, 0] / 20.0, sd[a:b, 1] / 200.0; k = r.random(len(w)) < share.get(n, 1); w, s, d = w[k], np.clip(s[k], 0, L0), d[k]; P = w[:, :3].copy().view("<f4").astype(float)
            s0, d0 = stage_of(R0.X, R0.Y, P[:, :2]); z = P[:, 2] - R0._i(s0, R0.Z) - R0.surface(s0, d0)["z"] - R0.verge(s0, d0); q = w[:, 3]; h0 = R0._i(s0, R0.HEAD); s0 = s0 + more
            parts.append(dict(p=np.c_[R.xy(s0, d0), R._i(s0, R.Z) + R.surface(s0, d0)["z"] + R.verge(s0, d0) + np.clip(z, -.05, .05)], scale=(q >> 8 & 255) / 100.0, pick=np.searchsorted(c["variants"], q >> 24).astype(int), s=s0, d=d0,
                              rot=np.stack([((q >> 16 & 15).astype(float) - 8) * u, ((q >> 20 & 15).astype(float) - 8) * u, (q & 255) / 256 * 2 * np.pi - (R.heading(s0) - h0)], 1)))
        for k in parts[0]: out[n + "|" + k] = np.concatenate([q[k] for q in parts])
        print(n, len(out[n + "|s"]))
    np.savez(os.path.join(BUILD, "litter.npz"), **out)


def props():
    from scipy.spatial import cKDTree
    m, T = read_pack(os.path.join(os.environ["STAGE_OUT"], "track.pack")); so = T["solids"].astype(float); trees = {q: cKDTree(so[so[:, 4] == q][:, :2]) for q in set(so[:, 4])}; trees = {q: (v, np.nonzero(so[:, 4] == q)[0]) for q, v in trees.items()}; parts = []; before = 0
    for more, plan in PLANS: parts.append(copy(so, trees, Things(more, plan), more, before)); before += len(parts[-1]["pieces"])
    n = len(parts[0]["N"]); vb, wh, N, s, ok, pieces = (np.concatenate([p[k] for p in parts]) for k in ("vb", "wh", "N", "s", "ok", "pieces")); ib = parts[0]["ib"]; t = Things(*PLANS[0]); assert len(np.unique(pieces[:, 3])) == len(pieces) < 1024
    # ---- nodes again: 50 m of the new road each, the same kinds and levels
    groups = {}
    for home in t.meta["nodes"]:
        for q in home["draws"]:
            f = ib[q["first"]:q["first"] + q["count"]].reshape(-1, 3).astype(np.int64); f = np.concatenate([f + n * k for k in range(len(parts))]); f = f[ok[f].all(1)]
            for b in np.unique(cell := (np.clip(s[f].mean(1), 0, L - 1) // 50).astype(int)): groups.setdefault((int(b), q["kind"], q["lod"]), []).append(f[cell == b])
    nodes, VB, WH, IB, first, base = [], [], [], [], 0, 0
    for b in sorted({g[0] for g in groups}):
        use = np.unique(np.concatenate([f.ravel() for g, e in groups.items() if g[0] == b for f in e])); re = np.empty(len(vb), np.int64); re[use] = np.arange(len(use)) + base; lo = N[use].min(0) - .06; sz = N[use].max(0) + .06 - lo; v = vb[use].copy(); v.view("<u2").reshape(-1, 10)[:, :3] = np.round((N[use] - lo) / sz * 65535); VB.append(v); WH.append(wh[use]); base += len(use); draws = []
        for kind in ("opaque", "thin", "tape", "wire"):
            for l in (0, 1):
                e = groups.get((b, kind, l))
                if e: f = re[np.concatenate(e)].astype(np.uint32).ravel(); IB.append(f); draws.append(dict(kind=kind, lod=l, first=first, count=len(f))); first += len(f)
        nodes.append(dict(name=f"s{b * 50:04d}", parent=None, lo=lo.round(5).tolist(), size=sz.round(5).tolist(), draws=draws))
    meta = dict(t.meta, nodes=nodes); meta.pop("triangles", None); publish("props.pack", meta, dict(vb=np.concatenate(VB), wh=np.concatenate(WH), ib=np.concatenate(IB), pieces=pieces), dict(vb="vertex", wh="vertex", ib="index", pieces="vertex")); print(len(nodes), "nodes", base, "points", len(pieces), "pieces")

    if hasattr(R._N, "THINGS"): things().mesh()


def things():
    """What else stands beside a road in Dorset."""
    sys.path.append(os.path.join(HERE, "..", "dorset")); import things as q; return q


def copy(so, trees, t, more, before):
    """All points at their new places for one line of PLAN: N, s; ok = the point is used; its pieces, whose numbers follow after `before` others."""
    from scipy.spatial import cKDTree
    A = t.A; vb = A["vb"].copy(); wh = A["wh"].copy(); ib = A["ib"]; half = vb.view("<u2").reshape(-1, 10); nrm = vb.view("<i2").reshape(-1, 10); tan = vb.view("i1").reshape(-1, 20); P = np.empty((len(vb), 3)); node = np.full(len(vb), -1)
    for i, n in enumerate(t.meta["nodes"]):
        for q in n["draws"]: node[ib[q["first"]:q["first"] + q["count"]]] = i
    lo, size = (np.array([n[k] for n in t.meta["nodes"]], float) for k in ("lo", "size")); P = lo[node] + half[:, :3] / 65535 * size[node]; k = (half[:, 3] >> 6).astype(int); w = (half[:, 3] & 63) / 63.0
    # firm things: only the heads of the culverts stay
    import side_plan as PL
    s, d = stage_of(R0.X, R0.Y, P[:, :2]); cul = np.array([(a - more, b * PL.HEAD) for a, b in PL.CULVERTS if 0 <= a - more < L0], float); firm = k == 0
    if not len(cul): cul = np.array([[-1e4, 9.0]])                                                             # no pipe under this road
    near = cKDTree(cul * [1, .5]).query(np.c_[s, d * .5])[1]; ok = np.where(firm, (np.abs(s - cul[near, 0]) < 2.2) & (np.abs(d - cul[near, 1]) < 2.6) & (P[:, 1] > 0), False)
    ref = lambda Q, a, q: Q._i(a, Q.Z) + Q.surface(a, q)["z"] + Q.verge(a, q); q3 = np.sign(cul[:, 1]) * 3.15; f0 = np.c_[R0.xy(cul[:, 0], cul[:, 1]), ref(R0, cul[:, 0], q3)]; c1 = cul[:, 0] + more; f1 = np.c_[R.xy(c1, cul[:, 1]), ref(R, c1, q3)]; ct = R.heading(c1) - R0._i(cul[:, 0], R0.HEAD)
    N = np.empty_like(P); N[firm] = f1[near[firm]] + turned(P[firm] - f0[near[firm]], ct[near[firm]]); a = np.where(firm, ct[near], 0.0); i = np.maximum(k - 1, 0); j = np.minimum(i + 1, len(t.p) - 1); two = ~firm & np.isin(np.array(t.type)[i], ("tape", "fence")) & (w > 0); ok |= ~firm & t.keep[i] & (~two | (t.keep[j] & (np.hypot(*(t.foot[i, :2] - t.foot[j, :2]).T) < 9)))
    A1, A2 = (t.foot[x] + turned(P - t.p[x, :3], t.turn[x]) for x in (i, j)); g = np.where(two, w, 0)[:, None]; N[~firm] = (A1 * (1 - g) + A2 * g)[~firm]; a = np.where(firm, a, t.turn[i] * (1 - g[:, 0]) + t.turn[j] * g[:, 0])
    un = lambda e: (lambda v: v / np.linalg.norm(v, axis=1, keepdims=True))((lambda e: (lambda z: np.c_[np.where(z[:, None] < 0, (1 - np.abs(e[:, ::-1])) * np.where(e >= 0, 1, -1), e), z])(1 - np.abs(e).sum(1)))(e)); nrm[:, 4:6] = snorm(oct_encode(turned(un(nrm[:, 4:6] / 32767.0), a)), 16); tan[:, 12:14] = snorm(oct_encode(turned(un(np.clip(tan[:, 12:14] / 127.0, -1, 1)), a)), 8)
    # ---- pieces: only those that stay, their numbers in the new list of solids. Tape and wires look at the next row, so the order stays
    row = (before + np.cumsum(t.keep)) * t.keep; pieces = []
    for x in np.nonzero(t.keep)[0]: tree, those = trees[t.p[x, 4]]; r, at = tree.query(t.foot[x, :2]); assert r < .02, (t.type[x], t.s2[x], r); pieces.append([*t.foot[x], those[at], t.p[x, 4], t.p[x, 5], *turned(t.p[x:x + 1, 6:9], t.turn[x:x + 1])[0], *turned(t.p[x:x + 1, 9:12], t.turn[x:x + 1])[0]])
    pieces = np.array(pieces, np.float32); half[:, 3] = np.where(firm, half[:, 3], row[i] << 6 | half[:, 3] & 63); s, d = stage_of(R.X, R.Y, N[:, :2]); wh[:, 0] = np.round(np.clip(s, 0, L) * 20).astype(np.int32).astype(np.int16); wh[:, 1] = np.round(np.clip(d, -160, 160) * 200)
    return dict(vb=vb, wh=wh, ib=ib, N=N, s=s, ok=ok, pieces=pieces)


if __name__ == "__main__": dict(furniture=furniture, props=props)[sys.argv[1]]()
