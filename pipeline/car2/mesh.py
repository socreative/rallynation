"""Step 6 of the second car: exterior.pack and hurt.pack (formats: docs/ASSETS.md, docs/damage.md).

    python3 pipeline/car2/mesh.py work_folder out_folder           shape.npz, uv.npz, scales.json and public/assets/car/hurt.pack, whose walls of the cabin stay as they are: the driver sits in the cabin of the first car"""
import json, os, subprocess, sys
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../.."); sys.path.insert(0, os.path.join(HERE, "../lib")); import pack as PK
WORK, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); s = np.load(f"{WORK}/shape.npz"); uv = np.load(f"{WORK}/uv.npz")["uv"].astype(float); P, N, T, node, kind, part, mat, seat, nm = (s[k] for k in ("P", "N", "T", "node", "kind", "part", "mat", "seat", "name")); names = [str(n) for n in s["names"]]
NODES = ["body", "wheel_fl", "wheel_fr", "hub_fl", "hub_fr", "hub_rl", "hub_rr", "flap_fl", "flap_fr", "flap_rl", "flap_rr"]; KINDS = ["opaque", "mirror", "lamp", "glass"]; unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-20)
AT = dict(fl=(-.78, 1.23, .325), fr=(.78, 1.23, .325), rl=(-.78, -1.23, .325), rr=(.78, -1.23, .325))
# ---------------------------------------------------------------- vertices: a corner is shared when place, normal, uv, node, kind and part agree
c = T.reshape(-1); q = uv.reshape(-1, 2); label = (node * 4096 + kind * 1024 + part * 32 + 0)[:, None].repeat(3, 1).reshape(-1) * 64 + nm[:, None].repeat(3, 1).reshape(-1); key = np.c_[np.round(P[c] * 2e4), np.round(N[c] * 120), np.round(q * 32768), label].astype(np.int64)
_, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); I = inv.ravel().reshape(-1, 3); VP, VN, VU, VL = P[c][first], unit(N[c][first]), q[first], label[first]; ok = (I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2]); keep = np.nonzero(ok)[0]; I = I[keep]; node, kind, part, mat, seat, nm = (a[keep] for a in (node, kind, part, mat, seat, nm))
e1, e2 = VP[I[:, 1]] - VP[I[:, 0]], VP[I[:, 2]] - VP[I[:, 0]]; a, b = VU[I[:, 1]] - VU[I[:, 0]], VU[I[:, 2]] - VU[I[:, 0]]; det = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; sg = np.sign(det)[:, None]; tu, tv = unit((e1 * b[:, 1:] - e2 * a[:, 1:]) * sg), unit((e2 * a[:, :1] - e1 * b[:, :1]) * sg); A, B = np.zeros_like(VP), np.zeros_like(VP)
for k in range(3): np.add.at(A, I[:, k], tu); np.add.at(B, I[:, k], tv)
A -= VN * (A * VN).sum(1, keepdims=True); alt = np.cross(VN, np.where(abs(VN[:, 2:]) < .9, (0, 0, 1), (1, 0, 0))); A = unit(np.where(np.linalg.norm(A, axis=1, keepdims=True) > 1e-6, A, alt)); HAND = np.where((np.cross(VN, A) * B).sum(1) >= 0, 1, -1); print("vertices", len(VP), "triangles", len(I))


# ---------------------------------------------------------------- fewer triangles
def simplify(jobs):
    """jobs: (triangles, share to keep, error in m)"""
    ib = np.concatenate([t.reshape(-1) for t, *_ in jobs]).astype("<u4"); at = 0; J = []
    for t, r, e in jobs: J.append(dict(first=at, count=t.size, ratio=r, error=e, prune=r < .4)); at += t.size
    VP.astype("<f4").tofile(f"{WORK}/simp_pos.bin"); np.c_[VN, VU].astype("<f4").tofile(f"{WORK}/simp_att.bin"); ib.tofile(f"{WORK}/simp_ib.bin"); json.dump(dict(jobs=J), open(f"{WORK}/simp.json", "w")); subprocess.run(["node", f"{HERE}/simplify.mjs", WORK], check=True)
    o = np.fromfile(f"{WORK}/simp_out.bin", "<u4").astype(np.int64).reshape(-1, 3); n = np.cumsum([0] + json.load(open(f"{WORK}/simp_out.json"))) // 3; [os.remove(f"{WORK}/{f}") for f in ("simp_pos.bin", "simp_att.bin", "simp_ib.bin", "simp_out.bin", "simp.json", "simp_out.json")]; return [o[n[i]:n[i + 1]] for i in range(len(jobs))]
near, far = [], []                                                              # [node, kind, name, seat, part, triangles]
own = "meta" in s; what = np.c_[node, kind, nm, part, seat, (mat == 1) & (not own), s["t_inside"][mat] > 0 if own else np.isin(mat, (4, 13, 15, 16, 18, 19, 22, 25))].astype(int)   # own: a car of pipeline/cars, which brings its tables and its places
for g in np.unique(what, axis=0):
    k = (what == g).all(1); near.append([*g[:3], g[4], g[3], I[k], g[5], g[6]])
print("groups", len(near)); r = simplify([(g[5], .42 if g[6] else 1.0, .0012 if g[6] else 0) for g in near] + [(g[5], 1.0 if g[1] == 3 else .30 if g[6] else .22 if g[7] else .45, .010 if g[6] else .02 if g[7] else .006) for g in near])
for g, t in zip(near, r): far.append([*g[:5], None, g[6], g[7]]); g[5] = t if g[6] else g[5]
for g, t in zip(far, r[len(near):]): g[5] = t


def morton(c):
    c = c - c.min(0); q = (c / max(c.max(), 1e-9) * 1023).astype(np.uint64); o = np.zeros(len(c), np.uint64)
    for b in range(10):
        for a in range(3): o |= ((q[:, a] >> np.uint64(b)) & np.uint64(1)) << np.uint64(3 * b + a)
    return np.argsort(o, kind="stable")
def title(nd, kd, n, st, lod): b = NODES[nd] if names[n] == "rest" else names[n]; return b + ("_far" if lod else "" if st or names[n] != "rest" else "_rest")
nodes, IB, at, hurt = {}, [], 0, []; TINT = [.86, .93, .9]
for lod, groups in enumerate((near, far)):
    byname = {}
    for g in groups: byname.setdefault((g[0], g[1], title(g[0], g[1], g[2], g[3], lod)), []).append(g)
    for (nd, kd, name), gs in sorted(byname.items(), key=lambda q: (q[0][0], q[0][1], "stickers" in q[0][2], q[0][2])):
        t = np.concatenate([g[5] for g in gs])
        if not len(t): continue
        d = dict(kind=KINDS[kd], first=at * 3, count=len(t) * 3, hero=int(bool(gs[0][3]) and not lod), lod=lod, name=name)
        if kd == 2: w = name.replace("_far", ""); d.update(light=w, strength=1)
        if kd == 3: d["tint"] = [1, 1, 1] if "stickers" in name else TINT
        nodes.setdefault(NODES[nd], []).append(d); IB.append(t[morton(VP[t].mean(1))]); at += len(t)
        if nd == 0: hurt.append((name, [(int(p), np.concatenate([g[5] for g in gs if (g[4], g[7]) == (p, w)]), bool(w)) for p, w in sorted({(g[4], g[7]) for g in gs})]))
IB = np.concatenate(IB); used = np.unique(IB); vn = VL[used] // 64 // 4096; o = np.lexsort((used, vn)); used, vn = used[o], vn[o]; new = np.full(len(VP), -1); new[used] = np.arange(len(used)); IB = new[IB]; VP, VN, VU, A, HAND = (a[used] for a in (VP, VN, VU, A, HAND)); hurt = [(n, [(p, new[t], w) for p, t, w in ps]) for n, ps in hurt]
pos = np.zeros((len(VP), 4), np.uint16); out = []; rnd = lambda a: [round(float(x), 6) for x in a]
for n in NODES:
    k = vn == NODES.index(n); lo, hi = VP[k].min(0) - .001, VP[k].max(0) + .001; pos[k, :3] = PK.unorm((VP[k] - lo) / (hi - lo), 16); piv = AT[n[-2:]] if n[:3] in ("whe", "hub") else (0, float(VP[k][:, 1].mean()), float(VP[k][:, 2].max())) if n[:4] == "flap" else (0, 0, 0); e = dict(name=n, parent=None, lo=rnd(lo), size=rnd(hi - lo), pivot=rnd(piv), axes=[[1, 0, 0], [0, 1, 0], [0, 0, 1]], draws=nodes[n]); out.append(e)
    if n.startswith("wheel_"): out.append(dict(e, name=n.replace("_f", "_r"), lo=rnd(lo - [0, 2.46, 0]), pivot=rnd(AT["r" + n[-1]]), draws=[dict(d, name=d["name"].replace("_f" + n[-1], "_r" + n[-1])) for d in nodes[n]]))
vb = np.zeros((len(VP), 20), np.uint8); vb[:, :8] = pos.view(np.uint8).reshape(-1, 8); vb[:, 8:12] = PK.snorm(PK.oct_encode(VN), 16).view(np.uint8).reshape(-1, 4); vb[:, 12:14] = PK.snorm(PK.oct_encode(A), 8).view(np.uint8).reshape(-1, 2); vb[:, 14] = (HAND * 127).astype(np.int8).view(np.uint8); vb[:, 16:] = PK.unorm(VU, 16).view(np.uint8).reshape(-1, 4)
drawn = [sum(d["count"] // 3 for n in out for d in n["draws"] if d["lod"] == l) for l in (0, 1)]
meta = dict(set="exterior", nodes=out, triangles=dict(lod0=drawn[0], lod1=drawn[1]), atlas=4096, **json.load(open(f"{WORK}/scales.json")), emitScale=1, wheelRadius=.325, **(json.loads(str(s["meta"])) if own else dict(ownCabin=dict(driver=[.045, .0, -.075], exhaust=[.53, -2.05, .345], sink=.135), source="Ozutsu Ronin Rallyecar by Swiss_Fox, CC BY 4.0, https://sketchfab.com/3d-models/ozutsu-ronin-rallyecar-582cbda0558d47c19695d0bfeafb96dd, changed by pipeline/car2")))
PK.write_pack(f"{WORK}/exterior.pack", meta, dict(vb=vb, ib=IB.reshape(-1).astype(np.uint32)), dict(vb="vertex", ib="index")); print("exterior: vertices", len(vb), "drawn triangles", drawn)
# ---------------------------------------------------------------- damage: long edges are cut so that dents have something to bend; both sides of a seam are cut alike because only the length decides
V = [VP[vn == 0]]; assert (np.nonzero(vn == 0)[0] == np.arange(len(V[0]))).all(); base = len(VP) + 1; pts = np.vstack([VP, VP[:1]]); vpart = np.zeros(base, np.uint8); mids, D, H, at = [], [], [], 0
cuts = {}
def cut(t, L, rounds=5):
    global pts, vpart
    for _ in range(rounds):
        e = np.stack([t, np.roll(t, -1, 1)], 2); l = np.linalg.norm(pts[e[..., 0]] - pts[e[..., 1]], axis=2); m = np.round(l, 4) > L
        if not m.any(): break
        k = np.sort(e[m], 1); u = np.unique(k, axis=0); fresh = [tuple(x) for x in u.tolist() if tuple(x) not in cuts]; n0 = len(pts)
        for i, x in enumerate(fresh): cuts[x] = n0 + i
        if fresh: f = np.array(fresh); mids.append(f); pts = np.vstack([pts, (pts[f[:, 0]] + pts[f[:, 1]]) / 2]); vpart = np.append(vpart, vpart[f[:, 0]])
        M = np.full(t.shape, -1); M[m] = [cuts[tuple(x)] for x in k.tolist()]; n = m.sum(1); o = [t[n == 0]]
        for w in range(3):                                                      # one edge cut, two, all three
            i = (n == 1) & m[:, w]; a, b, c, x = t[i, w], t[i, (w + 1) % 3], t[i, (w + 2) % 3], M[i, w]; o += [np.c_[a, x, c], np.c_[x, b, c]]
            i = (n == 2) & ~m[:, w]; a, b, c = t[i, w], t[i, (w + 1) % 3], t[i, (w + 2) % 3]; x, y = M[i, (w + 1) % 3], M[i, (w + 2) % 3]; o += [np.c_[a, b, x], np.c_[a, x, y], np.c_[x, c, y]]
        i = n == 3; a, b, c = t[i].T; x, y, z = M[i].T; o += [np.c_[a, x, z], np.c_[x, b, y], np.c_[z, y, c], np.c_[x, y, z]]; t = np.concatenate(o)
    return t
for n, ps in hurt:
    for p, t, _ in ps: vpart[np.unique(t)] = p
for n, ps in hurt:
    start = at; q = []; faraway = n.endswith("_far")
    for p, t, inside in ps:
        t = cut(t, .25 if inside else .14 if faraway else .06 if n.startswith("glass") else .08); q.append([p, at, len(t) * 3]); H.append(t[morton(pts[t].mean(1))]); at += t.size
    D.append(dict(name=n, first=start, count=at - start, parts=q))
mids = np.concatenate(mids); print("damage: added", len(mids), "triangles", at // 3)
# room: how far a point may go before it meets a tyre (also a steered one) or the driver
w = VP[(vn == 1) | (vn == 2)][::7]; w = np.vstack([w, w - [0, 2.46, 0]]); f = [w + [0, 0, .05]]
for g in (-.45, .45):
    for x in (-.775, .775): j = (w[:, 0] * x > 0) & (w[:, 1] > 0); r = w[j] - [x, 1.23, 0]; f.append(np.c_[r[:, 0] * np.cos(g) - r[:, 1] * np.sin(g), r[:, 0] * np.sin(g) + r[:, 1] * np.cos(g), r[:, 2]] + [x, 1.23, 0])
dm = json.load(open(f"{WORK}/driver/head.json"))["meta"]; dv = np.fromfile(f"{WORK}/driver/vb.bin", np.uint8).reshape(-1, 20); di = np.fromfile(f"{WORK}/driver/ib.bin", "<u4"); crew = []
for n in dm["nodes"]:
    for d in n["draws"]:
        if d.get("lod"): i = np.unique(di[d["first"]:d["first"] + d["count"]]); crew.append(dv[i, :6].copy().view("<u2") / 65535 * n["size"] + n["lo"] + meta["ownCabin"]["driver"])
room = np.minimum(cKDTree(np.vstack(f)).query(pts)[0] - .015, cKDTree(np.vstack(crew)).query(pts)[0] - .03); room = np.round(np.clip(room, 0, .51) / .002).astype(np.uint8); print("room in cm", np.percentile(room * .2, (5, 25, 50, 75, 95)).round(1), "bodywork box", pts[vn.size and 0:].min(0).round(2))
old = json.load(open(f"{WORK}/hurt/head.json"))["meta"]; raw = lambda k, t: np.fromfile(f"{WORK}/hurt/{k}.bin", t); arr = dict(ib=np.concatenate(H).reshape(-1).astype(np.uint32), extra=vb[0].copy(), mid=mids.astype(np.uint32), part=vpart, room=room, room_in=room)
pad = lambda a: np.append(a, np.zeros(-len(a) % 4, np.uint8)); arr.update(part=vpart, room=pad(room), room_in=pad(room), cabin=raw("cabin", np.uint8), cabin_in=raw("cabin_in", np.uint8), cabin_ib=raw("cabin_ib", "<u4"), cabin_cut=raw("cabin_cut", "<u4"), cabin_mid=raw("cabin_mid", "<u4").reshape(-1, 2))
PK.write_pack(f"{WORK}/hurt.pack", dict(set="hurt", base=base, added=len(mids), draws=D, parts=old.get("parts"), cabin=old["cabin"]), arr, dict(ib="index", cabin_ib="index"))
for n in ("exterior", "hurt"): subprocess.run(["node", f"{HERE}/../lib/squeeze.mjs", f"{WORK}/{n}.pack", f"{OUT}/{n}.pack"], check=True, stdout=subprocess.DEVNULL); os.remove(f"{WORK}/{n}.pack"); print(n, round(os.path.getsize(f"{OUT}/{n}.pack") / 1e6, 2), "MB")
