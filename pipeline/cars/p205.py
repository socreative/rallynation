"""LUTIN 16: the "Peugeot 205 Gti" of la_freizz (CC BY 4.0) as a small rally car. The parts of the model have no names, only a number. Lion, letters and the names of tyres, seats and brakes stay away; cage, lamps, plates, mud flaps and colours are ours."""
import numpy as np
from inks import Print, colour, edge
from lib import Along, RADIUS, TRACK

SOURCE = "Peugeot 205 Gti by la_freizz, CC BY 4.0, https://sketchfab.com/3d-models/peugeot-205-gti-b52c8e5e8070463ab1485039246f527c, changed by pipeline/cars"
SIZE = 1.8386; WIDE, HIGH, LIFT, GROUND = 1.07, 1.04, .045, -.371
side = lambda x: "L" if x < 0 else "R"
# number of the object -> its name here, its surface, the part that comes off with it (+ = left or right)
PLACES = {}
for name, surf, part, numbers in (
    ("panel", "cabin", 0, (0, 1, 2, 3, 4, 5, 6, 7, 8, 9)), ("floor", "cabin", 0, (10,)), ("rail", "cabin", 0, (13, 14, 15, 16, 17, 19, 20, 21, 22, 23, 24, 78)), ("seat", "cabin", 0, (18, 25)),
    ("door", "glass", "door+", (26, 30)), ("quarter", "glass", "quarter+", (27, 31)), ("rear", "glass", "rear", (28, 32)), ("windscreen", "glass", "windscreen", (29, 33)),
    ("slats", "trim", 0, (38, 39, 40, 41, 42, 61, 62, 63, 64, 65)), ("grille", "trim", 0, (43, 44, 45, 66, 67, 68)), ("knob", "trim", 0, (46, 69)), ("pipe", "under", 0, (91, 92)),
    ("mirror", "paint", "mirror+", (100, 124)), ("arm", "trim", "mirror+", (101, 123)), ("moulding", "trim", 0, (102, 129)), ("handle", "trim", 0, (103, 125)), ("arch", "trim", 0, (104, 105, 126, 127)),
    ("bumperF", "trim", "bumperF", (106, 128)), ("chin", "paint", "bumperF", (111, 134)), ("fog", "light", "bumperF", (113, 136)), ("skirt", "paint", "bumperR", (107, 130)), ("bumperR", "trim", "bumperR", (108, 131)), ("reflector", "light", "bumperR", (115, 138)),
    ("hatch", "paint", 0, (109, 132)), ("side", "paint", 0, (110, 133)), ("shell", "paint", 0, (112, 135)), ("bonnet", "paint", "bonnet", (120, 143)), ("back", "trim", 0, (117, 118, 119, 140, 141, 142)), ("tail", "light", "tail+", (114, 137)), ("head", "light", "head+", (116, 139))): PLACES.update({n: (name, surf, part) for n in numbers})
# the wheel in front on the right and on the left; the rear ones are the same
WHEEL = {58: ("tyre", "tyre", .0008), 60: ("rim", "rim", .0006), 88: ("cap", "rim", .0006), 57: ("disc", "brake", .001), 56: ("disc", "brake", .001), 59: ("caliper", "brake", .0015), 80: ("tyre", "tyre", .0008), 82: ("rim", "rim", .0006), 86: ("cap", "rim", .0006), 79: ("disc", "brake", .001), 77: ("disc", "brake", .001), 81: ("caliper", "brake", .0015)}


def build(s):
    along = Along(.6625 * SIZE, -.6755 * SIZE, arch=1.14, reach=.34, nose=1.0, tail=.95); print("door", round(along.door, 3))
    def fit(P, N): return np.stack([P[:, 0] * SIZE * WIDE, along(P[:, 1] * SIZE), (P[:, 2] - GROUND) * SIZE * HIGH + LIFT], 1), (lambda M: M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-20))(N / np.stack([np.full(len(P), WIDE), along.by(P[:, 1] * SIZE), np.full(len(P), HIGH)], 1))
    pic = {m: np.asarray(s.G.picture(s.G.g["materials"][m]["pbrMetallicRoughness"]["baseColorTexture"]["index"]).convert("RGB")).astype(int) for m in (0,)}
    def ink(mat, U, T): u = U[T].mean(1) % 1; h, w = pic[mat].shape[:2]; return pic[mat][(u[:, 1] * h).astype(int) % h, (u[:, 0] * w).astype(int) % w]
    for k, (_, mat, P, N, U, T) in enumerate(s.G.pieces()):
        if k in WHEEL:
            name, surf, error = WHEEL[k]; x = np.sign(P[:, 0].mean()); q = (P - [x * .388, .6625, -.219]) * [1.46, 2.138, 2.138] + [x * TRACK, 1.23, RADIUS]; t = s.thin(q, N, U, T, error); S = side(x).lower()
            if surf != "brake": s.put(q, N, U, t, surf, node="wheel_f" + S, src=mat, obj=name)
            else: s.put(q, N, U, t, surf, node="hub_f" + S, src=mat, obj=name); s.put(q - [0, 2.46, 0], N, U, t, surf, node="hub_r" + S, src=mat, obj=name)
            continue
        if k not in PLACES: continue
        name, surf, part = PLACES[k]; Q, M = fit(P, N); S = side(Q[:, 0].mean()); part = part.replace("+", S) if part else 0; a = dict(src=mat, obj=name, part=part); n = M[T].mean(1)
        if surf == "glass":                                                     # the panes are plates with two sides, the outer one is enough
            out = np.sign(Q[:, 0].mean()) * n[:, 0] if name in ("door", "quarter") else n[:, 1] + n[:, 2] if name == "windscreen" else n[:, 2] - n[:, 1]; s.put(Q, M, U, s.thin(Q, M, U, T[out > .3], .0004), "glass", kind="glass", name="glass_" + name + (S.lower() if name in ("door", "quarter") else ""), **a); continue
        t = s.thin(Q, M, U, T, dict(cabin=.0015, trim=.0005, under=.0015).get(surf, .00025), gaps=surf == "paint"); c = ink(mat, U, t) if mat == 0 else None
        if name == "mirror": k = (c[:, 0] > 80) & (M[t].mean(1)[:, 1] < -.5); s.put(Q, M, U, t[k], "mirror", kind="mirror", name="mirror_glass_" + S.lower(), **a); s.put(Q, M, U, t[~k], surf, **a)
        elif name == "head":
            amber = c[:, 2] < 90; s.put(Q, M, U, t[~amber], surf, kind="lamp", name="head", **a); s.put(Q, M, U, t[amber], surf, **{**a, "obj": "corner"}); t = t[~amber]; t = t[M[t].mean(1)[:, 1] > .3]; s.put(Q + M * .004, M, U, t, "glass", kind="glass", name="glass_head" + S.lower(), **a)
        elif name == "tail": near = abs(Q[t].mean(1)[:, 0]) < .655; [s.put(Q, M, U, t[k], surf, kind="lamp", name=nm, **a) for k, nm in ((near, "brake"), (~near, "rear"))]
        elif name == "fog": red = c[:, 0] > 100; s.put(Q, M, U, t[red], surf, **a); s.put(Q, M, U, t[~red], "trim", **{**a, "obj": "back"})
        else: s.put(Q, M, U, t, surf, **a)
    y, roof = -.47, 1.365
    for d in (-1, 1): s.tube([(d * .64, y, .42), (d * .625, y, .95), (d * .495, y, roof), (d * .505, .17, roof - .02), (d * .655, .74, .99), (d * .665, .77, .46)], .019, "cage"); s.tube([(d * .48, y, roof - .02), (d * .52, -1.25, .80)], .019, "cage"); s.tube([(d * .64, y, .82), (d * .665, .76, .56)], .017, "cage")
    s.tube([(-.495, y, roof), (.495, y, roof)], .019, "cage"); s.tube([(.505, .17, roof - .02), (-.505, .17, roof - .02)], .019, "cage"); s.tube([(-.495, y, roof), (.64, y, .50)], .017, "cage"); s.tube([(-.625, y, .92), (.625, y, .92)], .017, "cage")
    s.box((-.255, 1.882, .335), (.255, 1.892, .445), "plate", part="bumperF"); s.box((-.25, -1.852, .636), (.25, -1.842, .746), "plate")
    s.pod(1.985); s.flaps(rear=-1.62)
    return dict(source=SOURCE, ownCabin=dict(driver=[-.03, .39, .03], exhaust=[-.47, -1.84, .32]))


def goblin(r):
    """The face of the lutin: long ears, slanted eyes, a grin with teeth."""
    both = lambda f, l, **k: [f([(m * a, b) for a, b in l], r, **k) for m in (-1, 1)]; p = Print(2.2 * r, 1.6 * r)
    both(p.shape, [(.24, .28), (1.04, .52), (.66, .10), (.28, -.16)]); p.shape([(-.40, .20), (-.24, .46), (0, .54), (.24, .46), (.40, .20), (.37, -.10), (.20, -.46), (0, -.64), (-.20, -.46), (-.37, -.10)], r); both(p.shape, [(.44, .22), (.84, .40), (.60, .14), (.44, .04)], value=0)
    both(p.shape, [(.07, .06), (.31, .26), (.29, .02), (.15, -.02)], value=0); p.shape([(0, .06), (.05, -.10), (-.05, -.10)], r, value=0); p.shape([(-.30, -.12), (-.14, -.21), (0, -.23), (.14, -.21), (.30, -.12), (.17, -.34), (0, -.44), (-.17, -.34)], r, value=0)
    [p.shape([(a - .055, -.12 - .11 * (1 - abs(a) / .3) + .02), (a + .055, -.12 - .11 * (1 - abs(a) / .3) + .02), (a, -.33 + .25 * abs(a))], r) for a in (-.18, -.06, .06, .18)]; return p


def colours(q):
    LIME, PLUM, WHITE, PINK, AMBER, INK = (colour(h) for h in ("#a3c616", "#2b1442", "#efece2", "#ee3f86", "#f3b81c", "#170b22")); HEAVY = ("/System/Library/Fonts/Avenir Next Condensed.ttc", 9); FUTURA = ("/System/Library/Fonts/Supplemental/Futura.ttc", 4)
    x, y, z = q.p.T; ax = abs(x); n = q.n; skin = q.is_("paint") & ~(q.of("chin") & (q.was[:, 2] < .02)); flank = abs(n[:, 0]) > .5; m = lambda v: edge(v)[:, None]; full = lambda c: np.broadcast_to(np.float32(c), (len(x), 3)).copy(); q.relief[:] = np.where(q.of("tyre") & (abs(n[:, 0]) < .5) | q.of("panel", "floor"), 1, 0)
    # ---- paint: lime, and out of the dark below grow teeth that lean back; round nose and tail they go on
    frame = q.of("shell") & (y < -1.62) & (ax < .81) & (abs(z - .69) < .095) & (n[:, 1] < .3) & ~(flank & (ax > .79)); skin &= ~frame; way = np.where(flank, -y, np.where(y > 0, -1.82 - .8 * ax, 1.80 + .8 * (.80 - ax))); lean = (way + .55 * (z - .60)) / .205; tooth = abs((lean % 1) - .5) * 2; grow = .055 + .085 * np.clip((way + 1.6) / 3.2, 0, 1); s = z - (.615 + grow * (1 - tooth) * 1.6); far = 1 / np.sqrt(1 + (2 * 1.6 * grow / .205) ** 2); d = np.where(q.of("hatch") | q.of("bonnet") & ~flank, 1, s * far)
    c = full(LIME); w = m(.030 - d); c = c * (1 - w) + PINK * w; w = m(.018 - d); c = c * (1 - w) + PLUM * w; c = np.where((q.of("mirror"))[:, None], PINK, c)
    band = q.of("bonnet", "shell", "hatch") & (n[:, 2] > .35) & (z > .72) & ((y > 0) | (z > 1.2))
    for a, b, ink in ((.205, .190, PINK), (.180, -1, PLUM)): w = m(a - ax) * m(ax - b) * band[:, None]; c = c * (1 - w) + ink * w      # stripe over bonnet, roof and hatch
    # ---- what stands on it. On the left side one reads from the nose to the tail, on the right the other way round
    at = lambda c0: np.where(x < 0, -(y - c0), y - c0)
    def stamp(pr, ink, u, v, where): nonlocal c; a = np.zeros(len(u), np.float32); a[where] = pr.at(u[where], v[where]); a = a[:, None]; c = c * (1 - a) + np.asarray(ink, np.float32) * a
    def disc(u, v, r, where, high): nonlocal c; d = np.hypot(u, v); a = (edge(r * 1.07 - d) * where)[:, None]; c = c * (1 - a) + PLUM * a; a = (edge(r - d) * where)[:, None]; c = c * (1 - a) + WHITE * a; stamp(Print(2 * r, 2 * r).text("16", FUTURA[0], high, 0, 0, index=FUTURA[1], wide=1.1), PLUM, u, v, where)
    door = flank & q.of("side", "shell"); disc(at(.13), z - .768, .140, door, .142); stamp(goblin(.155), PLUM, at(-1.17), z - .965, flank & q.of("shell")); stamp(Print(.60, .16).text("LUTIN", HEAVY[0], .085, index=HEAVY[1], wide=1.3, room=.46), PLUM, at(1.24), z - .800, flank & q.of("shell", "bonnet"))
    disc(x, y + .42, .27, (n[:, 2] > .8) & (z > 1.36) & q.of("shell"), .27); stamp(goblin(.155), LIME, -x, 1.42 - y, (n[:, 2] > .5) & q.of("bonnet"))
    tail = (n[:, 1] < -.2) & q.of("hatch"); stamp(Print(1.2, .16).text("LUTIN 16", HEAVY[0], .066, index=HEAVY[1], wide=1.5), PLUM, x, z - .860, tail); stamp(Print(1.2, .16).text("RALLY NATION", HEAVY[0], .056, index=HEAVY[1], wide=1.5), LIME, x, z - .425, (n[:, 1] < -.5) & q.of("skirt"))
    q.c = np.where(skin[:, None], c, q.c).astype(np.float32); q.coat = np.where(skin, .92, 0).astype(np.float32); q.rough = np.where(skin, .40, np.clip(q.rough, .30, 1)).astype(np.float32); q.metal = np.zeros(len(x), np.float32)
    # ---- everything else
    def give(k, c=None, coat=None, rough=None, metal=None):
        if c is not None: q.c[k] = c
        if coat is not None: q.coat[k] = coat
        if rough is not None: q.rough[k] = rough
        if metal is not None: q.metal[k] = metal
    black = (.013, .013, .014); stripe = np.clip((q.was[:, 0] - 4 * q.was[:, 1]) / .5, 0, 1) * q.of("bumperF", "bumperR", "moulding"); give(q.is_("trim") | q.is_("paint") & ~skin, black, 0, .60); give(stripe > .5, PINK, .4, .40); give(q.is_("under"), (.36, .34, .32), 0, .36, .9); give(q.is_("tyre"), (.016, .016, .017), 0, .92)
    give(q.is_("rim"), WHITE * .92, .45, .36); give(q.of("cap"), LIME, .5, .4); give(q.of("disc"), (.30, .29, .28), 0, .36, .9); give(q.of("caliper"), PINK * .8, .3, .45); give(q.is_("cage"), WHITE * .95, .6, .4); give(q.is_("mirror"), (.85, .86, .87), 0, .05, 1); give(q.is_("flap"), PINK * .85, 0, .6); give(q.is_("new"), black, .5, .38)
    seat = q.of("seat"); cloth = np.clip(q.was[:, 0] / .6, 0, 1); cabin = q.is_("cabin"); q.c[cabin] = np.minimum(q.was[cabin].max(1), .06)[:, None] * np.float32([.55, .55, .58]); q.c[seat] = (np.float32([.012, .010, .016]) + LIME * .55 * cloth[:, None])[seat]; give(cabin, None, 0, .75, 0)
    # ---- lamps: ribs in the glass; French, so those for the night are yellow
    rib = (.80 + .20 * np.cos(np.where(flank, y, x) * 2 * np.pi / .0095))[:, None]; hx, hz = (ax - .553) / .125, (z - .676) / .075; bowl = np.clip(1.05 - .5 * (hx ** 2 + hz ** 2), .35, 1)[:, None] * (1 - .5 * edge(.020 - np.hypot(ax - .553, z - .672)))[:, None]
    for name, ink in (("head", np.float32([.74, .75, .74]) * bowl), ("corner", (.72, .24, .012)), ("tail", (.42, .010, .008)), ("fog", AMBER * .9), ("reflector", (.36, .010, .008))): k = q.of(name) & q.is_("light"); give(k, (np.float32(ink) * rib)[k], 1, .20, 0)
    amber = q.of("tail") & (ax > .655) & (z < .698); give(amber, (np.float32([.70, .20, .012]) * rib)[amber])
    spot = q.is_("light") & (q.src < 0); r = np.hypot(np.minimum(abs(ax - .0975), abs(ax - .292)), z - .6395); give(spot, AMBER * ((1.0 - 60 * r ** 2) * (.86 + .14 * np.cos(x * 2 * np.pi / .0085)) * (1 - .55 * edge(.013 - r)))[spot][:, None], 1, .10, 0)
    red = q.of("tail") & ~amber; q.glow[red] = np.float32([1.0, .035, .012]) * np.where(q.called("rear")[red], .62, 1)[:, None]
    # ---- plates: the name of the car
    mix = lambda c, k: np.copyto(q.c, q.c * (1 - k[:, None]) + np.asarray(c, np.float32) * k[:, None]); pl = q.is_("plate"); front = y > 0; u = np.where(front, -x, x); v = z - np.where(front, .390, .691); w = np.where(front, .255, .25); give(pl, (.80, .79, .74), .5, .35); r = Print(.60, .14).text("LUTIN 16", FUTURA[0], .058, .02, 0, index=FUTURA[1], wide=1.05); a = np.zeros(len(x), np.float32); a[pl] = r.at(u[pl], v[pl]); mix(INK, a); mix(PINK, edge(-w + .042 - u) * pl); mix(INK, edge(np.maximum(abs(u) - w + .006, abs(v) - .055 + .006)) * pl)
    # ---- a strip across the top of the windscreen
    pane = q.called("glass_windscreen"); q.cover = np.where(pane, edge(z - 1.300), 0); r = Print(1.2, .16).text("RALLY NATION", HEAVY[0], .064, index=HEAVY[1], wide=1.5, room=.95); a = np.zeros(len(x), np.float32); a[pane] = r.at(-x[pane], ((z - 1.338) * 1.6)[pane]); q.c[pane] = PLUM; mix(LIME, a)
