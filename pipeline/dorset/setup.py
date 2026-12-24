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
    q = np.concatenate(Q); q = q + r.normal(0, .16, q.shape); P = R.xy(np.clip(q[:, 0], 0, R.L), q[:, 1]); s, d = sd(P); gap = R.fbm(P[:, 0] / 9, P[:, 1] / 9, 303, 2) < .42; P, s, d = P[gap], s[gap], d[gap]
    finish("shrub", P, s, d, np.clip(r.normal(.66, .09, len(P)), .45, .9), np.where(r.random(len(P)) < .7, 0, 2), r, .55, .10, .05, gap=.85); print("gorse", n, "hedge", len(SC["shrub"]["p"]) - n)


def floor():
'''),
]: assert t.count(old) == 1, (t.count(old), old); t = t.replace(old, new)
open(p, "w").write(t); print("Dorset:", A)
