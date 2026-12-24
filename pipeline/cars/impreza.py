"""KAZE GT: the "Subaru Impreza WRX 1996" of Mac CGI (CC BY 4.0) as a rally car. The model has black windows and nothing behind them: seats, dashboard and floor are those of the Sierra (sierra.py, by TheTallOne). Badges and letters are gone, cage, lamps, mud flaps and colours are ours."""
import numpy as np
from inks import Print, colour, edge
from lib import Along, lumps, RADIUS, TRACK
import sierra

SOURCE = "Subaru Impreza WRX 1996 by Mac CGI, CC BY 4.0, https://sketchfab.com/3d-models/subaru-impreza-wrx-1996-0f780b0178e94ab294be62e5bd2fc07e, seats and dashboard: " + sierra.SOURCE.replace(", changed by pipeline/cars", "") + ", both changed by pipeline/cars"
SIZE = .72; WIDE, HIGH, LIFT = 1.05, 1.045, .032
side = lambda x: "L" if x < 0 else "R"
# number of the material -> what it is here; what is not in the list stays away: bulbs, chrome behind coloured glass, badge and letters
SKIN = {0: "paint", 4: "trim", 10: "pipe", 11: "trim", 12: "lamp", 13: "lamp", 15: "trim", 16: "trim", 19: "under", 27: "mirror", 28: "trim"}


def build(s):
    along = Along(1.815 * SIZE, -1.695 * SIZE, arch=1.10, reach=.33, nose=.93, tail=.93); print("door", round(along.door, 3)); W = np.array([WIDE, 1, HIGH])
    def fit(P, N): P = P * SIZE; Q = np.stack([P[:, 0] * WIDE, along(P[:, 1]), P[:, 2] * HIGH + LIFT], 1); M = N / np.stack([np.full(len(P), WIDE), along.by(P[:, 1]), np.full(len(P), HIGH)], 1); return Q, M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-20)
    shell = []
    for obj, mat, P, N, U, T in s.G.pieces():
        o = obj.rsplit("_", 1)[0]
        if mat in (30, 31, 32, 33, 34, 35):                                     # wheels: those in front, the rear ones are the same
            if P[:, 1].mean() < 0: continue
            x = np.sign(P[:, 0].mean()); q = (P - [x * .995, 1.815, .412]) * [.70, .80, .80] + [x * TRACK, 1.23, RADIUS]; S = side(x).lower()
            surf, e = {30: ("tyre", .0012), 31: ("tyre", .0008), 32: ("rim", .0006), 33: ("rim", .0008), 34: ("brake", .0015), 35: ("trim", .0015)}[mat]; T = s.thin(q, N, U, T, e)
            if mat < 34: s.put(q, N, U, T, surf, node="wheel_f" + S, src=mat, obj=f"wheel{mat}")
            else: s.put(q, N, U, T, surf, node="hub_f" + S, src=mat, obj=f"wheel{mat}"); s.put(q - [0, 2.46, 0], N, U, T, surf, node="hub_r" + S, src=mat, obj=f"wheel{mat}")
            continue
        if o in ("Circle.017", "Plane.051", "Plane.035", "Plane.034", "Circle.015", "Circle.019") and not (o == "Circle.019" and mat == 17) or mat in (2, 3, 5, 6, 7, 8, 9, 14, 18, 20, 21, 22, 25, 36): continue
        if o in ("Plane.019", "Plane.017") and mat == 24: continue              # black sheet behind the glass
        Q, M = fit(P, N); L = lumps(Q, T); n = L.max() + 1; lo = np.array([Q[T[L == i]].min((0, 1)) for i in range(n)]); hi = np.array([Q[T[L == i]].max((0, 1)) for i in range(n)]); c = (lo + hi) / 2
        for i in range(n):
            t = T[L == i]; S = side(c[i, 0]); a = dict(src=mat, obj=o); surf = SKIN.get(mat); err = .0003
            if mat == 23:
                nm, p = {"Plane.018": ("door", None), "Plane.015": ("door", "door"), "Plane.019": ("windscreen", "windscreen"), "Plane.017": ("rear", "rear")}[o]
                if o == "Plane.018": nm, p = "quarter", "quarter"               # the panes of the rear doors
                e = "" if nm in ("windscreen", "rear") else S; surf = "glass"; a.update(kind="glass", name="glass_" + nm + e.lower(), part=p + e)
            elif mat == 17 and o == "Circle.019": surf = "light"; a.update(part="bumperF")                       # fog lamps
            elif mat == 17: surf = "glass"; a.update(kind="glass", name="glass_head" + S.lower(), part="head" + S)
            elif mat in (12, 13): a.update(kind="lamp", name="head", part="head" + S)
            elif mat in (1, 26, 29): surf = "light"; a.update(dict(kind="lamp", name="brake" if o == "Plane.016" or mat == 26 and abs(c[i, 0]) < .5 else "rear", part=0 if o == "Plane.016" else "tail" + S) if c[i, 1] < -1 else dict(part="bumperF" if c[i, 1] > 1.6 else 0))
            elif mat == 27: a.update(kind="mirror", name="mirror_glass_" + S.lower(), part="mirror" + S)
            elif o == "Plane.032": a.update(part="bonnet")
            elif o == "Plane.016": a.update(part="spoiler")
            elif o == "Plane.014": a.update(part="mirror" + S)
            elif o in ("Plane.024", "Plane.006", "Plane.005") or o == "Plane" and c[i, 1] > 1.6 and c[i, 2] < .56: a.update(part="bumperF" if c[i, 1] > 0 else "bumperR")
            if surf is None: print("without a place:", obj, mat, len(t)); continue
            if surf == "pipe": surf = "under"
            t = s.thin(Q, M, U, t, .0015 if surf in ("under", "trim") else err, gaps=o in ("Plane", "Plane.027", "Plane.028", "Plane.032"))
            if o == "Plane" and mat == 0 and i == np.argmax(np.bincount(L)):     # one piece from bumper to bumper: the ends come off, cut where the lights sit
                m = Q[t].mean(1); front, back = (m[:, 1] > 1.62) & (m[:, 2] < .62), (m[:, 1] < -1.70) & (m[:, 2] < .66); s.put(Q, M, U, t[front], surf, **{**a, "part": "bumperF"}); s.put(Q, M, U, t[back], surf, **{**a, "part": "bumperR"}); t = t[~front & ~back]; shell.append((Q, M, t))
            elif o in ("Plane.028", "Plane.027") and mat == 0: shell.append((Q, M, t))
            s.put(Q, M, U, t, surf, **a)
    for Q, M, t in shell:                                                       # the inside of the skin, dark: without it one would look through the car
        t = s.thin(Q, M, np.zeros((len(Q), 2)), t, .006); m = Q[t].mean(1); k = (abs(m[:, 1]) < 1.75) & (m[:, 2] > .30); s.put(Q - M * .012, -M, None, t[k][:, ::-1], "under", obj="inside")
    p = [(-.60, -.93, .955), (.60, -.93, .955), (.56, -1.60, 1.03), (-.56, -1.60, 1.03)]; s.faces([p, [(-.66, -.93, .33), (.66, -.93, .33), (.60, -.93, .955), (-.60, -.93, .955)]], "cabin", obj="shelf")   # parcel shelf and bulkhead: nobody looks into the boot
    sierra.inside(s, dy=.165, dz=-.02, wide=1.0)
    y, roof = -.47, 1.355
    for d in (-1, 1): s.tube([(d * .62, y, .42), (d * .605, y, .95), (d * .485, y, roof), (d * .50, .20, roof - .02), (d * .615, .70, .99), (d * .625, .74, .46)], .019, "cage"); s.tube([(d * .47, y, roof - .02), (d * .50, -1.22, .86)], .019, "cage"); s.tube([(d * .62, y, .82), (d * .625, .73, .56)], .017, "cage")
    s.tube([(-.485, y, roof), (.485, y, roof)], .019, "cage"); s.tube([(.50, .20, roof - .02), (-.50, .20, roof - .02)], .019, "cage"); s.tube([(-.485, y, roof), (.62, y, .50)], .017, "cage"); s.tube([(-.605, y, .92), (.605, y, .92)], .017, "cage")
    s.box((-.30, -2.050, .400), (.30, -2.044, .560), "trim", part="bumperR")                          # closes the hollow behind the plate
    s.box((-.40, 1.72, .34), (.40, 1.75, .64), "trim", obj="cooler"); s.tube([(-.66, 1.70, .47), (-.62, 1.86, .47), (.62, 1.86, .47), (.66, 1.70, .47)], .030, "trim", obj="beam")      # what one sees when the bumper is gone
    s.box((-.262, 2.030, .372), (.262, 2.040, .482), "plate", part="bumperF"); s.box((-.25, -2.098, .440), (.25, -2.088, .550), "plate", part="bumperR")
    s.pod(2.135); s.flaps(rear=-1.62)
    return dict(source=SOURCE, ownCabin=dict(driver=[-.005, .325, -.01], exhaust=[-.37, -2.13, .33]))


def waves(u, v, r=.074, line=.0030):
    """Seigaiha, the old pattern of the sea: rows of rings like the scales of a fish, every row in front of the one above it."""
    out, free = np.zeros(len(u), np.float32), np.ones(len(u), bool); row = np.floor((v - r) / (r / 2)).astype(int)
    for k in range(4):
        j = row + k; du = (u - (j % 2) * r + r) % (2 * r) - r; d = np.hypot(du, v - j * r / 2); hit = free & (d < r); free &= ~hit; ring = np.minimum.reduce([abs(d - r * f) for f in (.97, .70, .43, .16)]); out[hit] = edge(line / 2 - ring)[hit]
    return out


def colours(q):
    JADE, DEEP, WHITE, SUN, FOAM, INK = (colour(h) for h in ("#0c8f78", "#063f38", "#ece9df", "#d5281d", "#93cdbd", "#08201d")); HEAVY = ("/System/Library/Fonts/Avenir Next Condensed.ttc", 9); FUTURA = ("/System/Library/Fonts/Supplemental/Futura.ttc", 4)
    x, y, z = q.p.T; ax = abs(x); n = q.n; top = q.c.max(1); skin = q.is_("paint"); flank = abs(n[:, 0]) > .5; m = lambda v: edge(v)[:, None]; full = lambda c: np.broadcast_to(np.float32(c), (len(x), 3)).copy()
    # ---- paint: jade, and a white wave that climbs from the nose to the tail with the wind above it
    t = np.clip((1.0 - y) / 2.95, 0, 1); s = z - (.435 + .45 * t ** 1.55 + .016 * np.sin(4.2 * y + .5)); c = full(JADE); w = m(-s); sea = waves(np.where(flank, y, x), z) * np.clip((.75 - y) / 1.5, 0, 1) * .85; low = WHITE * (1 - sea[:, None]) + FOAM * sea[:, None]; c = c * (1 - w) + low * w
    def wind(a, b, start, ink): nonlocal c; k = np.clip((start - y) / .9, 0, 1) ** .6; half = (b - a) / 2 * k; w = m(half - abs(s - (a + b) / 2)) * (k > 0)[:, None]; c = c * (1 - w) + ink * w
    wind(-.001, .017, 2.2, DEEP); wind(.036, .056, 1.0, WHITE); wind(.076, .088, .35, WHITE); wind(.106, .112, -.25, WHITE)
    wing = q.of("Plane.016"); c = np.where(wing[:, None], WHITE, c); c = np.where(q.of("Plane.014")[:, None], SUN, c)
    # ---- what stands on it. On the left side one reads from the nose to the tail, on the right the other way round
    at = lambda c0: np.where(x < 0, -(y - c0), y - c0)
    def stamp(pr, ink, u, v, where): nonlocal c; a = np.zeros(len(u), np.float32); a[where] = pr.at(u[where], v[where]); a = a[:, None]; c = c * (1 - a) + np.asarray(ink, np.float32) * a
    def sun(u, v, r, where, high): nonlocal c; d = np.hypot(u, v); a = (edge(r * 1.075 - d) * where)[:, None]; c = c * (1 - a) + WHITE * a; a = (edge(r - d) * where)[:, None]; c = c * (1 - a) + SUN * a; stamp(Print(2 * r, 2 * r).text("7", FUTURA[0], high, r * .02, 0, index=FUTURA[1], wide=1.2), WHITE, u, v, where)
    door = flank & q.of("Plane.027", "Plane.028"); sun(at(.235), z - .665, .172, door, .205); stamp(Print(.72, .16).text("KAZE GT", HEAVY[0], .078, index=HEAVY[1], wide=1.35, room=.56), WHITE, at(-.555), z - .775, door)
    sun(x, y + .40, .30, (n[:, 2] > .8) & (z > 1.3), .36); stamp(Print(1.0, .24).text("KAZE", HEAVY[0], .115, index=HEAVY[1], wide=1.7, room=.60), WHITE, -x, 1.73 - y, (n[:, 2] > .5) & q.of("Plane.032"))
    boot = (n[:, 1] < -.4) & q.of("Plane.029"); stamp(Print(1.0, .16).text("KAZE GT", HEAVY[0], .070, index=HEAVY[1], wide=1.5), DEEP, x, z - .812, boot); stamp(Print(1.0, .10).text("RALLY NATION", HEAVY[0], .034, index=HEAVY[1], wide=1.4), SUN, x, z - .742, boot)
    # ---- grille: black, and in its middle a sun over a wave
    grille = q.of("Plane.003") & (abs(z - .65) < .075); c = np.where(grille[:, None], (.012, .012, .013), c); e = np.hypot(x / .046, (z - .663) / .028); k = m((1.02 - e) * .03) * grille[:, None]; c = c * (1 - k) + WHITE * k; k = m(.013 - np.hypot(x, z - .668)) * grille[:, None]; c = c * (1 - k) + SUN * k
    q.c = np.where(skin[:, None], c, q.c).astype(np.float32); q.coat = np.where(skin, .92, 0).astype(np.float32); q.rough = np.where(skin, .40, np.clip(q.rough, .30, 1)).astype(np.float32); q.metal = np.zeros(len(x), np.float32); q.coat[grille & (e > 1.02)] = .3
    # ---- everything else
    def give(k, c=None, coat=None, rough=None, metal=None):
        if c is not None: q.c[k] = c
        if coat is not None: q.coat[k] = coat
        if rough is not None: q.rough[k] = rough
        if metal is not None: q.metal[k] = metal
    give(q.is_("trim"), (.013, .013, .014), 0, .60); give(q.is_("under"), (.030, .028, .026), 0, .85); give(q.is_("under") & (q.src == 10), (.36, .34, .32), 0, .36, .9); give(q.is_("tyre"), (.016, .016, .017), 0, .92); q.relief[q.is_("tyre") & (q.src == 31)] = 0
    give(q.is_("rim"), WHITE * .92, .45, .36); give(q.is_("rim") & (q.src == 33), (.50, .50, .49), 0, .34, .9); give(q.is_("rim") & (np.hypot(y - 1.23, z - RADIUS) < .030), SUN, .5, .4, 0); give(q.is_("brake"), (.30, .29, .28), 0, .36, .9); give(q.is_("cage"), WHITE * .95, .6, .4); give(q.is_("mirror"), (.85, .86, .87), 0, .05, 1); give(q.is_("flap"), SUN * .85, 0, .6); give(q.is_("new"), (.014, .014, .015), .5, .38); give(q.is_("lamp"), (.80, .81, .82), .5, .22, .85)
    seat = q.of("SeatsFront"); cabin = q.is_("cabin"); q.c[cabin] *= .5; q.c[seat] = top[seat][:, None] * np.float32([.07, .50, .42]); give(cabin, None, 0, None, 0); give(cabin & (q.src < 0), (.022, .022, .023), 0, .85)
    # ---- glass of the lamps: ribs in the lenses, the red ones shine
    lens = q.is_("light"); own = lens & (q.src >= 0); rib = (.80 + .20 * np.cos(np.where(flank, y, x) * 2 * np.pi / .0095))[:, None]
    for number, ink in ((1, (.72, .20, .012)), (26, (.42, .010, .008)), (29, (.62, .62, .60)), (17, (.74, .76, .78))): k = own & (q.src == number); give(k, (np.float32(ink) * rib)[k], 1, .22, 0)
    spot = lens & (q.src < 0); r = np.hypot(np.minimum(abs(ax - .0975), abs(ax - .292)), z - .6395); give(spot, np.float32([.78, .80, .82]) * ((.95 - 60 * r ** 2) * (.86 + .14 * np.cos(x * 2 * np.pi / .0085)) * (1 - .55 * edge(.013 - r)))[spot][:, None], 1, .10, 0)
    red = own & (q.src == 26); q.glow[red] = np.float32([1.0, .035, .012]) * np.where(q.called("rear")[red], .62, 1)[:, None]
    # ---- plates: the name of the car
    mix = lambda c, k: np.copyto(q.c, q.c * (1 - k[:, None]) + np.asarray(c, np.float32) * k[:, None]); pl = q.is_("plate"); q.relief[pl] = 0; front = y > 0; u = np.where(front, -x, x); v = z - np.where(front, .427, .495); w = np.where(front, .262, .25); give(pl, (.80, .79, .74), .5, .35); r = Print(.60, .14).text("KAZE GT", FUTURA[0], .058, .02, 0, index=FUTURA[1], wide=1.12); a = np.zeros(len(x), np.float32); a[pl] = r.at(u[pl], v[pl]); mix(INK, a); mix(SUN, edge(-w + .042 - u) * pl); mix(INK, edge(np.maximum(abs(u) - w + .006, abs(v) - .055 + .006)) * pl)
    # ---- a strip across the top of the windscreen
    pane = q.called("glass_windscreen"); q.cover = np.where(pane, edge(z - 1.268), 0); r = Print(1.2, .16).text("RALLY NATION", HEAVY[0], .066, index=HEAVY[1], wide=1.5, room=.95); a = np.zeros(len(x), np.float32); a[pane] = r.at(-x[pane], ((z - 1.309) * 1.45)[pane]); q.c[pane] = DEEP; mix(WHITE, a)
