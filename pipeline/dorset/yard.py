"""What stands in a quarry: an arch of rock over the cutting, old galleries where the good beds were followed into the wall, stacks of cut blocks and rows of them along every drop, dry stone walls on the plateau, a derrick, an excavator, a dumper and two containers. Places: YARD in the numbers of the road (roads/winspit.py). things.py puts all of it into props.pack, among the solids and into the shadows.

Colours are those of things.py, 12 bits; above them stands the material (props.wgsl, painted()): ROCK in beds and joints like the walls of the pit, CUT blocks with the marks of the drill, DRY walls laid by hand, METAL."""
import numpy as np
import route as R
import env_build as E
import solids as SO
from things import Shape, T, WOOD, OLD
from nets import surface
CUT, DRY, ROCK, METAL = (k << 12 for k in (1, 2, 3, 4)); N = getattr(R._N, "YARD", None); RELIEF = E.RELIEF; WHITE, GREY, BROWN = 0xEEE | CUT, 0xDDC | CUT, 0xEED | CUT; YELLOW, BLACK, STEEL, GLASS = 0xEA2 | METAL, 0x333 | METAL, 0x887 | METAL, 0x235 | METAL
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def axes(s, d=0.0):
    """Place beside the road, and there: to the right, ahead, height of the ground."""
    p = R.xy(np.array([float(s)]), np.array([float(d)]))[0]; h = R.heading(np.array([float(s)]))[0]; return p, np.array([np.cos(h), -np.sin(h)]), np.array([np.sin(h), np.cos(h)]), h


def turned(h):
    """Matrix for a box: its y looks towards h."""
    c, s = np.cos(h), np.sin(h); return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])


# ---------------------------------------------------------------- rock
def rock(f, lo, step, dark, c=0xEEE):
    """The surface of a field as rock: normals of the points, darker inside by dark(points)."""
    f[0] = f[-1] = f[:, 0] = f[:, -1] = f[:, :, 0] = f[:, :, -1] = -1; P, F = surface(f, np.array(lo), step); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); n = np.zeros_like(P); [np.add.at(n, F[:, k], g) for k in range(3)]; one = lambda v: v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9); n = one(.30 * one(n)[F.ravel()] + .70 * np.repeat(one(g), 3, 0)); P = P[F.ravel()]          # broken stone: every triangle keeps its own face
    return P, n, np.full(len(P), c | ROCK), np.zeros((len(P), 2)), np.arange(len(P)).reshape(-1, 3), np.clip(dark(P), .06, 1)


def beds(z, seed):
    """How far each bed stands out of the wall, metres."""
    r = np.random.default_rng(seed).uniform(-.28, .28, 64); q = z / .85; i = np.floor(q).astype(int); u = np.clip((q - i - .8) / .2, 0, 1); return r[i % 64] * (1 - u) + r[(i + 1) % 64] * u


def arch(s, wide, seed=3):
    """The bed that the quarrymen left over their own way out: from wall to wall, flat on top, broken out below."""
    p, right, ahead, h = axes(s); z0 = float(np.interp(s, R.S, R.Z)); top = float(np.mean(E.height(R.xy(np.full(2, float(s)), np.array([-10.0, 10.0]))))) - z0 + .15; st = .42; ax = [np.arange(-11, 11 + st, st), np.arange(-wide / 2 - 1.6, wide / 2 + 1.6 + st, st), np.arange(-1, top + 1.5, st)]; X, Y, Z = np.meshgrid(*ax, indexing="ij")
    w = E.R.fbm(X / 2.6 + Y / 3.1, Z / 1.9 + Y / 5, 401 + seed, 3); half = wide / 2 * (1 + .10 * np.sin(X * .55 + 1) + .16 * np.abs(X) / 9) + beds(Z + .1 * X, seed) + .55 * w; under = top - 2.3 - .25 * np.sin(X * .8 + .6) - 5.4 * np.clip(np.abs(X + .2) / 7.2, 0, 1.2) ** 2.7 - .08 * Y + .35 * w; cap = top - .12 * np.abs(Y) ** 1.3 + .18 * w
    from scipy.ndimage import grey_dilation
    Q = (p + X[:, :, 0].reshape(-1, 1) * right + Y[:, :, 0].reshape(-1, 1) * ahead); G = grey_dilation(E.height(Q).reshape(X.shape[:2]) - z0, size=(3, 1))[:, :, None] - .3; f = np.minimum(np.minimum(half - np.abs(Y), cap - Z), np.maximum(Z - under, (G - Z) * .5 + .12 * w))        # its feet stand before the walls, down to the road
    P, n, c, uv, F, ao = rock(f, (ax[0][0], ax[1][0], ax[2][0]), st, lambda q: 1 - .55 * sst(top - 1.6, top - 2.6, q[:, 2]) * sst(wide / 2 + .3, wide / 2 - 1.4, np.abs(q[:, 1])), 0xCCB)                    # a darker shade: the shader lets the soil begin 3 m higher (props.wgsl)
    M = turned(h); return (P @ M.T + [*p, z0], n @ M.T, c, uv, F, ao), []


def gallery(x, y, turn, long, deep=5.2, high=3.3, over=3.0, seed=5):
    """Rooms in the foot of a wall, pillars between them. (x, y) = middle of the front, `turn` = where the front looks, degrees; it is as long as the wall behind it is straight."""
    a = np.radians(turn); out = np.array([np.sin(a), np.cos(a)]); side = np.array([out[1], -out[0]]); u = np.linspace(-long / 2, long / 2, 24)[:, None]; [x, y] = np.array([x, y]) + out * (deep + .5 - RELIEF.foot(np.array([x, y]) + u * side).min())         # its back stands before the wall everywhere
    z0 = float(E.height(np.array([[x, y]]) + out * 2)[0]); st = .5; ax = [np.arange(-long / 2 - 2, long / 2 + 2 + st, st), np.arange(-deep - 4.5, 2.0, st), np.arange(-1.5, high + over + 1.5, st)]; U, V, Z = np.meshgrid(*ax, indexing="ij"); r = np.random.default_rng(seed)
    w = E.R.fbm(U / 3.1 + V / 4, Z / 2.1 + V / 3, 421 + seed, 3); end = long / 2 - np.abs(U) + .4 * w; face = .15 * np.sin(U * .31) + beds(Z + .02 * U, seed) + .22 * w; roof = np.minimum(np.minimum(face - V, high + over + .15 * w + .02 * V - Z), np.minimum(Z - high - .16 * w - .10 * np.sin(U * .7), end)); body = np.minimum(roof, V + deep + 4)
    at = -long / 2; first = True
    while at < long / 2:
        k = r.uniform(1.1, 1.9) * (1.8 if first else 1); m = at + k; body = np.maximum(body, np.minimum(np.minimum(k + .22 * w - np.abs(U - m) + .22 * np.maximum(Z - high + 1, 0), np.minimum(face - .5 - V, V + deep + 4)), np.minimum(high + 1 - Z, 9.0))); at = m + k + r.uniform(4.2, 5.6); first = False
    back = np.minimum(np.minimum(-deep + .4 * w - V, V + deep + 4), np.minimum(high + 1 - Z, end)); f = np.maximum(body, back); P, n, c, uv, F, ao = rock(f, [q[0] for q in ax], st, lambda q: 1 - .93 * sst(high + .7, high - .3, q[:, 2]) * sst(-.2, -3.2, q[:, 1]))
    t = Shape(); g = np.array([(-long / 2, -deep - .4, .05), (long / 2, -deep - .4, .05), (long / 2, -.6, .05), (-long / 2, -.6, .05)]); m = 12                                         # its floor lies in the dark as well: strips from the back to the light
    for i in range(m): v0, v1 = (-deep - .4 + (deep + .1) * j / m for j in (i, i + 1)); t.flat([(-long / 2, v0, .06), (long / 2, v0, .06), (long / 2, v1, .06), (-long / 2, v1, .06)], 0xCCB | ROCK, (0, 0), [float(np.interp(v, [-deep, -2.5, -.4], [.07, .16, .75])) for v in (v0, v0, v1, v1)])
    Q = t.done(); W = lambda q: np.c_[np.array([x, y]) + q[:, :1] * side + q[:, 1:2] * out, z0 + q[:, 2]]; D = lambda q: np.c_[q[:, :1] * side + q[:, 1:2] * out, q[:, 2]]; flip = lambda F: F
    shapes = [(W(P), D(n), c, uv, F, ao), (W(Q[0]), D(Q[1]), Q[2], Q[3], Q[4], Q[5])]; u = np.arange(-long / 2, long / 2 + .1, 1.6); rows = [(*(np.array([x, y]) + side * k - out * .9), 1.0, z0 + 4, T["boulder"]) for k in u]; return shapes, rows


# ---------------------------------------------------------------- cut stone
def block(l, w, h, c, r):
    """One block with its corners a little off; u, v = metres along its faces."""
    t = Shape(); k = lambda: r.uniform(-.045, .045, 3); C = {(i, j, m): np.array([(i - .5) * l, (j - .5) * w, m * h]) + k() for i in (0, 1) for j in (0, 1) for m in (0, 1)}; drilled = r.random(3) < .55; o = r.uniform(.5, 5)
    for q, u, v, on in ((((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), l, h, drilled[0]), (((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)), l, h, drilled[1]), (((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), w, h, drilled[2]), (((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)), w, h, False), (((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), l, w, False)):
        t.flat([C[i] for i in q], c, [(o, 0), (o + u, 0), (o + u, v), (o, v)] if on else (0, 0), [.55 if i[2] == 0 else 1.0 for i in q])
    return t.done()


def lay(q, p, z, h):
    M = turned(h); return q[0] @ M.T + [*p, z], q[1] @ M.T, *q[2:]


def round_(p, h, l, w, z, r_=None):
    """Cylinders that fill the outline of a block."""
    f = np.array([np.sin(h), np.cos(h)]); g = np.array([f[1], -f[0]]); k = min(l, w) / 2; n = max(int(np.ceil(max(l, w) / (1.5 * k))), 1); a = (np.arange(n) - (n - 1) / 2) * ((max(l, w) - 2 * k) / max(n - 1, 1)); e = g if l >= w else f; return [(*(p + e * x), k * 1.06, z, T["boulder"]) for x in a]


def stack(s, d, turn, cols, rows, r):
    """Blocks in store: `cols` side by side, up to `rows` on top of each other, on bearers."""
    p, right, ahead, h = axes(s, d); h += np.radians(turn); f = np.array([np.sin(h), np.cos(h)]); g = np.array([f[1], -f[0]]); out, solid = [], []; l, w, hh = 2.3, 1.25, 1.15
    for i in range(cols):
        q = p + f * (i - (cols - 1) / 2) * (w + .22); z = float(E.height(q[None])[0]) - .03; n = max(1, rows - int(r.random() < .45) - int(r.random() < .2)); at = z
        for k in range(n): a, b, c = l * r.uniform(.82, 1.08), w * r.uniform(.86, 1.0), hh * r.uniform(.86, 1.06); out.append(lay(block(a, b, c, (WHITE, GREY, BROWN, WHITE)[int(r.integers(4))], r), q + g * r.normal(0, .10), at, h + r.normal(0, .025))); at += c + .02
        solid += round_(q, h, l, w, at)
    return out, solid


def row(a, b, d, step, r, lean=.0):
    """Blocks along a drop, one every `step` metres: nobody shall drive over the edge."""
    out, solid = [], []
    for s in np.arange(a, b + .1, step):
        q = d + r.normal(0, .12); p, right, ahead, h = axes(s + r.normal(0, .15), q); l, w, c = r.uniform(1.5, 2.1), r.uniform(.72, .95), r.uniform(.62, .88); t = h + np.pi / 2 + r.normal(0, .09); z = float(E.height((p + np.array([[0, 0], [.5, 0], [-.5, 0], [0, .5], [0, -.5]]))).min()) - .05; out.append(lay(block(l, w, c, (WHITE, GREY, WHITE, BROWN)[int(r.integers(4))], r), p, z, t)); solid += round_(p, t, l, w, max(z + c, float(E.height(p[None])[0]) + .5))
    return out, solid


def dry(a, b, d, r, gate=()):
    """A wall laid without mortar, as between all fields here: 1.05 m high, narrower towards the top, a row of upright stones on it."""
    step = 2.5; s = np.arange(a, b + .01, step); P = R.xy(s, np.full(len(s), float(d)) + .35 * np.sin(s / 23)); z = E.height(P); t = Shape(); solid = []; H, W0, W1 = 1.0, .33, .22
    for i in range(len(s) - 1):
        if any(g0 <= s[i] < g1 for g0, g1 in gate): continue
        p, q = P[i], P[i + 1]; e = (q - p) / np.linalg.norm(q - p); n = np.array([e[1], -e[0]]); l = np.linalg.norm(q - p); u = i * step % 12.5 + .5; at = lambda o, k, h: np.array([*((p if k == 0 else q) + n * o), z[i + k] + h]); fall = r.random() < .06; h0 = [H * (1 - .35 * fall), H]
        for sd in (1, -1): c = [at(sd * W0, 0, -.25), at(sd * W0, 1, -.25), at(sd * W1, 1, H), at(sd * W1, 0, H)]; c = c if sd < 0 else c[::-1]; v = [(u, 0), (u + l, 0), (u + l, H + .25), (u, H + .25)]; t.flat(c, 0xBBA | DRY, v if sd < 0 else v[::-1], [.6, .6, 1, 1] if sd < 0 else [1, 1, .6, .6])
        x = 0.0
        while x < l - .05:
            w = r.uniform(.13, .30); k = r.uniform(.14, .27); o = r.normal(0, .03); c = p + e * (x + w / 2); zz = z[i] + (z[i + 1] - z[i]) * (x + w / 2) / l + H - .02; lean = r.normal(0, .05); f = lambda m, c=c, zz=zz, o=o: np.c_[c + m[:, :1] * e + (m[:, 1:2] + o) * n, zz + m[:, 2] + m[:, 0] * lean]; t.box((-w * .47, -W1 * r.uniform(.85, 1.15), 0), (w * .47, W1 * r.uniform(.85, 1.15), k), int((0xBBA, 0xCCB, 0xAA9, 0xBB9)[int(r.integers(4))]) | CUT, None, .95, M=(lambda f: lambda m: f(m)[:, [0, 1, 2]])(f)); x += w
        for k in (.0, .5): solid.append((*(p * (1 - k) + q * k), .42, z[i] + 1.1, T["boulder"]))
    out = t.done(); g = np.cross(out[0][out[4][:, 1]] - out[0][out[4][:, 0]], out[0][out[4][:, 2]] - out[0][out[4][:, 0]]); wrong = (g * out[1][out[4][:, 0]]).sum(1) < 0; F = out[4].copy(); F[wrong] = F[wrong][:, ::-1]; return [(out[0], out[1], out[2], out[3], F, out[5])], solid


# ---------------------------------------------------------------- machines
def beam(t, a, b, w, c, h=None, grain=None):
    """A straight bar from a to b, w wide, h high."""
    a, b = np.array(a, float), np.array(b, float); y = b - a; l = np.linalg.norm(y); y /= l; x = np.cross(y, [0, 0, 1.0]); x = x / np.linalg.norm(x) if np.linalg.norm(x) > .05 else np.array([1.0, 0, 0]); z = np.cross(x, y); h = h or w; t.box((-w / 2, 0, -h / 2), (w / 2, l, h / 2), c, grain, .95, M=lambda q: a + q[:, :1] * x + q[:, 1:2] * y + q[:, 2:] * z, under=True)


def barrel(t, a, b, r, c, n=12):
    """A cylinder from a to b with its ends."""
    a, b = np.array(a, float), np.array(b, float); y = (b - a) / np.linalg.norm(b - a); x = np.cross(y, [0, 0, 1.0]); x = x / np.linalg.norm(x) if np.linalg.norm(x) > .05 else np.array([1.0, 0, 0]); z = np.cross(x, y); k = np.arange(n) * 2 * np.pi / n; e = np.cos(k)[:, None] * x + np.sin(k)[:, None] * z
    for i in range(n): j = (i + 1) % n; t.flat([a + r * e[i], b + r * e[i], b + r * e[j], a + r * e[j]], c)
    t.add(a + r * e, -y, c, (0, 0), [[0, i, i + 1] for i in range(1, n - 1)]); t.add(b + r * e, y, c, (0, 0), [[0, i + 1, i] for i in range(1, n - 1)])


def outward(q):
    """Turns every triangle so that it looks where its normal does."""
    P, n, c, uv, F, ao = q; g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); w = (g * n[F].sum(1)).sum(1) < 0; F = F.copy(); F[w] = F[w][:, ::-1]; return P, n, c, uv, F, ao


def derrick():
    """A crane of timber as they stood here for a hundred years: mast, jib, two stiff legs, ropes, a block of stone on the hook."""
    t = Shape(); top = 11.0; beam(t, (0, 0, 0), (0, 0, top), .42, OLD, grain=None); beam(t, (0, .3, 1.1), (0, 8.6, 9.6), .30, OLD)
    for x in (-6.2, 6.2): beam(t, (x, -6.2, .1), (0, -.1, top - .4), .30, OLD); beam(t, (x, -6.2, .15), (0, -.1, .15), .26, OLD)
    for a, b in (((0, .1, top), (0, 8.6, 9.7)), ((.12, .1, top - .3), (.12, 8.5, 9.6)), ((0, 8.6, 9.5), (0, 8.6, 3.0))): beam(t, a, b, .045, BLACK)
    barrel(t, (-.55, -.75, 1.1), (.55, -.75, 1.1), .34, STEEL); [t.box((x - .06, -1.15, 0), (x + .06, -.35, 1.5), OLD, None) for x in (-.6, .6)]; q = block(1.7, 1.0, .9, WHITE, np.random.default_rng(8)); t.add(q[0] + [0, 8.6, 1.6], q[1], q[2], q[3], q[4], q[5]); [beam(t, (x, 8.6, 2.45), (0, 8.6, 3.05), .04, BLACK) for x in (-.7, .7)]
    t.box((-1.1, -1.1, -.4), (1.1, 1.1, .12), GREY); return outward(t.done()), [(0, 0, 1.0, 3, "boulder"), (-6.2, -6.2, .4, 3, "log"), (6.2, -6.2, .4, 3, "log"), (0, 8.6, .9, 2.5, "boulder")]


def excavator():
    """On tracks, its bucket in the heap. Yellow like all of them, and nobody's in particular."""
    t = Shape(); M = lambda a: (lambda c, s: lambda q: q @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]))(np.cos(a), np.sin(a)); turn = M(.35)
    for x in (-1.25, 1.25):
        t.box((x - .30, -1.75, .10), (x + .30, 1.75, .88), BLACK, None, .8, under=True); t.box((x - .24, -2.05, .30), (x + .24, 2.05, .68), BLACK, None, .7, under=True); t.box((x - .31, -1.2, .36), (x + .31, 1.2, .62), STEEL, None, .7)
    t.box((-.95, -1.0, .5), (.95, 1.0, 1.05), BLACK, None, .5, under=True); t.box((-1.32, -2.25, 1.10), (1.32, 1.35, 1.95), YELLOW, None, .95, M=turn, under=True); t.box((-1.28, -2.35, 1.20), (1.28, -1.55, 2.30), YELLOW, None, 1, M=turn); t.box((-.2, -1.55, 1.95), (1.25, .2, 2.15), BLACK, None, 1, M=turn)
    t.box((-1.28, -.35, 1.95), (-.28, 1.30, 3.05), GLASS, None, 1, M=turn); t.box((-1.32, -.42, 3.05), (-.24, 1.36, 3.16), YELLOW, None, 1, M=turn)
    for x in (-1.30, -.26):
        for y in (-.38, 1.32): t.box((x - .05, y - .05, 1.95), (x + .05, y + .05, 3.08), YELLOW, None, 1, M=turn)
    V = lambda *p: turn(np.array([p], float))[0]; a, b, c, d = V(.25, 1.1, 1.75), V(.25, 3.3, 4.45), V(.25, 5.6, 4.25), V(.25, 6.5, 1.55)
    beam(t, a, b, .42, YELLOW, .62); beam(t, b, c, .40, YELLOW, .52); beam(t, c + (d - c) * -.16, d, .34, YELLOW, .46); beam(t, V(.25, 2.0, 1.75), V(.25, 3.4, 3.95), .15, STEEL); beam(t, V(.25, 3.6, 4.95), V(.25, 5.55, 4.85), .15, STEEL); beam(t, V(.25, 5.95, 3.8), V(.25, 6.7, 2.3), .10, STEEL)
    q = [V(.25 + x, 6.45 + y, 1.55 + z) for x in (-.62, .62) for y, z in ((0, .1), (.55, -.35), (.25, -1.15), (-.55, -1.05))]; n = lambda f: (lambda k: k / np.linalg.norm(k))(np.cross(q[f[1]] - q[f[0]], q[f[2]] - q[f[0]])); mid = np.mean(q, 0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)): p = np.array([q[i] for i in f]); w = p if n(f) @ (p.mean(0) - mid) > 0 else p[::-1]; t.flat(w, BLACK); t.flat(w[::-1] - (w.mean(0) - mid) * .03, BLACK, (0, 0), .5)
    return outward(t.done()), [(0, -1.2, 1.5, 3, "boulder"), (0, .9, 1.5, 3, "boulder"), (2.2, 5.9, .9, 2, "boulder")]


def dumper():
    """Six wheels and a skip full of stone."""
    t = Shape()
    for x in (-1.12, 1.12):
        for y in (-2.6, -1.1, 2.1): barrel(t, (x - .28, y, .78), (x + .28, y, .78), .78, BLACK, 14); barrel(t, (x - .30, y, .78), (x + .30, y, .78), .34, STEEL, 8)
    t.box((-.55, -3.4, .75), (.55, 3.3, 1.15), BLACK, None, .7, under=True); t.box((-1.2, 1.5, 1.15), (1.2, 3.5, 1.9), YELLOW, None, 1, under=True); t.box((-1.05, 1.55, 1.9), (1.05, 2.9, 2.95), GLASS); t.box((-1.12, 1.45, 2.95), (1.12, 3.0, 3.08), YELLOW)
    for x in (-1.05, 1.05):
        for y in (1.52, 2.9): t.box((x - .06, y - .06, 1.9), (x + .06, y + .06, 2.97), YELLOW)
    q = np.array([(-1.0, -3.3, 1.35), (1.0, -3.3, 1.35), (1.0, 1.2, 1.25), (-1.0, 1.2, 1.25), (-1.45, -4.0, 2.55), (1.45, -4.0, 2.55), (1.45, 1.35, 2.75), (-1.45, 1.35, 2.75)]); mid = q.mean(0)
    for f in ((0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): p = q[list(f)]; g = np.cross(p[1] - p[0], p[2] - p[0]); p = p if g @ (p.mean(0) - mid) > 0 else p[::-1]; t.flat(p, YELLOW, (0, 0), .9)
    m = 7; u, v = np.meshgrid(np.linspace(-1.4, 1.4, m), np.linspace(-3.9, 1.3, m), indexing="ij"); r = np.random.default_rng(3); z = 2.5 + .75 * (1 - (u / 1.5) ** 2) * (1 - ((v + 1.3) / 2.8) ** 2) + r.normal(0, .10, u.shape); G = np.stack([u, v, z], -1)
    for i in range(m - 1):
        for j in range(m - 1): t.flat([G[i, j], G[i + 1, j], G[i + 1, j + 1]], WHITE); t.flat([G[i, j], G[i + 1, j + 1], G[i, j + 1]], WHITE)
    return outward(t.done()), [(0, -2.4, 1.5, 3, "boulder"), (0, 0, 1.5, 3, "boulder"), (0, 2.3, 1.5, 3, "boulder")]


def container(c):
    """Six metres of folded sheet, a door at one end."""
    t = Shape(); l, w, h = 6.06, 2.44, 2.59; c |= METAL; n = 22; e = .035
    for s in (-1, 1):                                                                                             # long sides in folds
        y = np.linspace(-l / 2 + .12, l / 2 - .12, n * 4 + 1); x = s * (w / 2 - np.tile([0, 0, e, e], n + 1)[:n * 4 + 1])
        for i in range(n * 4): t.flat([(x[i], y[i], .16), (x[i + 1], y[i + 1], .16), (x[i + 1], y[i + 1], h - .1), (x[i], y[i], h - .1)][::s], c, (0, 0), [.6, .6, 1, 1][::s])
        for yy in (-l / 2 + .06, l / 2 - .06): t.box((s * w / 2 - .08, yy - .06, 0), (s * w / 2 + .08 * (s < 0) - .0, yy + .06, h), c)
        t.box((min(s * w / 2, s * (w / 2 - .1)), -l / 2, 0), (max(s * w / 2, s * (w / 2 - .1)), l / 2, .16), c, None, .6); t.box((min(s * w / 2, s * (w / 2 - .1)), -l / 2, h - .1), (max(s * w / 2, s * (w / 2 - .1)), l / 2, h), c)
    t.box((-w / 2 + .05, -l / 2 + .04, .1), (w / 2 - .05, l / 2 - .04, h - .02), c); [t.box((x - .02, -l / 2 - .02, .2), (x + .02, -l / 2 + .05, h - .15), STEEL) for x in (-.75, -.35, .35, .75)]; t.box((-.012, -l / 2 + .02, .16), (.012, -l / 2 + .045, h - .1), BLACK)
    return outward(t.done()), [(0, y, 1.24, h, "log") for y in (-2, -.7, .7, 2)]


MACHINES = dict(derrick=derrick, excavator=excavator, dumper=dumper, blue=lambda: container(0x367), rust=lambda: container(0xA53))


def places():
    """Like things.places(): shapes that already stand in the world, and the cylinders that a car hits."""
    out, rows = [], []; r = np.random.default_rng(14); at = lambda name, q: [out.append((x, None, (0, 0, 0), name)) for x in q]
    for s, wide in N.get("ARCH", []): q, w = arch(s, wide); at("arch", [q]); rows += w
    for i, q in enumerate(N.get("GALLERIES", [])): p, w = gallery(*q, seed=5 + i); at("gallery", p); rows += w
    for q in N.get("STACKS", []): p, w = stack(*q, r); at("blocks", p); rows += w
    for q in N.get("ROWS", []): p, w = row(*q, r); at("blocks", p); rows += w
    for a, b, d, *g in N.get("WALLS", []): p, w = dry(a, b, d, r, *g); at("wall", p); rows += w
    for name, x, y, turn in N.get("MACHINES", []):
        q, w = MACHINES[name](); h = np.radians(turn); p = np.array([x, y], float); f = np.array([np.sin(h), np.cos(h)]); g = np.array([f[1], -f[0]]); z = float(E.height(p[None])[0]); at(name, [lay(q, p, z, h)]); rows += [(*(p + g * a + f * b), k, z + top, T[kind]) for a, b, k, top, kind in w]
    return out, rows


def wall():
    """Where the road runs in a cutting, its rock stands five metres from the middle: a row of cylinders at the foot of everything steep."""
    s = np.arange(2, R.L, 1.5); d = np.arange(4.6, 34, .4); a, b = np.meshgrid(s, d, indexing="ij"); out = []
    for side in (-1, 1):
        z = E.height(R.xy(a.ravel(), side * b.ravel())).reshape(a.shape); up = np.zeros(a.shape, bool); up[:, :-3] = (z[:, 3:] - z[:, :-3] > 1.25); flat = np.abs(z - z[:, :1]) < 6; up &= flat; k = np.nonzero(up.any(1))[0]
        if len(k): q = b[k, up[k].argmax(1)] + 1.45; p = R.xy(s[k], side * q); out += [(*x, .95, max(y + 4, h + 3.5), T["boulder"]) for x, y, h in zip(p, z[k, 0], E.height(p))]
    return out
