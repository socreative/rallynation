"""Makes the film project's stage tools build a road in Dorset: first as for a road of Skye (pipeline/skye/setup.py), then other land, other plants. The film project itself is only read.
   FILM_DIR=... BUILD_DIR=... SKYE_ROAD=pipeline/dorset/roads/worbarrow.py python pipeline/dorset/setup.py      (then the drive, the land and the packing: see all.sh)"""
import os, runpy
HERE = os.path.dirname(os.path.abspath(__file__)); runpy.run_path(os.path.join(HERE, "..", "skye", "setup.py")); A = os.path.join(os.environ["BUILD_DIR"], os.path.basename(os.environ["SKYE_ROAD"])[:-3], "film", "assets")
open(os.path.join(A, "skye_relief.py"), "w").write(open(os.path.join(HERE, "relief.py")).read().replace("import shape\n", "import skye_shape as shape\n")); open(os.path.join(A, "side_plan.py"), "a").write(open(os.path.join(HERE, "over_side.py")).read())
p = os.path.join(A, "env_build.py"); t = open(p).read()
for old, new in [
    ('layer("grass_short", dict(t=9, s=4.2, w=3.0,', 'layer("grass_short", dict(t=10, s=5.0, w=3.0,'),
    ("dict(s=4.4, h=.5, k=.5, t=.45, f=.4, w=.5, l=.35, m=.10, b=.15, g=.10), .34,", "dict(s=4.2, h=.5, k=.5, t=.60, f=.9, w=.5, l=.35, m=.10, b=.15, g=.05), .34,"),
    ("P, s, d = cand(r, .10, 60, 7.0)", "P, s, d = cand(r, .004, 60, 7.0)"),                                     # hardly a stone on chalk
    ("P, s, d = cand(r, 9, 9.5, 0); ad", "P, s, d = cand(r, .10, 9.5, 0); ad"),                                 # no dead leaves in June
    ('band("far", 2.6, 42, HALF, .05)', 'band("far", 1.5, 42, HALF, .05)'),                                     # finer: the cliffs lie in it
    ("; bushes(); print(", "; bushes(); downs(); print("),
    ("def floor():\n", '''def downs():
    """Gorse in drifts and hawthorn hedges. Gorse is always the variant b of the shrubs: by that the shader knows where to put yellow flowers."""
    N = R._N; r = rg("gorse"); P, s, d = cand(r, .13, 122, 5.6); s2, d2 = sd(P); k = np.abs(np.abs(d2) - np.abs(d)) < .6; P, s, d = P[k], s[k], d[k]; ad = np.abs(d); w = np.zeros(len(P))
    for a, b, q, much in N.GORSE: w = np.where((s >= a) & (s < b) & (np.sign(d) == q), much, w)
    drift = R.fbm(P[:, 0] / 30, P[:, 1] / 30, 301, 3) + .35 * R.fbm(P[:, 0] / 7, P[:, 1] / 7, 302, 2); th = .42 - .42 * w; k = r.random(len(P)) < sst(th, th + .16, drift) * (w > 0) * (1 - .55 * sst(30, 110, ad)) * sst(5.4, 7.5, ad + 1.2 * drift); P, s, d, ad = P[k], s[k], d[k], ad[k]
    k_ = np.clip(r.normal(.60, .17, len(P)), .30, .98) * (1 + .35 * sst(25, 80, ad)) * np.where(d > 0, .78, 1) * (.72 + .28 * sst(6, 12, ad)); finish("shrub", P, s, d, k_, np.ones(len(P), int), r, 1.25 * k_, .05, .07); n = len(SC["shrub"]["p"])
    r = rg("hedge"); Q = []
    for a, b, d0, d1 in N.HEDGES:
        m = int((b - a if b > a else abs(d1 - d0)) / .82); u = np.linspace(0, 1, m); Q.append(np.stack([a + (b - a) * u if b > a else np.full(m, float(a)), np.full(m, d0) if b > a else d0 + (d1 - d0) * u], 1))
    q = np.concatenate(Q or [np.zeros((0, 2))]); q = q + r.normal(0, .16, q.shape); P = R.xy(np.clip(q[:, 0], 0, R.L), q[:, 1]); s, d = sd(P); gap = R.fbm(P[:, 0] / 9, P[:, 1] / 9, 303, 2) < .42; P, s, d = P[gap], s[gap], d[gap]
    finish("shrub", P, s, d, np.clip(r.normal(.66, .09, len(P)), .45, .9), np.where(r.random(len(P)) < .7, 0, 2), r, .55, .10, .05, gap=.85); print("gorse", n, "hedge", len(SC["shrub"]["p"]) - n)


def floor():
'''),
]: assert t.count(old) == 1, (t.count(old), old); t = t.replace(old, new)
import runpy as _r  # noqa: E402
_n = _r.run_path(os.environ["SKYE_ROAD"])
if _n.get("SAND"):                                                                                                 # a road on the beach or through a quarry: no crown, no ditch, no verge, other things on the ground
    for f, to in zip(("over_quarry.py", "over_pit.py") if _n.get("QUARRY") else ("over_sand.py", "over_strand.py"), ("route.py", "side_plan.py")): open(os.path.join(A, to), "a").write(open(os.path.join(HERE, f)).read())
    for old, new in [
        ("- .018 * np.minimum(ad, 3.3) - R._i(s, R.BANK) * np.clip(d, -3.4, 3.4) - np.clip(ad - R.HALF_W, 0, 9) * .055 * (1 - sst(3.5, 6, ad)) - .45 * .055 * sst(3.5, 6, ad) - .045\n", "- R._i(s, R.BANK) * np.clip(d, -6, 6)\n"),
        (" + .26 * R.fbm(x / 4.3, y / 4.3, 83, 3) * sst(4.2, 9, ad)\n    z += .13 * (1 - np.abs(R.fbm(x / 1.5, y / 1.5, 84, 2))) ** 2 * sst(4.5, 7, ad)\n", "\n"),
        ("- (1 - cov) * .07 * (1 - sst(3.72, 4.10, ad))", "- .05 * (1 - sst(3.02, 3.24, ad))"),
        ('e["wet"] = np.where(lv > -50, sst(-.10, .02, lv - z), 0)', 'e["wet"] = RELIEF.wet(P, np.abs(d))'),
        ('    e = {k: np.round(np.clip(v, 0, 1) * 255)', '    e = dict(turf=(g_ := RELIEF.green(P, np.abs(d))), moss=0 * d, bare=1 - g_, mud=0 * d, wet=RELIEF.wet(P, np.abs(d)))\n    e = {k: np.round(np.clip(v, 0, 1) * 255)'),
        ("for k in SC: SC[k] = RELIEF.dry(SC[k])\n", "for k in SC: SC[k] = RELIEF.dry(SC[k], k)\n    strand()\n"),
        ("def floor():\n", open(os.path.join(HERE, "rubble.py")).read() + "\n\ndef floor():\n" if _n.get("QUARRY") else '''def strand():
    """What the sea and the cliff have left on the beach: blocks at the foot of the wall, driftwood and pebbles along the tide line."""
    N = R._N; r = rg("blocks"); P, s, d = cand(r, .16, 62, 7.5); e = RELIEF.shore(P); wall, hill, f, _, hard = RELIEF.strand(P, e, np.abs(d)); lie = np.exp(-((f + 4.2) / 3.2) ** 2) * hard * sst(-.10, .30, R.fbm(P[:, 0] / 24, P[:, 1] / 24, 311, 2)); k = (r.random(len(P)) < .55 * lie) & (f < -1.0); P, s, d = P[k], s[k], d[k]
    k_ = np.clip(np.exp(r.normal(-.05, .52, len(P))), .30, 2.5); v = pickv(r, len(P), (2, 2, 3, 3, 2)); b = np.array(N.BLOCKS, float); P = np.concatenate([R.xy(b[:, 0], b[:, 1]), P]); s, d = np.r_[b[:, 0], s], np.r_[b[:, 1], d]; k_ = np.r_[b[:, 2], k_]; v = np.r_[np.where(b[:, 2] > 1.4, 4, 3), v]; rad = size("boulder", v, "radius") * k_
    o = np.argsort(-np.r_[np.full(len(b), 9.0), rad[len(b):]], kind="stable"); keep = np.zeros(len(P), bool)                      # the large ones first, the small ones between them
    for i in o: q = np.nonzero(keep)[0]; keep[i] = np.abs(d[i]) - rad[i] > 5.2 and not (np.hypot(*(P[q] - P[i]).T) < .78 * (rad[q] + rad[i])).any()
    P, s, d, k_, v, rad = (x[keep] for x in (P, s, d, k_, v, rad)); z = height(P, s, d)
    for a in np.arange(8) * np.pi / 4: Q = P + .62 * rad[:, None] * np.array([np.cos(a), np.sin(a)]); z = np.minimum(z, height(Q, *sd(Q)))      # on the scree a block lies as deep as its lower edge
    z = z - size("boulder", v, "height") * k_ * r.uniform(.12, .34, len(P)); put("boulder", P, s, d, k_, v, r, 0, .20, z=z); solid(P, rad * .72); print("blocks", len(P), "largest", k_.max().round(2))
    r = rg("wrack"); P, s, d = cand(r, 1.2, 60, 4.0); e = RELIEF.shore(P); w = R.fbm(P[:, 0] / 15, P[:, 1] / 15, 312, 2); up = .75 + .55 * w; line = np.exp(-((RELIEF.sand(e) + 6 - up) / .055) ** 2) * sst(-.25, .35, R.fbm(P[:, 0] / 8, P[:, 1] / 8, 313, 2)); u = r.random(len(P))
    for nm, much, wh, sc in (("stick", .16, (2, 2, 3, 1), (.75, .35, .3, 1.7)), ("stone", .60, (2, 3, 2, 3), (.62, .30, .25, 1.6))):
        k = u < much * line; u = np.where(k, 9, u); n = k.sum(); k_ = np.clip(r.normal(sc[0], sc[1], n), sc[2], sc[3]); put(nm, P[k], s[k], d[k], k_, pickv(r, n, wh), r, .012, .10 if nm == "stick" else .35, z=height(P[k], s[k], d[k])); print("tide line", nm, n)
    P, s, d = cand(r, .30, 62, 6.5); e = RELIEF.shore(P); wall, hill, f, _, hard = RELIEF.strand(P, e, np.abs(d)); k = (r.random(len(P)) < .5 * np.exp(-((f + 3.5) / 3.0) ** 2) * hard) & (f < -.3); n = k.sum(); put("stone", P[k], s[k], d[k], np.clip(r.normal(1.1, .5, n), .4, 2.5), pickv(r, n, (2, 3, 2, 3)), r, .02, .35, z=height(P[k], s[k], d[k])); print("under the wall", n)
    # the stream: a sheet of water in its bed, at the height of the ford where it meets the road
    q = RELIEF._path; l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.arange(0, l[-1], .35); C2 = np.stack([gaussian_filter1d(np.interp(t, l, q[:, k]), 5, mode="nearest") for k in (0, 1)], 1); n2 = np.gradient(C2, axis=0); n2 = np.stack([n2[:, 1], -n2[:, 0]], 1) / np.hypot(*n2.T)[:, None]; s, d = sd(C2); ad = np.abs(d)
    lv = gaussian_filter1d(height(C2, s, d), 6, mode="nearest") + .055 + .15 * sst(4.5, 10, ad); k = sst(4.5, 9, ad); lv = (R._i(s, R.Z) - R._i(s, R.BANK) * d - .040) * (1 - k) + lv * k; lv = np.maximum.accumulate(lv); u = np.linspace(-5.1, 5.1, 35); w = len(u); P = (C2[:, None] + n2[:, None] * u[None, :, None]).reshape(-1, 2); s, d = sd(P); z = height(P, s, d); m = np.abs(d) < 4.05; z[m] = np.maximum(z[m], road_top(s[m], d[m])); at = np.repeat(lv, w) - z
    i, j = np.meshgrid(np.arange(len(t) - 1), np.arange(w - 1), indexing="ij"); a = (i * w + j).ravel(); F = np.stack([a, a + 1, a + w + 1, a + w], 1); thin = (at < .34) & ((np.abs(np.tile(u, len(t))) < 2.8) | (np.abs(d) < 16)) & (np.repeat(lv, w) < RELIEF.SEA + 6); F = F[(at[F] > -.03).any(1) & (thin[F] | (np.repeat(lv, w)[F] < RELIEF.SEA + .2)).all(1) & (np.abs(d)[F] > 2.95).all(1) & (np.repeat(lv, w)[F] > RELIEF.SEA - .1).all(1)]; use = np.unique(F); re = np.full(len(P), -1); re[use] = np.arange(len(use)); save("ditch", v=np.c_[P, np.repeat(lv, w)][use].astype(np.float32), f=re[F].astype(np.int32), depth=at[use].astype(np.float32), s=s[use].astype(np.float32)); print("stream done", len(use), "points, deepest", at[use].max().round(2))


def floor():
'''),
    ]: assert t.count(old) == 1, (t.count(old), old); t = t.replace(old, new)
    q = os.path.join(A, "road_mat.py"); m = open(q).read(); old = "t.low = float(np.clip(-np.median(e) - .025, 0, .10))"; assert m.count(old) == 1; m = m.replace(old, "t.low = 0.0; e = np.append(e, 0)"); old = "    if ter.ok and m.any():"; assert m.count(old) == 1; open(q, "w").write(m.replace(old, "    z = R._i(s, R.Z) + q['z'] - .10 * sst(3.30, 3.62, np.abs(d)); return z, q\n" + old))
open(p, "w").write(t); print("Dorset:", A)
