"""Makes the film project's stage tools build a road of Skye: copies them into BUILD_DIR/<road>/film and changes the copy. The film project itself is only read.
   FILM_DIR=... BUILD_DIR=... SKYE_ROAD=pipeline/skye/roads/skye.py python pipeline/skye/setup.py      (then the drive, the land and the packing: see all.sh)"""
import glob, importlib.util, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); FILM = os.environ["FILM_DIR"]; NAME = os.path.basename(os.environ["SKYE_ROAD"])[:-3]; TO = os.path.join(os.environ["BUILD_DIR"], NAME, "film"); A = os.path.join(TO, "assets"); os.makedirs(A, exist_ok=True); os.makedirs(os.path.join(TO, "sim"), exist_ok=True)
for f in glob.glob(os.path.join(FILM, "assets", "*.py")) + glob.glob(os.path.join(FILM, "assets", "*.json")): shutil.copyfile(f, os.path.join(A, os.path.basename(f)))
for a, b in (("shape.py", "skye_shape.py"), ("relief.py", "skye_relief.py")): t = open(os.path.join(HERE, a)).read(); open(os.path.join(A, b), "w").write(t.replace("import shape\n", "import skye_shape as shape\n"))
for a, b in (("over_route.py", "route.py"), ("over_side.py", "side_plan.py")): open(os.path.join(A, b), "a").write(open(os.path.join(HERE, a)).read())


def change(name, pairs):
    p = os.path.join(A, name); t = open(p).read()
    for old, new in pairs: assert t.count(old) == 1, (name, t.count(old), old); t = t.replace(old, new)
    open(p, "w").write(t)


change("route.py", [('if __name__ == "__main__":\n    print("length"', 'if False:\n    print("length"')])
FAR = ", extra=lambda P, s, d, ad: 1 - .72 * sst(13, 30, ad)"                                                # beyond the verge plants stand wider apart ...
change("env_build.py", [
    ("import numpy as np, route as R, side_plan as PL", "import numpy as np, route as R, side_plan as PL, skye_relief as RELIEF"),
    ("+ .5 * clump * (dn < .9) + sst(25, 60, ad) * (1 - dn) * .8, 0, 1)", ", 0, 1)"),                        # no wood behind the clearing
    ("    r = np.broadcast_to(r, len(P)); keep = np.zeros(len(P), bool);", "    if not len(P): return np.zeros(0, bool)\n    r = np.broadcast_to(r, len(P)); keep = np.zeros(len(P), bool);"),
    ("np.concatenate(PP); s, d, k_", "np.concatenate(PP or [np.zeros((0, 3))]); s, d, k_"),
    # the land follows the road near it and goes over into the relief of the whole country further out; far from the road nothing depends on s and d, so two stretches of road share one hillside
    ("- .45 * .055 * sst(3.5, 6, ad) - .045\n    return z", "- .45 * .055 * sst(3.5, 6, ad) - .045\n    return RELIEF.coast(P, z, ad)"),
    ("k = R.side_slope(s, np.sign(d)) * (1 - f) + lerp(slope, P) * f; run = np.maximum(ad - 4.6, 0); z += k * 42 * np.tanh(run / 42)", "k = R.side_slope(s, np.sign(d)) * (1 - f) + lerp(slope, P) * f; run = np.maximum(ad - 4.6, 0); z += k * 30 * np.tanh(run / 30) * (1 - sst(45, 125, ad)) + RELIEF.relief(P)"),
    ('layer("grass_short", dict(t=10, s=5.5, w=3.0,', 'layer("grass_short", dict(t=9, s=4.2, w=3.0,'),
    (".34, 3.15, 17, lambda", ".34, 3.15, 44, lambda"), (".12, .015, .10, .35, low=False)", ".12, .015, .10, .35, low=False" + FAR + ")"),
    ("dict(w=5.0, t=.10, u=.2), .27, 3.3, 14,", "dict(w=5.0, t=.10, u=.2), .27, 3.3, 30,"), (".08, .02, .10, .3, wade=.10)", ".08, .02, .10, .3, wade=.10" + FAR + ")"),
    ('dict(h=4.4, b=.25), .34, 3.7, 22, mix(3, 3, 2), (1, .2, .55, 1.5), .10, .02, .08, .4)', 'dict(h=4.4, b=.25), .34, 3.7, 40, mix(3, 3, 2), (1, .2, .55, 1.5), .10, .02, .08, .4' + FAR + ")"),
    ("dict(k=1.9, f=.12), .60, 4.2, 24, mix(4, 2, 4), (.80, .16, .45, 1.15), .10, .02, .08, .45, low=True)", "dict(k=1.9, f=.12), .60, 4.2, 44, mix(4, 2, 4), (.80, .16, .45, 1.15), .10, .02, .08, .45, low=True" + FAR + ")"),
    ("k_ = np.clip(r.normal(sc[0], sc[1], len(P)), sc[2], sc[3]) * (1 + grow", "k_ = np.clip(r.normal(sc[0], sc[1], len(P)), sc[2], sc[3]) * (1 + .45 * sst(13, 32, ad)) * (1 + grow"),     # ... and are larger, so that the ground stays covered
    ("P, s, d = cand(r, .10, 34, 7.0)", "P, s, d = cand(r, .10, 60, 7.0)"),
    ('    save("scatter", **{f', '    for k in SC: SC[k] = RELIEF.dry(SC[k])\n    save("scatter", **{f'),
])
_s = importlib.util.spec_from_file_location("numbers_of_road", os.environ["SKYE_ROAD"]); N = importlib.util.module_from_spec(_s); _s.loader.exec_module(N)
if N.CLOSE: change("env_build.py", [("* r.choice([-1, 1], n); return R.xy(s, d), s, d", "* r.choice([-1, 1], n); P = R.xy(s, d); k = np.abs(np.abs(sd(P)[1]) - np.abs(d)) < .6; return P[k], s[k], d[k]")])
change("drive.py", [("4.2 * np.exp(-((S_ - 822) / 42) ** 2) + .9 * np.exp(-((S_ - 455) / 30) ** 2) + .7 * np.exp(-((S_ - 220) / 30) ** 2)", " + ".join(f"{(4.2, .9, .7)[min(i, 2)]} * np.exp(-((S_ - {s}) / {w}) ** 2)" for i, (s, w) in enumerate(N.SLIDES))),
    ("[0, 30, 1500, 1604], [21, 30, 34, 34]", "[0, 30, R.L - 104, R.L], [21, 30, 34, 34]"), ("range(0, 1600, 50)", "range(0, int(R.L), 50)")])
print("ready:", TO)
