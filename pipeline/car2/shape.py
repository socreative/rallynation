"""Step 1 of the second car: the model of Swiss_Fox in car space, fitted to the wheels of the physics, sorted by what the game draws and what the damage model can tear off.

    python3 -I pipeline/car2/shape.py model.glb work_folder            -> work/shape.npz

One entry per triangle: node (NODES), kind (KINDS), name of the drawing, part (src/damage/types.ts), material, seat = can be seen from the driver's seat. Rear wheels are the front ones, moved."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from glb import Glb

src, WORK = sys.argv[1:3]; os.makedirs(WORK, exist_ok=True); G = Glb(src)
# wheelbase 2.916 -> 2.46 m, radius of the wheels .414 -> .325 m; a little wider and taller than that, so that tyres and driver fit in
SCALE, MIDDLE, LOWER = np.array([.875, .8436, .885]), .188, .020
WHEEL, RADIUS, TRACK = .785, .325, .775; AXLE = (1.646, -1.270); HUBX = dict(f=.8535, r=.8940)
ID = dict(body=0, bumperF=1, bonnet=2, mirrorL=4, mirrorR=5, bumperR=6, spoiler=7, skirtL=9, skirtR=10, flapFL=11, flapFR=12, flapRL=13, flapRR=14, headL=15, headR=16, tailL=23, tailR=24, doorL=26, doorR=27, quarterL=28, quarterR=29, rear=30, windscreen=31)
NODES = ["body", "wheel_fl", "wheel_fr", "hub_fl", "hub_fr", "hub_rl", "hub_rr", "flap_fl", "flap_fr", "flap_rl", "flap_rr"]; KINDS = ["opaque", "mirror", "lamp", "glass"]
out = dict(P=[], N=[], UV=[], T=[], node=[], kind=[], part=[], mat=[], name=[]); names = []; at = 0


def number(n):
    if n not in names: names.append(n)
    return names.index(n)
def lumps(P, T):
    """Number of the connected piece for every triangle, corners at the same place count as one."""
    k = np.unique(np.round(P * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[T]; n = k.max() + 1
    c = connected_components(coo_matrix((np.ones(len(k) * 2), (np.r_[k[:, 0], k[:, 1]], np.r_[k[:, 1], k[:, 2]])), shape=(n, n)), directed=False)[1][k[:, 0]]; return np.unique(c, return_inverse=True)[1].ravel()
def put(P, N, U, T, node, kind, name, part, mat):
    global at
    if not len(T): return
    n = len(T); full = lambda v: np.full(n, v) if np.isscalar(v) else v; used, t = np.unique(T, return_inverse=True); out["P"].append(P[used]); out["N"].append(N[used]); out["UV"].append(U[used]); out["T"].append(t.reshape(-1, 3) + at); at += len(used)
    for k, v in dict(node=NODES.index(node), kind=KINDS.index(kind), part=part, mat=mat).items(): out[k].append(full(v))
    out["name"].append(full(number(name)) if isinstance(name, str) else name)


for obj, mat, P, N, U, T in G.pieces():
    side = lambda x: "L" if x < 0 else "R"; mid = P[T].mean(1)
    if mat in (0, 1, 8, 9):                                                     # tyre, rim, calliper, disc
        for s in (-1, 1):
            for f in ("f", "r") if mat > 1 else ("f",):
                k = (np.sign(mid[:, 0]) == s) & ((mid[:, 1] > .2) == (f == "f")); c = np.array([s * HUBX[f], AXLE[f == "r"], .412]); q = (P - c) * WHEEL + [s * TRACK, 1.23 if f == "f" else -1.23, RADIUS]
                put(q, N, U, T[k], ("hub_" if mat > 1 else "wheel_") + f + side(s).lower(), "opaque", "rest", 0, mat)
        continue
    if mat == 24: continue                                                      # the driver brings his own steering wheel
    Q = (P - [0, MIDDLE, 0]) * SCALE - [0, 0, LOWER]; N = N / SCALE; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-20
    L = lumps(Q, T); lo = np.array([Q[T[L == i]].min((0, 1)) for i in range(L.max() + 1)]); hi = np.array([Q[T[L == i]].max((0, 1)) for i in range(L.max() + 1)]); c = (lo + hi) / 2; add = lambda k, kind, name, part: put(Q, N, U, T[k], "body", kind, name, part, mat)
    if obj.startswith("Lights"):                                                # in front: the big one and two small ones, behind: the big inner one brakes
        for i in range(len(lo)): front, x = c[i, 1] > 0, abs(c[i, 0]); add(L == i, "lamp", ("head" if x > .55 else "aux") if front else "brake" if x < .55 else "rear", ID[("head" if front else "tail") + side(c[i, 0])])
    elif mat == 5:
        for i in range(len(lo)):
            s = side(c[i, 0]); size = hi[i] - lo[i]
            p = "door" + s if "Door" in obj else "windscreen" if size[0] > .8 and c[i, 1] > 0 else "rear" if size[0] > .8 else "head" + s if c[i, 1] > 1 else "tail" + s if c[i, 1] < -1.5 else "quarter" + s; add(L == i, "glass", "glass_" + p.lower(), ID[p])
    elif "Door" in obj:
        for i in range(len(lo)):
            m = max(abs(lo[i, 0]), abs(hi[i, 0])); mirror = c[i, 1] > .3 and c[i, 2] > .9 and m > .76 and hi[i, 0] - lo[i, 0] < .25 and mat in (3, 6); add(L == i, "mirror" if mirror and mat == 6 else "opaque", "mirror_glass_" + side(c[i, 0]).lower() if mirror and mat == 6 else "rest", ID["mirror" + side(c[i, 0])] if mirror else 0)
    else:
        part = np.zeros(len(T), int)
        if obj.startswith("Hood"): part[:] = ID["bonnet"]
        elif obj.startswith("Wing"): part[:] = ID["spoiler"]
        elif "FrontBumper" in obj:
            for i in range(len(lo)):
                k = L == i; s = side(c[i, 0]); part[k] = ID["bumperF"] if c[i, 1] > 1 else ID["bumperR"] if c[i, 1] < -1 else ID["skirt" + s]
        put(Q, N, U, T, "body", "glass" if mat == 11 else "opaque", "stickers" if mat == 11 else "rest", part, mat)
# mud flaps, which the model does not have: thin plates behind the wheels
for n, s, y, zt in (("fl", -1, .80, .30), ("fr", 1, .80, .30), ("rl", -1, -1.655, .33), ("rr", 1, -1.655, .33)):
    x0, x1 = sorted((s * .665, s * .885)); b = np.array([[x, yy, z] for z in (.09, zt) for yy in (y - .004, y + .004) for x in (x0, x1)]); F = [(0, 1, 5, 4), (3, 2, 6, 7), (2, 0, 4, 6), (1, 3, 7, 5), (0, 2, 3, 1), (4, 5, 7, 6)]; p, nn, t = [], [], []
    for f in F: q = b[list(f)]; m = np.cross(q[1] - q[0], q[2] - q[0]); j = len(p); p += list(q); nn += [m / np.linalg.norm(m)] * 4; t += [(j, j + 1, j + 2), (j, j + 2, j + 3)]
    put(np.array(p), np.array(nn), np.zeros((len(p), 2)), np.array(t), "flap_" + n, "opaque", "rest", ID["flap" + n.upper()], 99)
o = {k: np.concatenate(v) for k, v in out.items()}; mid = o["P"][o["T"]].mean(1); near = o["P"][o["T"]][:, :, 1].min(1)
o["seat"] = (o["node"] == 0) & (o["kind"] != 3) & ((near > .74) | np.isin(o["part"], (ID["bonnet"], ID["mirrorL"], ID["mirrorR"]))) & (mid[:, 2] > .45); o["names"] = np.array(names)
np.savez(f"{WORK}/shape.npz", **o); b = o["node"] == 0; print("triangles", len(o["T"]), "body", b.sum(), "seat", o["seat"].sum(), "box", o["P"][o["T"][b]].min((0, 1)).round(3), o["P"][o["T"][b]].max((0, 1)).round(3)); print({n: int((o["name"] == i).sum()) for i, n in enumerate(names)}); print({k: int((o["part"] == v).sum()) for k, v in ID.items()})
