"""The outside of the second car, made from the first one without Blender: the body is given another shape, gets new parts (wing, splitter, fins, skirts, diffuser) and another paint.

    python3 pipeline/car2/build.py [work=build/car2]

Reads public/assets/car (exterior, hurt), writes public/assets/car2: exterior.pack, exterior_base.avif, hurt.pack, driver_base.avif (helmet and suit in the colours of the car). Everything else (normals, roughness, light maps, wheels, cabin) is shared with the first car.
  shape   one smooth field moves every point, so nothing tears; the windscreen stays where it is, because the cabin, the rain and the wiper belong to it. Normals follow the field.
  parts   behind the vertices of the first car. Every flat face takes ONE texel of the atlas that has its colour and looks the same way, so it has a baked light that fits.
          They belong to bumper, spoiler or skirts of the damage model and bend and fall off with these.
  paint   the clear coat in exterior_orm says what is paint and how dirty it is. The new paint is drawn as pictures of the side, the top, the front and the back in millimetres, and laid through the atlas."""
import io, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "../.."); sys.path.insert(0, os.path.join(HERE, "../lib")); import pack as PK
opt = dict(a.split("=", 1) for a in sys.argv[1:]); WORK = opt.get("work", os.path.join(ROOT, "build/car2")); CAR = os.path.join(ROOT, "public/assets/car"); OUT = os.path.join(ROOT, "public/assets/car2")
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
for s in ("exterior", "hurt"): subprocess.run(["node", os.path.join(HERE, "unpack.mjs"), f"{CAR}/{s}.pack", f"{WORK}/{s}"], check=True)
raw = lambda s, k, t: np.fromfile(f"{WORK}/{s}/{k}.bin", t); head = lambda s: json.load(open(f"{WORK}/{s}/head.json"))["meta"]

NUMBER, NAME = "17", "GAUPE"
YELLOW, DARK, WHITE = (238, 178, 8), (26, 28, 31), (232, 231, 226)

META = head("exterior"); VB = raw("exterior", "vb", np.uint8).reshape(-1, 20); IB = raw("exterior", "ib", "<u4").reshape(-1, 3).astype(np.int64)
HM = head("hurt"); HIB = raw("hurt", "ib", "<u4").reshape(-1, 3).astype(np.int64); EXTRA = raw("hurt", "extra", np.uint8).reshape(-1, 20); MID = raw("hurt", "mid", "<u4").reshape(-1, 2).astype(np.int64); PART = raw("hurt", "part", np.uint8); ROOM = raw("hurt", "room", np.uint8); ROOM_IN = raw("hurt", "room_in", np.uint8)
N0 = len(VB); NODE = {n["name"]: n for n in META["nodes"]}; BODY = NODE["body"]; LO, SIZE = np.array(BODY["lo"]), np.array(BODY["size"])

def octd(e):
    x, y = e[:, 0].astype(float), e[:, 1].astype(float); z = 1 - abs(x) - abs(y); t = np.maximum(-z, 0); x = x + np.where(x >= 0, -t, t); y = y + np.where(y >= 0, -t, t); n = np.stack([x, y, z], 1); return n / np.linalg.norm(n, axis=1, keepdims=True)
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-20)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- shape
ID = dict(bumperF=1, bonnet=2, pod=3, mirrorL=4, mirrorR=5, bumperR=6, spoiler=7, scoop=8, skirtL=9, skirtR=10, aux0=19, aux1=20, aux2=21, aux3=22)
def bell(x, c, w): return np.exp(-((x - c) / w) ** 2)
def field(p):
    """Car space of the first car -> of the second: x to the right, y ahead, z up, metres."""
    x, y, z = p[:, 0].copy(), p[:, 1].copy(), p[:, 2].copy(); s, a = np.sign(x), abs(x) / .9; X, Y, Z = x.copy(), y.copy(), z.copy()
    # nose: round in the plan, leaning back in the profile, a low chin
    k = np.clip((y - 1.56) / .46, 0, 1.2) ** 1.3; Y -= k * (.20 * np.minimum(a, 1.05) ** 2.6 + .09 * ss(.42, .80, z)); X *= 1 - .035 * k; Y += .045 * k * (1 - ss(.26, .46, z))
    # narrow lamps that rise to the outside, the wings above them rise too
    f = ss(1.45, 1.80, y); Z += f * (-.36 * (z - .605) * bell(z, .605, .085) + .15 * np.maximum(a - .35, 0) ** 1.2 * ss(.46, .62, z) * (1 - ss(.72, 1.0, z)))
    # bonnet: a ridge on each side
    Z += .022 * bell(abs(x), .40, .13) * ss(.95, 1.15, y) * (1 - ss(1.75, 1.95, y)) * ss(.60, .70, z)
    # square arches
    for yw in (1.23, -1.23):
        r = np.hypot(y - yw, z - .325); q = bell(r, .41, .13) * ss(.62, .76, abs(x)) * ss(.24, .42, z) * (1 - ss(.86, 1.0, z)); X += s * .058 * q; Z += .030 * q * ss(.55, .72, z)
    # longer roof, steeper tail; the line under the windows climbs to the back
    Y -= .17 * ss(.98, 1.42, z) * ss(.85, 1.35, -y); Z += .085 * ss(.30, 1.20, -y) * bell(z, .93, .13)
    # tail: round corners, lamps rise to the outside
    t = ss(1.50, 1.84, -y); Y += .10 * t * np.minimum(a, 1.05) ** 2.5 * (1 - ss(1.0, 1.2, z)); Z += .09 * ss(1.45, 1.7, -y) * np.maximum(a - .4, 0) * ss(.52, .66, z) * (1 - ss(.80, 1.0, z))
    return np.stack([X, Y, Z], 1)
FOG = {0: (-.655, .425), 1: (-.545, .425), 2: (.545, .425), 3: (.655, .425)}; AUXX = (-.295, -.095, .095, .295)
def warp(p, part):
    q = field(p); part = part & 63
    m = part == ID["scoop"]; q[m] = np.stack([q[m, 0] * 1.35, -.13 + (q[m, 1] + .13) * 1.35, 1.468 + (q[m, 2] - 1.468) * 1.6], 1)
    m = part == ID["spoiler"]; q[m] = np.stack([q[m, 0] * 1.18, q[m, 1] + .02, q[m, 2] - .004], 1)
    # the four big lamps become two pairs of small ones in the bumper; the bar that bore them goes behind the grille
    near = np.argmin(abs(p[:, :1] - np.array(AUXX)), 1); m = (part >= 19) & (part <= 22) | (part == ID["pod"]); c = np.array([FOG[i] for i in range(4)])[near]; ax = np.array(AUXX)[near]
    g = np.stack([c[:, 0] + (p[:, 0] - ax) * .50, 1.905 - .20 * (abs(c[:, 0]) / .9) ** 2.6 + .055 + (p[:, 1] - 1.985) * .6, c[:, 1] + (p[:, 2] - .64) * .50], 1); return np.where(m[:, None], g, q)
def turned(p, n, t, part):
    """Normal and tangent follow the field: the normal with the inverse transpose of its slope."""
    e = 5e-4; J = np.stack([(warp(p + e * np.eye(3)[i], part) - warp(p - e * np.eye(3)[i], part)) / (2 * e) for i in range(3)], 2); det = np.linalg.det(J); bad = det < .08; J[bad] = np.eye(3)
    c = np.stack([np.cross(J[:, :, 1], J[:, :, 2]), np.cross(J[:, :, 2], J[:, :, 0]), np.cross(J[:, :, 0], J[:, :, 1])], 2); return unit(np.einsum("nij,nj->ni", c, n)), unit(np.einsum("nij,nj->ni", J, t)), int(bad.sum())

ALL = np.concatenate([VB, EXTRA]); isbody = np.zeros(len(ALL), bool); isbody[N0:] = True
for d in BODY["draws"]: isbody[np.unique(IB[d["first"] // 3:(d["first"] + d["count"]) // 3])] = True
OLD = ALL[:, :6].copy().view("<u2") / 65535 * SIZE + LO; NRM = octd(ALL[:, 8:12].copy().view("<i2") / 32767); TAN = octd(ALL[:, 12:14].copy().view("i1") / 127); UV = ALL[:, 16:20].copy().view("<u2") / 65535
base = np.asarray(Image.open(f"{CAR}/exterior_base.avif").convert("RGB")).astype(np.float32); ink = base[(UV[:, 1] * 4095).astype(int), (UV[:, 0] * 4095).astype(int)]; ox, oy, oz = OLD.T; light, red = ink.min(1) > 120, ink[:, 0] > 2 * ink[:, 1] + 20
badge = isbody & ((oy < -1.75) & (light | red) & ((ox > -.40) & (ox < -.26) & (oz > .73) & (oz < .77) | (ox > .28) & (ox < .38) & (oz > .69) & (oz < .77)) | (oy > 1.86) & red & (ox > .22) & (ox < .46) & (oz > .57) & (oz < .70)); print("points of badges", int(badge.sum()))
PNEW, NNEW, TNEW = OLD.copy(), NRM.copy(), TAN.copy(); b = isbody; PNEW[b] = warp(OLD[b], PART[:len(ALL)][b]); NNEW[b], TNEW[b], bad = turned(OLD[b], NRM[b], TAN[b], PART[:len(ALL)][b]); PNEW[badge, 1] -= .035 * np.sign(PNEW[badge, 1]); print("points", int(b.sum()), "with a fold", bad)

# ---------------------------------------------------------------- where every texel of the atlas is on the car
N = 4096; orm = np.asarray(Image.open(f"{CAR}/exterior_orm.avif").convert("RGB")).astype(np.float32) / 255
def raster(tri):
    """Number of the triangle at every texel and its weights, -1 = none."""
    T = np.full((N, N), -1, np.int32); W = np.zeros((N, N, 2), np.float32); q = UV[tri] * N - .5; lo = np.floor(q.min(1)).astype(int); wh = np.ceil(q.max(1)).astype(int) - lo + 1; big = np.maximum(wh[:, 0], wh[:, 1]); a = 1
    while a < N * 2:
        ids = np.where((big > a // 2) & (big <= a))[0]; step = max(1, 4_000_000 // (a * a))
        for i in range(0, len(ids), step):
            k = ids[i:i + step]; g = np.arange(a); gx = lo[k, 0][:, None, None] + g[None, None, :]; gy = lo[k, 1][:, None, None] + g[None, :, None]; A, B, C = q[k, 0], q[k, 1], q[k, 2]; D = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1]); D = np.where(abs(D) < 1e-9, 1e-9, D)[:, None, None]
            dx, dy = gx - A[:, 0][:, None, None], gy - A[:, 1][:, None, None]; w1 = (dx * (C[:, 1] - A[:, 1])[:, None, None] - dy * (C[:, 0] - A[:, 0])[:, None, None]) / D; w2 = (dy * (B[:, 0] - A[:, 0])[:, None, None] - dx * (B[:, 1] - A[:, 1])[:, None, None]) / D
            n, r, c = np.where((w1 >= -.02) & (w2 >= -.02) & (w1 + w2 <= 1.02)); X, Y = np.clip(lo[k[n], 0] + c, 0, N - 1), np.clip(lo[k[n], 1] + r, 0, N - 1); T[Y, X] = k[n]; W[Y, X, 0] = w1[n, r, c]; W[Y, X, 1] = w2[n, r, c]
        a *= 2
    return T, W
tri, kind = [], []
for n in META["nodes"]:
    for d in n["draws"]:
        if d.get("lod", 0) == 0: t = IB[d["first"] // 3:(d["first"] + d["count"]) // 3]; tri.append(t); kind.append(np.full(len(t), 1 if n["name"] == "body" and d["kind"] == "opaque" else 4 if d["name"] == "indicator" else 2 if n["name"].startswith("wheel") else 3 if n["name"].startswith("flap") else 0))
tri, kind = np.concatenate(tri), np.concatenate(kind); T, W = raster(tri); seen = T >= 0; print("texels in use %.3f" % seen.mean())
near = ndimage.distance_transform_edt(~seen, return_distances=False, return_indices=True); far = ndimage.distance_transform_edt(~seen) > 12; T, W = T[near[0], near[1]], W[near[0], near[1]]; T[far] = -1; del near
use = T >= 0; K = np.where(use, kind[T], 0)

# ---------------------------------------------------------------- paint: pictures in millimetres
def font(size): 
    for f in ("/System/Library/Fonts/Avenir Next Condensed.ttc",):
        for i in range(12):
            try:
                q = ImageFont.truetype(f, size, index=i)
                if q.getname()[1] == "Heavy": return q
            except OSError: break
    return ImageFont.load_default(size)
def words(im, text, at, size, color, slant=0.0):
    f = font(size); l, t, r, b2 = f.getbbox(text); m = Image.new("L", (r - l + 40 + int(abs(slant) * (b2 - t)), b2 - t + 8)); ImageDraw.Draw(m).text((4 - l, 4 - t), text, 255, f)
    if slant: m = m.transform(m.size, Image.AFFINE, (1, slant, -slant * m.height, 0, 1, 0), Image.BICUBIC)
    bx = m.getbbox(); m = m.crop(bx); im.paste(Image.new("RGB", m.size, color), (int(at[0] - m.width / 2), int(at[1] - m.height / 2)), m)
# side: u = y + 2.2 m (nose to the right), v = 1.7 m - z
def sideview(mirror):
    im = Image.new("RGB", (4400, 1700), YELLOW); d = ImageDraw.Draw(im); P = lambda y, z: ((y + 2.2) * 1000, (1.7 - z) * 1000); poly = lambda pts, c: d.polygon([P(*p) for p in pts], c)
    poly([(-2.2, 1.7), (-.36, 1.7), (-.62, 1.0), (-1.02, .60), (-1.10, .1), (-2.2, .1)], DARK)                                         # dark tail, its edge leans ahead
    poly([(-.36, 1.7), (-.29, 1.7), (-.55, 1.0), (-.95, .58), (-1.03, .1), (-1.10, .1), (-1.02, .60), (-.62, 1.0)], WHITE)
    poly([(-.23, 1.7), (-.19, 1.7), (-.45, 1.0), (-.85, .56), (-.93, .1), (-.97, .1), (-.89, .57), (-.49, 1.0)], DARK)
    poly([(-1.1, .1), (2.2, .1), (2.2, .30), (1.55, .33), (.55, .40), (-1.05, .36)], DARK); poly([(-1.04, .36), (.55, .40), (1.55, .33), (2.2, .30), (2.2, .32), (1.55, .355), (.55, .425), (-1.03, .385)], WHITE)
    [poly([(.70 - .03 * i, z), (.84 - .03 * i, z + .012), (.835 - .03 * i, z - .022), (.695 - .03 * i, z - .034)], DARK) for i, z in enumerate((.77, .71, .65, .59))]                                                                      # air outlet behind the front wheel
    def text(s, at, size, c, slant=0.0):
        if mirror: t = Image.new("RGB", im.size, (255, 0, 255)); words(t, s, (4400 - P(*at)[0], P(*at)[1]), size, c, slant); t = t.transpose(Image.FLIP_LEFT_RIGHT); m = Image.fromarray((np.abs(np.asarray(t).astype(int) - (255, 0, 255)).sum(2) > 60).astype(np.uint8) * 255); im.paste(t, (0, 0), m)
        else: words(im, s, P(*at), size, c, slant)
    d.rounded_rectangle([*P(-.30, .80), *P(.28, .43)], 26, WHITE); d.rounded_rectangle([*P(-.30, .80), *P(.28, .725)], 26, DARK); d.rectangle([*P(-.30, .75), *P(.28, .725)], DARK); text("TROLLVEI 84", (-.01, .763), 62, WHITE); text(NUMBER, (-.01, .575), 330, DARK)
    text(NAME, (-1.27, .815), 92, YELLOW, .2); return im
# top: u = x + 1 m, v = 2.2 m - y
def topview():
    im = Image.new("RGB", (2000, 4400), YELLOW); d = ImageDraw.Draw(im); P = lambda x, y: ((x + 1) * 1000, (2.2 - y) * 1000); poly = lambda pts, c: d.polygon([P(*p) for p in pts], c)
    poly([(-1, .45), (1, .45), (1, -2.2), (-1, -2.2)], DARK)
    for s in (-1, 1): poly([(s * .60, .75), (s * .30, .75), (s * .16, 2.2), (s * .34, 2.2)], DARK); poly([(s * .275, .75), (s * .245, .75), (s * .115, 2.2), (s * .14, 2.2)], WHITE)
    t = Image.new("RGB", (900, 700), DARK); words(t, NUMBER, (450, 350), 640, YELLOW); im.paste(t, tuple(int(v) for v in P(-.45, -.30))); return im
# front and back: u = x + 1 m, v = 1.7 m - z
def frontview():
    im = Image.new("RGB", (2000, 1700), YELLOW); d = ImageDraw.Draw(im); P = lambda x, z: ((x + 1) * 1000, (1.7 - z) * 1000); poly = lambda pts, c: d.polygon([P(*p) for p in pts], c)
    poly([(-1, .1), (1, .1), (1, .33), (.42, .47), (-.42, .47), (-1, .33)], DARK); poly([(-1, .33), (-.42, .47), (.42, .47), (1, .33), (1, .345), (.42, .487), (-.42, .487), (-1, .345)], WHITE); t = Image.new("RGB", (500, 90), YELLOW); words(t, NAME, (250, 45), 62, DARK, .2); im.paste(t.transpose(Image.FLIP_LEFT_RIGHT), tuple(int(v) for v in P(-.25, .557))); return im
def backview():
    im = Image.new("RGB", (2000, 1700), DARK); d = ImageDraw.Draw(im); P = lambda x, z: ((x + 1) * 1000, (1.7 - z) * 1000); d.rectangle([*P(-1, .545), *P(1, .43)], YELLOW); d.rectangle([*P(-1, .43), *P(1, .418)], WHITE); words(im, NAME + "  " + NUMBER, P(0, .488), 90, DARK, .2); words(im, NAME, P(-.27, .845), 88, YELLOW, .2); return im
def sample(im, u, v):
    a = np.asarray(im).astype(np.float32); h, w = a.shape[:2]; u, v = np.clip(u, 0, w - 1.01), np.clip(v, 0, h - 1.01); i, j = u.astype(int), v.astype(int); f, g = (u - i)[:, None], (v - j)[:, None]; return (a[j, i] * (1 - f) + a[j, i + 1] * f) * (1 - g) + (a[j + 1, i] * (1 - f) + a[j + 1, i + 1] * f) * g

out = base.copy(); coat, rough, metal = orm[..., 0], orm[..., 1], orm[..., 2]
Y, X = np.where((K == 1) & (coat > .16) & (metal < .4)); t = tri[T[Y, X]]; w = W[Y, X]; w = np.stack([1 - w.sum(1), w[:, 0], w[:, 1]], 1); p = np.einsum("nij,ni->nj", OLD[t], w)
m = ~((p[:, 1] < -1.766) & (abs(p[:, 0]) < .224) & (p[:, 2] > .664) & (p[:, 2] < .76)); Y, X, t, w = Y[m], X[m], t[m], w[m]                       # the number plate stays
p = np.einsum("nij,ni->nj", PNEW[t], w); n = unit(np.einsum("nij,ni->nj", NNEW[t], w)); col = np.zeros((len(p), 3), np.float32); an = abs(n); mm = 1000
flat = np.argmax(an * np.stack([np.ones(len(p)), np.where((p[:, 1] > 1.5) & (n[:, 1] > 0) | (p[:, 1] < -1.45) & (n[:, 1] < 0), 1.0, 0.0), np.full(len(p), .92)], 1), 1); m = (flat == 2) | ((n[:, 1] > .1) & (n[:, 2] > .45) & (p[:, 1] > .7)); top = m; col[m] = sample(topview(), (p[m, 0] + 1) * mm, (2.2 - p[m, 1]) * mm)
m = ~top & (flat == 0) & (p[:, 0] > 0); col[m] = sample(sideview(False), (p[m, 1] + 2.2) * mm, (1.7 - p[m, 2]) * mm); m = ~top & (flat == 0) & (p[:, 0] <= 0); col[m] = sample(sideview(True), (p[m, 1] + 2.2) * mm, (1.7 - p[m, 2]) * mm)
m = ~top & (flat == 1) & (n[:, 1] > 0); col[m] = sample(frontview(), (p[m, 0] + 1) * mm, (1.7 - p[m, 2]) * mm); m = ~top & (flat == 1) & (n[:, 1] <= 0); col[m] = sample(backview(), (p[m, 0] + 1) * mm, (1.7 - p[m, 2]) * mm)
part = PART[:len(ALL)][tri[T[Y, X], 0]] & 63; m = (part == 4) | (part == 5) | (part == 7) | (part == 8); col[m] = np.where((part[m] <= 5)[:, None], np.float32(DARK), np.float32(YELLOW))
clean = np.clip((coat[Y, X] - .16) / .72, 0, 1)[:, None] ** .8; mud = np.float32([84, 71, 56]); out[Y, X] = col * clean + mud * (1 - clean)
# rims, mud flaps, what is left of the old blue under the dirt
hsv = lambda a: (a.max(-1), a.max(-1) - a.min(-1))
v, c = hsv(base); m = (K == 2) & (c > 38) & (base[..., 0] > base[..., 2] * 1.35) & (metal + coat > .15); g = v[m][:, None]; out[m] = g * np.float32([1.02, 1.02, 1.0]) * .95
m = K == 3; g = base[m].mean(1, keepdims=True); out[m] = np.float32(DARK) * .9; m = (K == 1) & (coat <= .16) & (base[..., 2] > base[..., 0] + 14); out[m] = base[m].min(-1, keepdims=True); m = (K == 1) & (coat <= .16) & (base[..., 0] > 1.9 * base[..., 1]) & (c > 60); out[m] = base[m].mean(-1, keepdims=True) * .5
m = (K == 4) & (base[..., 0] > 1.3 * base[..., 2]); g = base[m].max(-1, keepdims=True); out[m] = g * np.float32([.62, .63, .66]); out = np.clip(out, 0, 255)      # clear corner lamps

# ---------------------------------------------------------------- new parts
class Kit:
    def __init__(self): self.v, self.n, self.t, self.c, self.part, self.faces = [], [], [], [], [], []
    def quad(self, q, color, part, cells=(1, 1)):
        """Four corners, seen against the clock from outside; cells: so that dents have something to bend."""
        q = np.array(q, float); nn = np.cross(q[1] - q[0], q[2] - q[0]) + np.cross(q[2] - q[0], q[3] - q[0]); l = np.linalg.norm(nn)
        if l < 1e-9: return
        nn /= l; a, b2 = cells; s, r = np.meshgrid(np.linspace(0, 1, a + 1), np.linspace(0, 1, b2 + 1)); s, r = s.ravel()[:, None], r.ravel()[:, None]; pts = (q[0] * (1 - s) + q[1] * s) * (1 - r) + (q[3] * (1 - s) + q[2] * s) * r; k = sum(len(x) for x in self.v); self.v.append(pts); self.n.append(np.tile(nn, (len(pts), 1))); self.t.append(np.tile(unit(q[1] - q[0]), (len(pts), 1))); self.c.append(np.full(len(pts), color)); self.part.append(np.full(len(pts), part))
        f = [[j * (a + 1) + i, j * (a + 1) + i + 1, (j + 1) * (a + 1) + i + 1, (j + 1) * (a + 1) + i] for j in range(b2) for i in range(a)]; self.faces.append((part, np.array([[g[0], g[1], g[2], g[0], g[2], g[3]] for g in f]).reshape(-1, 3) + k))
    def solid(self, rings, color, part, cap=True):
        """Closed rings of points (the same number in each), one behind the other; outside is found from the middle."""
        R = [np.array(r, float) for r in rings]; n = len(R[0])
        for A, B in zip(R[:-1], R[1:]):
            mid = (A.mean(0) + B.mean(0)) / 2
            for i in range(n):
                q = [A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]]; nn = np.cross(q[2] - q[0], q[3] - q[1]); q = q if np.dot(nn, np.mean(q, 0) - mid) > 0 else q[::-1]; self.quad(q, color, part, (1, 1))
        if cap:
            for r, o in ((R[0], R[0].mean(0) - R[1].mean(0)), (R[-1], R[-1].mean(0) - R[-2].mean(0))):
                m2 = n // 2
                for i in range(m2 - 1):
                    q = [r[i], r[i + 1], r[n - 2 - i], r[n - 1 - i]]; nn = np.cross(q[2] - q[0], q[3] - q[1]); self.quad(q if np.dot(nn, o) > 0 else q[::-1], color, part)
D_, Y_, W_ = 0, 1, 2; kit = Kit(); FRONT, REAR, WING, SL, SR = ID["bumperF"], ID["bumperR"], ID["spoiler"], ID["skirtL"], ID["skirtR"]
def plate(pts, axis, c, thick, color, part):
    """Flat outline (points in the two other axes) with a thickness along an axis. The outline runs along its upper edge and back along the lower one."""
    o = [i for i in range(3) if i != axis]; r = []
    for s in (-1, 1): a = np.zeros((len(pts), 3)); a[:, o] = pts; a[:, axis] = c + s * thick / 2; r.append(a)
    kit.solid(r, color, part)
# wing: two blades with a curved section between end plates, two necks
def blade(y, z, chord, tilt, half, color, n=14):
    t = np.linspace(0, 1, 9); up = .075 * np.sqrt(t) * (1 - t) * 2.4 - .16 * t * (1 - t); lo = -.030 * np.sqrt(t) * (1 - t) * 2.4 - .30 * t * (1 - t); q = np.concatenate([np.stack([t, up], 1), np.stack([t, lo], 1)[-2:0:-1]]); ca, sa = np.cos(tilt), np.sin(tilt); yy = y - (q[:, 0] * ca + q[:, 1] * sa) * chord; zz = z + (q[:, 0] * sa + q[:, 1] * ca) * chord
    q = np.stack([yy, zz], 1); kit.solid([np.column_stack([np.full(len(q), x), q]) for x in np.linspace(-half, half, n)], color, WING)
blade(-1.60, 1.560, .28, .14, .725, Y_); blade(-1.825, 1.618, .12, .48, .725, D_)
for s in (-1, 1):
    plate([(-1.56, 1.44), (-1.55, 1.575), (-1.66, 1.63), (-1.93, 1.705), (-1.95, 1.58), (-1.90, 1.45), (-1.80, 1.405), (-1.66, 1.405)], 0, s * .730, .014, D_, WING)
    plate([(-1.34, 1.462), (-1.50, 1.530), (-1.62, 1.575), (-1.75, 1.578), (-1.70, 1.520), (-1.58, 1.455)], 0, s * .33, .016, D_, WING)
# splitter along the round nose, with a fin at each end; two blades beside the lamps
xs = np.linspace(-.90, .90, 25); nose = lambda x: 2.075 - .235 * (abs(x) / .9) ** 2.6; kit.solid([[(x, nose(x), .198), (x, nose(x), .214), (x, 1.66, .226), (x, 1.66, .198)] for x in xs], D_, FRONT)
for s in (-1, 1):
    plate([(1.62, .205), (1.60, .33), (1.72, .345), (1.86, .225), (1.86, .205), (1.74, .200)], 0, s * .906, .014, D_, FRONT)
    kit.solid([[(s * .80, y, z), (s * .80, y, z + .012), (s * x1, y, z + .012), (s * x1, y, z)] for y, z, x1 in ((1.62, .490, .955), (1.70, .462, .945), (1.78, .440, .905), (1.85, .428, .845))], D_, FRONT)
# skirts and the diffuser
for s, prt in ((-1, SL), (1, SR)): kit.solid([[(s * .76, y, .205), (s * .76, y, .235), (s * x1, y, .228), (s * x1, y, .205)] for y, x1 in zip(np.linspace(-.82, .82, 17), .865 + .035 * np.cos(np.linspace(-1.2, 1.2, 17)))], D_, prt)
kit.solid([[(x, -1.60, .215), (x, -1.60, .232), (x, -1.90, .325), (x, -1.90, .308)] for x in np.linspace(-.60, .30, 13)], D_, REAR)
for x in (-.60, -.42, -.24, -.06, .12, .30): plate([(-1.58, .165), (-1.60, .235), (-1.90, .325), (-1.94, .315), (-1.94, .245), (-1.80, .175)], 0, x, .010, D_, REAR)

KV, KN, KT, KC, KP = np.concatenate(kit.v), np.concatenate(kit.n), np.concatenate(kit.t), np.concatenate(kit.c), np.concatenate(kit.part)
# one texel for every flat face: the right colour, the same side, open to the sky
prt = sum(np.asarray(Image.open(f"{CAR}/exterior_prt{k}.avif").convert("RGB")).astype(np.float32).mean(2) for k in range(8)) / 8 / 255
ys, xs2 = np.mgrid[8:N:16, 8:N:16]; ys, xs2 = ys.ravel(), xs2.ravel(); inner = ndimage.binary_erosion(seen, iterations=5); ok = (K[ys, xs2] == 1) & inner[ys, xs2]; ys, xs2 = ys[ok], xs2[ok]; t = tri[T[ys, xs2]]; w = W[ys, xs2]; w = np.stack([1 - w.sum(1), w[:, 0], w[:, 1]], 1); cp, cn, cc = np.einsum("nij,ni->nj", PNEW[t], w), unit(np.einsum("nij,ni->nj", NNEW[t], w)), out[ys, xs2]; light = prt[ys // 2, xs2 // 2]; calm = coat[ys, xs2]
key = np.round(np.column_stack([KN * 50, KC])).astype(int); faces, which = np.unique(key, axis=0, return_inverse=True); which = which.ravel(); KUV = np.zeros((len(KV), 2)); fit = []
for i in range(len(faces)):
    m = which == i; nn, c = KN[m][0], KC[m][0]; want = np.float32((DARK, YELLOW, WHITE)[c]); d = np.linalg.norm(cc - want, axis=1) / 60 ; score = 2.4 * (cn @ nn) - np.minimum(d, 4) + 1.2 * light + (.5 if c else -1.6) * calm; j = int(np.argmax(score)); fit.append(float(cn[j] @ nn)); KUV[m] = ((xs2[j] + .5) / N, (ys[j] + .5) / N)
print("new parts:", len(KV), "vertices,", sum(len(f) for _, f in kit.faces), "triangles, texels that look the same way: median %.2f, worst %.2f" % (np.median(fit), min(fit)))

# ---------------------------------------------------------------- write
lo = np.minimum(PNEW[isbody].min(0), KV.min(0)) - .002; size = np.maximum(PNEW[isbody].max(0), KV.max(0)) + .002 - lo; print("box", lo.round(3), (lo + size).round(3))
def pour(v, p, n, t): v = v.copy(); v[:, :6] = PK.unorm((p - lo) / size, 16).astype("<u2").view(np.uint8).reshape(-1, 6); v[:, 8:12] = PK.snorm(PK.oct_encode(n), 16).astype("<i2").view(np.uint8).reshape(-1, 4); v[:, 12:14] = PK.snorm(PK.oct_encode(t), 8).view(np.uint8).reshape(-1, 2); return v
NEW = ALL.copy(); NEW[isbody] = pour(ALL[isbody], PNEW[isbody], NNEW[isbody], TNEW[isbody]); kv = np.zeros((len(KV), 20), np.uint8); kv[:, 14] = 127; kv = pour(kv, KV, KN, KT); kv[:, 16:20] = PK.unorm(KUV, 16).astype("<u2").view(np.uint8).reshape(-1, 4)
BODY["lo"], BODY["size"] = [float(x) for x in lo], [float(x) for x in size]; NK = len(kv); KF = [(p, f + N0) for p, f in kit.faces]; kitall = np.concatenate([f for _, f in KF]); ib, at, done = [], 0, {}
for n in META["nodes"]:
    for d in n["draws"]:
        key = (d["first"], d["count"]); t = IB[d["first"] // 3:(d["first"] + d["count"]) // 3]
        if n is BODY and d["name"] in ("body_rest", "body_far"): t = np.concatenate([t, kitall])
        if key not in done: done[key] = (at, len(t) * 3); ib.append(t); at += len(t) * 3
        d["first"], d["count"] = done[key]
META["second"] = "made by pipeline/car2/build.py out of public/assets/car"
PK.write_pack(f"{WORK}/exterior.pack", META, dict(vb=np.concatenate([NEW[:N0], kv]), ib=np.concatenate(ib).astype(np.uint32)), dict(vb="vertex", ib="index"))
move = lambda a: np.where(a >= N0, a + NK, a); H, at = [], 0
for d in HM["draws"]:
    ps = [(p, HIB[f // 3:(f + c) // 3]) for p, f, c in d["parts"]]; ps = [(p, move(t)) for p, t in ps]
    if d["name"] in ("body_rest", "body_far"): ps += [(p, np.concatenate([f for q, f in KF if q == p])) for p in sorted({q for q, _ in KF})]
    d["first"], start, d["parts"] = at, at, []
    for p, t in ps: d["parts"].append([int(p), at, len(t) * 3]); H.append(t); at += len(t) * 3
    d["count"] = at - start
HM["base"] += NK; put = lambda a, v: np.concatenate([a[:N0], v, a[N0:]]).astype(np.uint8); assert int(HM["base"]) == N0 + NK + len(EXTRA) and MID.max() < len(PART)
arr = dict(ib=np.concatenate(H).astype(np.uint32), extra=NEW[N0:].reshape(-1), mid=move(MID).astype(np.uint32), part=put(PART, KP), room=put(ROOM, np.full(NK, 170)), room_in=put(ROOM_IN, np.full(NK, 170))); 
for k, t in (("cabin", np.uint8), ("cabin_in", np.uint8), ("cabin_ib", "<u4"), ("cabin_cut", "<u4")): arr[k] = raw("hurt", k, t)
arr["cabin_mid"] = raw("hurt", "cabin_mid", "<u4").reshape(-1, 2); PK.write_pack(f"{WORK}/hurt.pack", HM, arr, dict(ib="index", cabin_ib="index"))
for s in ("exterior", "hurt"): subprocess.run(["node", os.path.join(HERE, "../lib/squeeze.mjs"), f"{WORK}/{s}.pack", f"{OUT}/{s}.pack"], check=True, stdout=subprocess.DEVNULL)
im = Image.fromarray(out.round().astype(np.uint8)); im.save(f"{OUT}/exterior_base.avif", quality=70, speed=6); im.resize((1400, 1400)).save(f"{WORK}/base.png")
# the driver: red becomes yellow, the name of the first car goes from the helmet (light letters with red all round)
d = np.asarray(Image.open(f"{CAR}/driver_base.avif").convert("RGB")).astype(np.float32); red = (d[..., 0] > 1.7 * d[..., 1]) & (d[..., 0] > 1.6 * d[..., 2]) & (d[..., 0] > 60); q = red[::4, ::4]; full = ndimage.binary_closing(np.pad(q, 12), iterations=9)[12:-12, 12:-12]; room = np.repeat(np.repeat(full, 4, 0), 4, 1); full = ndimage.binary_dilation(room & (d.min(-1) > 80) & ~red, iterations=12) & room; small = lambda a: ndimage.zoom(ndimage.gaussian_filter(a[::8, ::8].astype(np.float32), 5), 8, order=1)[:N, :N]; around = small(d[..., 0] * (red & ~full)) / np.maximum(small(red & ~full), 1e-3); share = np.clip((d[..., 0] / (np.maximum(d[..., 1], d[..., 2]) + 1) - 1.15) / .8, 0, 1)[..., None]; share[full] = 1; tone = np.where(full, np.clip(around, 90, 215), d[..., 0])[..., None] / 170; d = d * (1 - share) + np.float32(YELLOW) * tone * share
drv = Image.fromarray(np.clip(d, 0, 255).round().astype(np.uint8)); drv.save(f"{OUT}/driver_base.avif", quality=66, speed=6); drv.resize((1400, 1400)).save(f"{WORK}/driver.png"); print({f: os.path.getsize(f"{OUT}/{f}") for f in sorted(os.listdir(OUT))})
