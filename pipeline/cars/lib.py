"""What the bodies of the other cars have in common: the list of triangles that the steps of pipeline/car2 work on, and simple solids for what a road car does not have (cage, lamps, brakes, mud flaps).

Every triangle gets a surface (SURF). Tables with one number per surface go into shape.npz; unwrap.py, light.py and mesh.py take them from there."""
import json, os, subprocess, sys, tempfile
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../car2"))
from glb import Glb

ID = dict(body=0, bumperF=1, bonnet=2, pod=3, mirrorL=4, mirrorR=5, bumperR=6, spoiler=7, scoop=8, skirtL=9, skirtR=10, flapFL=11, flapFR=12, flapRL=13, flapRR=14, headL=15, headR=16, cornerL=17, cornerR=18, aux0=19, aux1=20, aux2=21, aux3=22, tailL=23, tailR=24, fog=25, doorL=26, doorR=27, quarterL=28, quarterR=29, rear=30, windscreen=31)
NODES = ["body", "wheel_fl", "wheel_fr", "hub_fl", "hub_fr", "hub_rl", "hub_rr", "flap_fl", "flap_fr", "flap_rl", "flap_rr"]; KINDS = ["opaque", "mirror", "lamp", "glass"]
# number: (texels per metre relative to the paint, brightness for the light, how much light goes through, 1 = seen only through the windows or from below)
SURF = dict(tyre=(0, .8, .05, 0, 0), rim=(1, 1.1, .5, 0, 0), paint=(2, 1.0, .35, 0, 0), trim=(3, .8, .05, 0, 0), under=(4, .22, .06, 0, 1), glass=(5, .6, .05, .85, 0), cabin=(6, .35, .12, 0, 1), lamp=(7, 1.3, .35, 0, 0), brake=(8, .5, .3, 0, 0), cage=(9, .35, .5, 0, 1), mirror=(10, .4, .4, 0, 0), plate=(11, 1.5, .5, 0, 0), light=(12, 1.0, .5, 0, 0), flap=(13, .5, .03, 0, 0), new=(14, .8, .1, 0, 0))
NR = {k: v[0] for k, v in SURF.items()}; WHEELS = dict(fl=(-1, 1.23), fr=(1, 1.23), rl=(-1, -1.23), rr=(1, -1.23)); RADIUS, TRACK = .325, .775


def lumps(P, T):
    """Number of the connected piece for every triangle, corners at the same place count as one."""
    k = np.unique(np.round(P * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[T]; n = k.max() + 1
    c = connected_components(coo_matrix((np.ones(len(k) * 2), (np.r_[k[:, 0], k[:, 1]], np.r_[k[:, 1], k[:, 2]])), shape=(n, n)), directed=False)[1][k[:, 0]]; return np.unique(c, return_inverse=True)[1].ravel()
class Along:
    """Moves things along the car: the wheels of the model go to the places of ours, the arches grow with our wheels, door and overhangs give way. Smooth, so that no line of the body gets a corner."""
    def __init__(self, front, rear, arch=1.055, reach=.36, nose=.89, tail=.80):
        self.mid = (front + rear) / 2; a = (front - rear) / 2; y = np.linspace(-3.5, 3.5, 7001); soft = lambda x: np.clip(x / .10 + .5, 0, 1) ** 2 * (3 - 2 * np.clip(x / .10 + .5, 0, 1)); d = abs(y) - a; inside, out = soft(-reach - d), soft(d - reach); end = np.where(y > 0, nose, tail)
        f = lambda m: arch + (m - arch) * inside + (end - arch) * out; at = lambda g: (lambda c: np.interp(a, y, c) - np.interp(0, y, c))(np.r_[0, np.cumsum((g[1:] + g[:-1]) / 2 * np.diff(y))]); lo, hi = .5, 1.6
        for _ in range(50): m = (lo + hi) / 2; lo, hi = (m, hi) if at(f(m)) < 1.23 else (lo, m)
        g = f(m); c = np.r_[0, np.cumsum((g[1:] + g[:-1]) / 2 * np.diff(y))]; self.y, self.to, self.slope, self.door = y, c - np.interp(0, y, c), g, m
    def __call__(self, y): return np.interp(y - self.mid, self.y, self.to)
    def by(self, y): return np.interp(y - self.mid, self.y, self.slope)


class Shape:
    def __init__(self, model, donor=None):
        self.G = Glb(model); self.donor = Glb(donor) if donor else None    # donor: another model that lends parts, its materials count from 100
        self.out = {k: [] for k in ("P", "N", "UV", "T", "node", "kind", "part", "mat", "name", "src", "obj")}; self.names, self.objs, self.at = [], [], 0
    @staticmethod
    def number(l, n):
        if n not in l: l.append(n)
        return l.index(n)
    def put(self, P, N, U, T, surf, node="body", kind="opaque", name="rest", part=0, src=-1, obj="new"):
        if not len(T): return
        n = len(T); o = self.out; full = lambda v: np.full(n, v) if np.isscalar(v) else np.asarray(v); used, t = np.unique(T, return_inverse=True); U = np.zeros((len(P), 2)) if U is None else U
        for k, v in (("P", P[used]), ("N", N[used]), ("UV", U[used]), ("T", t.reshape(-1, 3) + self.at)): o[k].append(v)
        self.at += len(used)
        for k, v in dict(node=NODES.index(node), kind=KINDS.index(kind), part=ID[part] if isinstance(part, str) else part, mat=NR[surf], src=src, obj=self.number(self.objs, obj), name=self.number(self.names, name)).items(): o[k].append(full(v))
    @staticmethod
    def thin(P, N, U, T, error, gaps=False):
        """Fewer triangles over the same points, nowhere further than `error` metres from where they were. Models made of smooth curves have many more than one can see.
        gaps: what frames a gap between two panels stays. Without its narrow rows of points the light of the gap would be smeared over half of the door."""
        if len(T) < 40: return T
        with tempfile.TemporaryDirectory() as d:
            used, t = np.unique(T, return_inverse=True); P[used].astype("<f4").tofile(f"{d}/simp_pos.bin"); np.c_[N[used], U[used]].astype("<f4").tofile(f"{d}/simp_att.bin"); t.astype("<u4").tofile(f"{d}/simp_ib.bin"); 
            if gaps: e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); k = ((N[e[:, 0]] * N[e[:, 1]]).sum(1) < np.cos(np.radians(4))) & (np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1) < .012); lock = np.zeros(len(P), np.uint8); lock[e[k]] = 1; lock[used].tofile(f"{d}/simp_lock.bin")
            json.dump(dict(jobs=[dict(first=0, count=int(t.size), ratio=0, error=error, prune=False)]), open(f"{d}/simp.json", "w"))
            subprocess.run(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../car2/simplify.mjs"), d], check=True); return used[np.fromfile(f"{d}/simp_out.bin", "<u4").astype(np.int64).reshape(-1, 3)]
    def faces(self, quads, surf, **k):
        """Flat faces from lists of corners, seen from the side from which they run to the left."""
        p, n, t = [], [], []
        for q in quads:
            q = np.asarray(q, float); m = np.cross(q[1] - q[0], q[2] - q[0]); j = len(p); p += list(q); n += [m / np.linalg.norm(m)] * len(q); t += [(j, j + i, j + i + 1) for i in range(1, len(q) - 1)]
        self.put(np.array(p), np.array(n), None, np.array(t), surf, **k)
    def box(self, lo, hi, surf, **k): b = np.array([[x, y, z] for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]); self.faces([b[list(f)] for f in ((0, 1, 5, 4), (3, 2, 6, 7), (2, 0, 4, 6), (1, 3, 7, 5), (0, 2, 3, 1), (4, 5, 7, 6))], surf, **k)
    def turned(self, at, axis, profile, surf, n=28, **k):
        """A solid of revolution. profile: (distance along the axis, radius), outside to the left when walking along it; between two of its points the surface is smooth all round and has its own normals."""
        axis = np.asarray(axis, float) / np.linalg.norm(axis); e = np.cross(axis, (0, 0, 1) if abs(axis[2]) < .9 else (1, 0, 0)); e /= np.linalg.norm(e); f = np.cross(axis, e); w = np.arange(n) / n * 2 * np.pi; R = np.cos(w)[:, None] * e + np.sin(w)[:, None] * f; P, N, T = [], [], []; q = np.asarray(profile, float); d = np.diff(q, axis=0); m = np.stack([-d[:, 1], d[:, 0]], 1); m /= np.linalg.norm(m, axis=1, keepdims=True)
        nn = np.stack([m, m], 1)                                                # soft between two pieces that differ by less than 40 degrees
        for i in range(len(m) - 1):
            if (m[i] * m[i + 1]).sum() > .77: s = m[i] + m[i + 1]; nn[i, 1] = nn[i + 1, 0] = s / np.linalg.norm(s)
        for i in range(len(d)):
            j = len(P) * n
            for h in (0, 1): P.append(at + axis * q[i + h, 0] + R * q[i + h, 1]); N.append(axis * nn[i, h, 0] + R * nn[i, h, 1])
            a = np.arange(n); b = (a + 1) % n
            if q[i, 1] > 1e-9: T.append(np.c_[a, b, b + n] + j)
            if q[i + 1, 1] > 1e-9: T.append(np.c_[a, b + n, a + n] + j)
        P, N, T = np.concatenate(P), np.concatenate(N), np.concatenate(T); g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T[(g * N[T].sum(1)).sum(1) < 0] = T[(g * N[T].sum(1)).sum(1) < 0][:, ::-1]; self.put(P, N, None, T, surf, **k)
    def tube(self, points, r, surf, n=12, **k):
        q = np.asarray(points, float)
        for a, b in zip(q[:-1], q[1:]): l = np.linalg.norm(b - a); self.turned(a, b - a, [(-r * .5, 0), (-r * .5, r * .8), (0, r), (l, r), (l + r * .5, r * .8), (l + r * .5, 0)], surf, n, **k)
    def flaps(self, front=.80, rear=-1.655, inner=.665, outer=.885, top=(.30, .33)):
        for n, (s, y) in WHEELS.items(): f = n[0] == "f"; x0, x1 = sorted((s * inner, s * outer)); y = front if f else rear; self.box((x0, y - .004, .09), (x1, y + .004, top[0 if f else 1]), "flap", node="flap_" + n, part="flap" + n.upper())
    def brakes(self, x=.70):
        for n, (s, y) in WHEELS.items(): self.turned(np.array([s * x, y, RADIUS]), (s, 0, 0), [(-.012, 0), (-.012, .14), (.012, .14), (.012, 0)], "brake", 24, node="hub_" + n); self.box(*(lambda a, b: (np.minimum(a, b), np.maximum(a, b)))(np.array([s * x - .035, y - .155, RADIUS - .06]), np.array([s * x + .035, y - .075, RADIUS + .06])), "trim", node="hub_" + n)
    def pod(self, y, bar=None):
        """Four driving lamps at the places where the game lets them shine from."""
        for i, x in enumerate((-.292, -.0975, .0975, .292)):
            c = np.array([x, y, .6395]); self.turned(c, (0, 1, 0), [(-.095, 0), (-.095, .035), (-.085, .055), (-.04, .078), (.0, .083), (.006, .081), (.006, .074), (-.004, .073)], "new", 32, part="pod"); self.turned(c, (0, 1, 0), [(-.004, .0735), (.004, .062), (.0095, .040), (.012, .018), (.0125, 0)], "light", 32, kind="lamp", name="aux", part=f"aux{i}")
            self.box((x - .012, y - .075, .545), (x + .012, y - .045, .575), "new", part="pod")
        self.tube([(-.40, y - .06, .545), (.40, y - .06, .545)], .013, "new", part="pod")
    def save(self, work, **meta):
        o = {k: np.concatenate(v) for k, v in self.out.items()}; c = o["P"][o["T"]]; mid = c.mean(1); near = c[:, :, 1].min(1); inside = np.isin(o["mat"], [v[0] for v in SURF.values() if v[4]])
        o["seat"] = (o["node"] == 0) & (o["kind"] != 3) & ~inside & ((near > .74) | np.isin(o["part"], (ID["bonnet"], ID["mirrorL"], ID["mirrorR"]))) & (mid[:, 2] > .45); o["names"], o["objs"] = np.array(self.names), np.array(self.objs)
        # the layout of the model is kept only where a picture hangs on it
        u = o["UV"][o["T"]]; a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; pics = [g and any(k in {**g, **g.get("pbrMetallicRoughness", {})} for k in ("baseColorTexture", "metallicRoughnessTexture", "normalTexture")) for g in self.G.g["materials"]]; o["fold"] = np.array([m < 0 or m < 100 and not pics[m] for m in o["src"]]) | (abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) < 1e-12)
        for i, k in ((1, "t_dens"), (2, "t_grey"), (3, "t_clear"), (4, "t_inside")): t = np.zeros(32); t[[v[0] for v in SURF.values()]] = [v[i] for v in SURF.values()]; o[k] = t
        # how far the bodywork has to go down for the driver's eyes: the rear edge of the bonnet as high as that of the first car
        b = o["P"][np.unique(o["T"][o["part"] == ID["bonnet"]])]; k = (b[:, 1] > .82) & (b[:, 1] < 1.0); sink = max(0.0, float(b[k][:, 2].max()) - .866) if k.any() else 0.0; meta["ownCabin"].setdefault("sink", round(sink, 3)); o["meta"] = json.dumps(meta); os.makedirs(work, exist_ok=True); np.savez(f"{work}/shape.npz", **o)
        k = o["node"] == 0; print("triangles", len(o["T"]), "body", k.sum(), "seat", o["seat"].sum(), "box", c[k].min((0, 1)).round(3), c[k].max((0, 1)).round(3), "bonnet lower by", round(sink, 3)); print({n: int((o["name"] == i).sum()) for i, n in enumerate(self.names)}); print({n: int((o["part"] == v).sum()) for n, v in ID.items() if (o["part"] == v).any()}); print({n: int((o["mat"] == v).sum()) for n, v in NR.items() if (o["mat"] == v).any()})
