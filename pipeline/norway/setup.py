"""Makes the film project's stage tools build the long road in Norway: first as for a road of Skye (pipeline/skye/setup.py), then with mountains and a fjord, the wood of Trollvei on the lower half and the bare fell above it. The film project itself is only read.
   FILM_DIR=... BUILD_DIR=... SKYE_ROAD=pipeline/norway/roads/ravneskar.py python pipeline/norway/setup.py      (then the drive, the land and the packing: see all.sh)"""
import os, runpy
HERE = os.path.dirname(os.path.abspath(__file__)); SKYE = os.path.join(HERE, "..", "skye"); runpy.run_path(os.path.join(SKYE, "setup.py")); A = os.path.join(os.environ["BUILD_DIR"], os.path.basename(os.environ["SKYE_ROAD"])[:-3], "film", "assets"); read = lambda *p: open(os.path.join(*p)).read()
t = read(SKYE, "relief.py"); t = t[:t.index('if __name__ == "__main__":')]; old = "WATER = _shore(); EDGE = shape.ROAD.CLIFF"; assert t.count(old) == 1; open(os.path.join(A, "skye_relief.py"), "w").write((t.replace(old, "WATER = EDGE = None") + read(HERE, "over_relief.py")).replace("import shape\n", "import skye_shape as shape\n"))
for f, to in (("over_route.py", "route.py"), ("over_side.py", "side_plan.py")): open(os.path.join(A, to), "a").write(read(HERE, f))
p = os.path.join(A, "env_build.py"); t = open(p).read()
for old, new in [
    # the hillside comes from one place, for the land beside the road and for the mountains behind it
    ("base[a:a + 20000] = w @ ck[:, 2]", "base[a:a + 20000] = RELIEF.around(q)"),
    ("+ lerp(slope, P) * f; run = np.maximum(ad - 4.6, 0); z += k * 30 * np.tanh(run / 30) * (1 - sst(45, 125, ad)) + RELIEF.relief(P)", "; run = np.maximum(ad - 4.6, 0); z += k * run"),
    # the wood again, thicker behind its edge, as long as the road runs through one
    ("dn = np.clip(dn , 0, 1); p =", "dn = np.clip(dn + .5 * clump * (dn < .9) * sst(.02, .2, dn) + sst(25, 60, ad) * (1 - dn) * .8 * sst(.02, .3, dn), 0, 1); p ="),
    # more golden birches than in the dark wood of Trollvei, some of them red
    ("np.where(q < .075, 3,", "np.where(q < .16, 3,"),
    ("for k in SC: SC[k] = RELIEF.dry(SC[k])\n", "for k in SC: SC[k] = RELIEF.dry(SC[k], k)\n"),
]: assert t.count(old) == 1, (t.count(old), old); t = t.replace(old, new)
_n = runpy.run_path(os.environ["SKYE_ROAD"])
if _n.get("WINTER"):                                                                                             # the same road under snow: no ditch, no verge, hardly a plant; the bank of the plough belongs to the land
    open(os.path.join(A, "route.py"), "a").write(read(HERE, "over_snow.py")); open(os.path.join(A, "side_plan.py"), "a").write("\nCULVERTS = []\nfor _q in (LEFT, RIGHT): _q[:] = [(*k[:5], {a: b for a, b in k[5].items() if a != 'wet'}) for k in _q]\n")
    for old, new in [
        ("+ .26 * R.fbm(x / 4.3, y / 4.3, 83, 3) * sst(4.2, 9, ad)\n    z += .13 * (1 - np.abs(R.fbm(x / 1.5, y / 1.5, 84, 2))) ** 2 * sst(4.5, 7, ad)\n", "+ .12 * R.fbm(x / 5.3, y / 5.3, 83, 2) * sst(4.8, 10, ad)\n"),
        ("- .018 * np.minimum(ad, 3.3) - R._i(s, R.BANK) * np.clip(d, -3.4, 3.4) - np.clip(ad - R.HALF_W, 0, 9) * .055 * (1 - sst(3.5, 6, ad)) - .45 * .055 * sst(3.5, 6, ad) - .045\n", "- R._i(s, R.BANK) * np.clip(d, -6, 6)\n"),
        ("road_top(s[m], d[m] + side[m] * wob)", "road_top(s[m], d[m])"),
        ("z += MOUND[c[0]] *", "z += .25 * MOUND[c[0]] *"), ("z[n] += (.055 *", "z[n] += 0 * (.055 *"),
        ("z = z + cov * (.030 + .03 * R.fbm(s / .8, d / .5, 222, 2)) * (1 - sst(4.1, 4.9, ad)) - (1 - cov) * .07 * (1 - sst(3.72, 4.10, ad))", "z = z - .05 * (1 - sst(2.34, 2.58, ad))"),
        ("    dd = [2.86]\n", "    dd = [2.30]\n"),
        ('    e = {k: np.round(np.clip(v, 0, 1) * 255)', '    e = dict(turf=1 - R.roofed(s), moss=np.exp(-((np.abs(d) - 3.9) / .75) ** 4) * (1 - R.roofed(s)), bare=R.roofed(s), mud=0 * d, wet=0 * d)\n    e = {k: np.round(np.clip(v, 0, 1) * 255)'),
        ("for q in PL.solids()]", "for q in (k.reshape(-1, 3) for k in PL.solids())]"),
        ("; ditch(); near_band();", "; no_ditch(); near_band();"),
        ("def ditch():\n", 'def no_ditch():\n    """Everything is frozen: one small piece of water far below the snow, because the packs want to have some."""\n    for q in (-1, 1): WL[q] = np.full(len(WS), -99.0)\n    s, d = np.array([1.0, 1, 2, 2]), np.array([7.0, 8, 8, 7]); P = R.xy(s, d); save("ditch", v=np.c_[P, height(P, s, d) - 3].astype(np.float32), f=np.array([[0, 1, 2, 3]], np.int32), depth=np.full(4, .1, np.float32), s=s.astype(np.float32))\n\n\ndef ditch():\n'),
    ]: assert t.count(old) == 1, (t.count(old), old); t = t.replace(old, new)
    q = os.path.join(A, "road_mat.py"); m = open(q).read()
    for old, new in [("t.low = float(np.clip(-np.median(e) - .025, 0, .10))", "t.low = 0.0; e = np.append(e, 0)"), ("    if ter.ok and m.any():", "    z = R._i(s, R.Z) + q['z'] - .10 * sst(2.62, 2.92, np.abs(d)); return z, q\n    if ter.ok and m.any():")]: assert m.count(old) == 1, old; m = m.replace(old, new)
    open(q, "w").write(m); open(os.path.join(A, "skye_relief.py"), "a").write(read(HERE, "over_drift.py"))
open(p, "w").write(t); print("Norway:", A)
