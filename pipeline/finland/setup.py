"""Makes the film project's stage tools build a road in Finland: copies them into BUILD_DIR/<road>/film and changes the copy. The film project itself is only read.
   FILM_DIR=... BUILD_DIR=... SKYE_ROAD=pipeline/finland/roads/kuusijarvi.py python pipeline/finland/setup.py      (then the drive, the land and the packing: see all.sh)
The line of the road is made by pipeline/skye/shape.py out of the numbers in roads/; what differs from Skye is the surface (over_route.py) and the wood (over_side.py)."""
import glob, os, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); FILM = os.environ["FILM_DIR"]; NAME = os.path.basename(os.environ["SKYE_ROAD"])[:-3]; TO = os.path.join(os.environ["BUILD_DIR"], NAME, "film"); A = os.path.join(TO, "assets"); os.makedirs(A, exist_ok=True); os.makedirs(os.path.join(TO, "sim"), exist_ok=True)
for f in glob.glob(os.path.join(FILM, "assets", "*.py")) + glob.glob(os.path.join(FILM, "assets", "*.json")): shutil.copyfile(f, os.path.join(A, os.path.basename(f)))
shutil.copyfile(os.path.join(HERE, "..", "skye", "shape.py"), os.path.join(A, "skye_shape.py"))
for a, b in (("over_route.py", "route.py"), ("over_side.py", "side_plan.py")): open(os.path.join(A, b), "a").write(open(os.path.join(HERE, a)).read())


def change(name, pairs):
    p = os.path.join(A, name); t = open(p).read()
    for old, new in pairs: assert t.count(old) == 1, (name, t.count(old), old); t = t.replace(old, new)
    open(p, "w").write(t)


import runpy  # noqa: E402
N = runpy.run_path(os.environ["SKYE_ROAD"])
change("route.py", [('if __name__ == "__main__":\n    print("length"', 'if False:\n    print("length"')])
change("env_build.py", [
    ("    r = np.broadcast_to(r, len(P)); keep = np.zeros(len(P), bool);", "    if not len(P): return np.zeros(0, bool)\n    r = np.broadcast_to(r, len(P)); keep = np.zeros(len(P), bool);"),
    ("np.concatenate(PP); s, d, k_", "np.concatenate(PP or [np.zeros((0, 3))]); s, d, k_"),
    # pines and birches instead of spruces: two thirds of what was a light spruce is a pine
    ("np.where(rng.random(n) < .10 * (1 - deep), 3,", f"np.where(rng.random(n) < {N['PINE']} * (1 - .85 * deep), 3,"), ("np.clip(deep * 1.1 + (~edge_) * .55, 0, 1)", "np.clip(deep * 1.1 + (~edge_) * .30, 0, 1)"),
    # birches in one colour, the shader makes a summer green of it
    ("np.where(q < .075, 3,", "np.where(q < 0, 3,"),
    # the grass begins where the gravel ends, half a metre further out than beside the tarmac
    ("edge_in = lambda P, s, d, ad: sst(2.62, 3.25,", "edge_in = lambda P, s, d, ad: sst(2.92, 3.45,"),
    ("P, s, d = cand(r, 9, 9.5, 0); ad", "P, s, d = cand(r, .35, 9.5, 0); ad"),                                 # hardly a leaf has fallen yet
    ("dict(s=4.4, h=.5, k=.5, t=.45, f=.4, w=.5, l=.35, m=.10, b=.15, g=.10), .34,", "dict(s=5.2, h=.5, k=.5, t=1.0, f=.9, w=.8, l=.35, m=.10, b=.25, g=.05), .32,"),   # high grass on the banks
    ("(.88, .20, .45, 1.35), .12, .015, .10, .35, low=False)", "(.95, .20, .45, 1.40), .12, .015, .10, .35, low=False)"),
])
change("drive.py", [("4.2 * np.exp(-((S_ - 822) / 42) ** 2) + .9 * np.exp(-((S_ - 455) / 30) ** 2) + .7 * np.exp(-((S_ - 220) / 30) ** 2)", " + ".join(f"{(4.2, .9, .7)[min(i, 2)]} * np.exp(-((S_ - {s}) / {w}) ** 2)" for i, (s, w) in enumerate(N["SLIDES"]))),
    ("[0, 30, 1500, 1604], [21, 30, 34, 34]", "[0, 30, R.L - 104, R.L], [21, 30, 34, 34]"), ("range(0, 1600, 50)", "range(0, int(R.L), 50)")])
print("ready:", TO)
