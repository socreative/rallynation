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
open(p, "w").write(t); print("Norway:", A)
