"""MERLIN RS: the "Ford Sierra Cosworth RS500" of TheTallOne (CC BY 4.0) as a rally car: badges, plates and lettering are gone, cage, lamps and mud flaps are new, the colours are ours."""
import numpy as np
from inks import Print, colour, edge
from lib import Along, lumps, WHEELS, RADIUS, TRACK

SOURCE = "Ford Sierra Cosworth RS500 by TheTallOne, CC BY 4.0, https://sketchfab.com/3d-models/ford-sierra-cosworth-rs500-4ce93fca01c2461fa27a6dcab7b01aaf, changed by pipeline/cars"
WIDE, HIGH, LIFT, GROUND = 1.03, 1.02, .035, .017
side = lambda x: "L" if x < 0 else "R"


def build(s):
    along = Along(1.390, -1.212); print("door", round(along.door, 3))
    def fit(P, N): Q = np.stack([P[:, 0] * WIDE, along(P[:, 1]), (P[:, 2] - GROUND) * HIGH + LIFT], 1); M = N / np.stack([np.full(len(P), WIDE), along.by(P[:, 1]), np.full(len(P), HIGH)], 1); return Q, M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-20)
    colour = {m: np.asarray(s.G.picture(s.G.g["materials"][m]["pbrMetallicRoughness"]["baseColorTexture"]["index"]).convert("RGB")) for m in (0, 1, 2)}
    for obj, mat, P, N, U, T in s.G.pieces():
        what = obj.split("_")[0]; L = lumps(P, T); n = L.max() + 1; lo = np.array([P[T[L == i]].min((0, 1)) for i in range(n)]); hi = np.array([P[T[L == i]].max((0, 1)) for i in range(n)]); c = (lo + hi) / 2; count = np.bincount(L)
        if what.startswith("Wheel"):
            if mat == 0 or not what.startswith("WheelFront"): continue           # the rear wheels are the front ones, moved
            x = np.sign(P[:, 0].mean()); q = (P - [x * .754, 1.390, .318]) * [.92, 1.080, 1.080] + [x * TRACK, 1.23, RADIUS]; tyre = np.isin(L, np.nonzero(count > 445)[0]); node = "wheel_f" + side(x).lower()
            for k, f in ((tyre, "tyre"), (~tyre, "rim")): s.put(q, N, U, T[k], f, node=node, src=mat, obj=what)
            continue
        if what in ("SteeringWheel", "Backseat", "HatHolder", "Seatbelts", "Puller"): continue      # the driver brings his own wheel; a rally car has no rear seat
        Q, M = fit(P, N); add = lambda k, surf, **o: s.put(Q, M, U, T[k], surf, src=mat, obj=what, **o)
        for i in range(n):
            k = L == i; S = side(c[i, 0]); size = hi[i] - lo[i]
            if mat == 3: add(k, "cabin")
            elif what in ("Bottom", "UnderStuff"): add(k, "under")
            elif what == "RearLights":
                if mat == 2 and count[i] == 50: m = abs(P[T].mean(1)[:, 0]); [add(k & q, "light", kind="lamp", name=nm, part="tail" + S) for q, nm in ((m < .60, "brake"), (m >= .60, "rear"))]
            elif what == "LightsFront":
                if mat == 1: 
                    if count[i] == 2: add(k, "trim")                            # 48 = the badge
                elif mat == 2 and count[i] == 24: add(k, "glass", kind="glass", name="glass_head" + S.lower(), part="head" + S)
                elif mat == 2 or count[i] == 138: add(k, "lamp", kind="lamp", name="head", part="head" + S)
                else: add(k, "paint" if count[i] == 230 else "trim")
            elif what == "BumperFront":
                if mat == 2 and count[i] == 19: continue                        # bulb behind the indicator
                add(k, "plate" if mat == 1 and abs(c[i, 0]) < .1 and size[2] > .11 and hi[i, 1] > 2.3 else "light" if mat == 2 else "paint" if mat == 0 else "trim", part="bumperF")
            elif what == "BumperRear": add(k, "paint", part="bumperR")
            elif what == "Hood": add(k, "paint" if count[i] == 394 else "trim", part="bonnet")
            elif what == "TrunkDoor":
                if mat == 2: add(k, "glass", kind="glass", name="glass_rear", part="rear")
                elif mat == 1:
                    if count[i] != 48: add(k, "trim")                            # 48 = the badge
                else: add(k, "paint", part="spoiler" if count[i] in (298, 308) else 0)
            elif what == "Frame" and mat == 2:
                if count[i] == 48 and c[i, 1] < 0: add(k, "paint")              # the glass roof becomes a hatch of metal
                elif count[i] == 48: add(k, "glass", kind="glass", name="glass_windscreen", part="windscreen")
                else: add(k, "glass", kind="glass", name="glass_quarter" + S.lower(), part="quarter" + S)
            elif what == "Frame" and count[i] == 4: add(k, "plate")
            elif what.startswith("Door") and mat == 2: add(k, "glass", kind="glass", name="glass_door" + S.lower(), part="door" + S)
            elif what.startswith("Door") and count[i] == 10: add(k, "mirror", kind="mirror", name="mirror_glass_" + S.lower(), part="mirror" + S)
            else: add(k, "trim" if what == "Frame" and count[i] in (176, 92, 58) or what.startswith("Wiper") else "paint", part="mirror" + S if what.startswith("Door") and count[i] in (108, 76) else 0)
    # cage: hoop behind the seats, along the roof and down the pillars, stays to the rear, crosses in hoop and doors
    y = -.62; roof = 1.385
    for d in (-1, 1): s.tube([(d * .60, y, .42), (d * .585, y, .98), (d * .485, y, roof), (d * .50, .13, roof - .01), (d * .615, .585, 1.03), (d * .615, .60, .46)], .019, "cage"); s.tube([(d * .47, y, roof - .02), (d * .50, -1.30, .80)], .019, "cage"); s.tube([(d * .60, y, .82), (d * .61, .59, .56)], .017, "cage")
    s.tube([(-.485, y, roof), (.485, y, roof)], .019, "cage"); s.tube([(.50, .13, roof - .01), (-.50, .13, roof - .01)], .019, "cage"); s.tube([(-.485, y, roof), (.60, y, .50)], .017, "cage"); s.tube([(-.585, y, .92), (.585, y, .92)], .017, "cage")
    s.pod(float(along(2.19)) + .105); s.flaps(rear=-1.66); s.brakes(.69)
    return dict(source=SOURCE, ownCabin=dict(driver=[-.005, .16, .012], exhaust=[-.553, -2.12, .32]))



def inside(s, dy, dz, wide=1.0):
    """Seats, dashboard, floor and door panels for a car whose own model has none; dy, dz: how far further ahead and up than here."""
    along = Along(1.390, -1.212)
    for obj, mat, P, N, U, T in s.donor.pieces():
        what = obj.split("_")[0]
        if mat != 3 or what not in ("InstrumentPanel", "SeatsFront", "Floor", "Shifter", "InstrumentMiddle", "DoorLeft", "DoorRight", "InstrumentPanelBits", "InstrumentPanelAirwentMiddle", "InstrumentPanelBottom"): continue
        Q = np.stack([P[:, 0] * WIDE * wide, along(P[:, 1]) + dy, (P[:, 2] - GROUND) * HIGH + LIFT + dz], 1); M = N / np.stack([np.full(len(P), WIDE * wide), along.by(P[:, 1]), np.full(len(P), HIGH)], 1); s.put(Q, M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-20), U, T, "cabin", src=100 + mat, obj=what)


# ---------------------------------------------------------------- the colours of MERLIN: light in front, petrol behind, three feathers in between
def colours(q):
    LIGHT, PETROL, ORANGE, SKY, INK = (colour(h) for h in ("#ece7da", "#08465a", "#ee6a12", "#8fb9c4", "#0b1a20")); HEAVY = ("/System/Library/Fonts/Avenir Next Condensed.ttc", 9); FUTURA = ("/System/Library/Fonts/Supplemental/Futura.ttc", 4)
    x, y, z = q.p.T; ax = abs(x); n = q.n; top = q.c.max(1); mix = lambda c, k: np.copyto(q.c, q.c * (1 - k[:, None]) + np.asarray(c, np.float32) * k[:, None]); both = lambda a, b: a * b
    amber = (q.c[:, 0] > 3 * q.c[:, 2]) & (q.c[:, 0] > .1); wing = q.part == 7; skin = q.is_("paint") & (q.rough < np.where(wing, .5, .2)) & (q.metal < .5) & ~amber | q.is_("paint") & (q.src == 2)
    # ---- paint: everything follows s, a line that leans back like a feather in the wind
    s = y + .60 * (z - .70) + .22 * ax; c = np.where((s > -.42)[:, None], LIGHT, PETROL).astype(np.float32); m = lambda v: edge(v)[:, None]; c = LIGHT * m(s + .42) + PETROL * (1 - m(s + .42))
    for a, b, k in ((-.42, -.535, ORANGE), (-.535, -.560, LIGHT), (-.560, -.625, SKY), (-.625, -.645, LIGHT), (-.645, -.680, ORANGE)): w = m(a - s) * m(s - b); c = c * (1 - w) + k * w
    low = m(.505 - z); line = m(.517 - z) * m(z - .503) * (abs(n[:, :1]) > .3) * (s > -.42)[:, None]; c = c * (1 - low) + PETROL * low; c = c * (1 - line) + ORANGE * line
    up = (n[:, 2] > .35) & (y > .5) & (z > .60) & ~wing & ~q.of("Door"); half = .10 + .17 * np.clip((2.05 - y) / 1.35, 0, 1); k = (m(half + .022 - ax) * up[:, None]); c = c * (1 - k) + ORANGE * k; k = (m(half - ax) * up[:, None]); c = c * (1 - k) + PETROL * k
    c = np.where(wing[:, None], PETROL, c); c = np.where((q.of("Door") & ((q.part == 4) | (q.part == 5)))[:, None], ORANGE, c)
    # ---- what stands on it. On the left side one reads from the nose to the tail, on the right the other way round
    flank = abs(n[:, 0]) > .5; along = np.where(x < 0, -y, y); at = lambda c0: np.where(x < 0, -(y - c0), y - c0)
    def stamp(pr, ink, u, v, where): a = np.zeros(len(u), np.float32); a[where] = pr.at(u[where], v[where]); a = a[:, None]; return c * (1 - a) + np.asarray(ink, np.float32) * a
    door = flank & q.of("Door", "Frame"); u, v = at(.085), z - .705
    c = stamp(Print(.60, .44).rect(-.245, -.178, .245, .178, .022), PETROL, u, v, door); c = stamp(Print(.60, .44).rect(-.236, -.169, .236, .108, .014), (.86, .86, .84), u, v, door); c = stamp(Print(.60, .44).text("RALLY NATION", *HEAVY[:1], .036, 0, .139, index=HEAVY[1], room=.42), LIGHT, u, v, door); c = stamp(Print(.60, .44).text("21", *FUTURA[:1], .205, 0, -.032, index=FUTURA[1], wide=1.25), INK, u, v, door)
    c = stamp(Print(.80, .20).text("MERLIN", *HEAVY[:1], .078, index=HEAVY[1], room=.62), PETROL, at(1.22), z - .826, flank & q.of("Frame", "Hood")); c = stamp(Print(.40, .30).text("RS", *HEAVY[:1], .135, index=HEAVY[1], wide=1.2), LIGHT, at(-1.30), z - .855, flank & q.of("Frame"))
    c = stamp(Print(.9, .12).text("MERLIN RS", *HEAVY[:1], .050, index=HEAVY[1], wide=1.35), LIGHT, x + .36, z - .880, (n[:, 1] < -.5) & q.of("TrunkDoor") & ~wing); c = stamp(Print(1.2, .16).text("RALLY NATION", *HEAVY[:1], .062, index=HEAVY[1], wide=1.5), LIGHT, x, z - .455, (n[:, 1] < -.5) & q.of("BumperRear"))
    c = stamp(Print(.9, .7).text("21", *FUTURA[:1], .42, index=FUTURA[1], wide=1.25), PETROL, x, y + .13, (n[:, 2] > .8) & (z > 1.38) & q.of("Frame"))
    k = skin[:, None]; q.c = np.where(k, c, q.c); q.coat = np.where(skin, .92, 0).astype(np.float32); q.rough = np.where(skin, .40, np.maximum(q.rough, .30)).astype(np.float32); q.metal = np.where(skin, 0, q.metal).astype(np.float32); badge = (ax < .10) & (abs(z - .745) < .045) & (y > 1.7) & (n[:, 1] > .3) & q.of("LightsFront", "Hood") | (abs(x - .625) < .085) & (abs(z - .93) < .05) & (y < -1.8) & q.of("TrunkDoor"); q.relief[badge] = 0; q.badge = badge
    # ---- everything else
    def give(k, c=None, coat=None, rough=None, metal=None):
        if c is not None: q.c[k] = c
        if coat is not None: q.coat[k] = coat
        if rough is not None: q.rough[k] = rough
        if metal is not None: q.metal[k] = metal
    rest = q.is_("paint") & ~skin; give(rest & ~amber & (q.metal < .5), (.014, .014, .015), 0, .55); give(rest & amber, (.75, .20, .01), .8, .25, 0); give(q.is_("trim"), (.013, .013, .014), 0, .62, 0); give(q.is_("trim") & (q.node > 0), ORANGE, .3, .45, 0); give(q.is_("under"), (.03, .028, .026), 0, .85, 0); hot = q.is_("under") & (q.was[:, 0] > .5); give(hot, (.35, .33, .31), 0, .38, .9)
    give(q.is_("tyre"), (.016, .016, .017), 0, .92, 0); wheel = q.is_("rim"); give(wheel, LIGHT * .92, .45, .36, 0); give(wheel & (np.hypot(y - 1.23, z - RADIUS) < .036), ORANGE); give(q.is_("brake"), (.30, .29, .28), 0, .36, .9); give(q.is_("cage"), LIGHT * .95, .6, .4, 0); give(q.is_("mirror"), (.85, .86, .87), 0, .05, 1); give(q.is_("flap"), ORANGE * .8, 0, .6, 0); give(q.is_("new"), (.014, .014, .015), .5, .38, 0); give(q.is_("lamp"), (.80, .81, .82), .5, .22, .85)
    seat = q.of("SeatsFront"); q.c[q.is_("cabin")] *= .5; q.c[seat] = top[seat][:, None] * np.float32([.10, .42, .55]); give(q.is_("cabin"), None, 0, None, 0)
    lens = q.is_("light"); spot = lens & (q.src < 0); r = np.hypot(np.minimum(abs(ax - .0975), abs(ax - .292)), z - .6395); give(spot, np.float32([.78, .80, .82]) * ((.95 - 60 * r ** 2) * (.86 + .14 * np.cos(x * 2 * np.pi / .0085)) * (1 - .55 * edge(.013 - r)))[spot][:, None], 1, .10, 0); own = lens & (q.src >= 0); give(own, None, 1, .24, 0); red = own & (q.c[:, 0] > 2.5 * q.c[:, 1]) & (q.c[:, 1] < .05) & (q.called("rear") | q.called("brake")); q.glow[red] = np.float32([1.0, .035, .012]) * np.where(q.called("rear")[red], .62, 1)[:, None]
    # ---- plates: the name of the car
    pl = q.is_("plate"); q.relief[pl] = 0; front = y > 0; u = np.where(front, -x, x); v = z - np.where(front, .4665, .7215); h = np.where(front, .060, .072); w = np.where(front, .278, .318); give(pl, (.80, .79, .74), .5, .35, 0); r = Print(.70, .16).text("MERLIN", *FUTURA[:1], .068, .02, 0, index=FUTURA[1], wide=1.15); a = np.zeros(len(x), np.float32); a[pl] = r.at(u[pl], v[pl]); mix(INK, a); mix(ORANGE, edge(-w + .045 - u) * pl); mix(INK, edge(np.maximum(abs(u) - w + .006, abs(v) - h + .006)) * pl)
    # ---- a strip across the top of the windscreen
    pane = q.called("glass_windscreen"); q.cover = np.where(pane, edge(z - 1.338), 0); r = Print(1.2, .16).text("RALLY NATION", *HEAVY[:1], .070, index=HEAVY[1], wide=1.5); a = np.zeros(len(x), np.float32); a[pane] = r.at(-x[pane], ((z - 1.374) * 1.75)[pane]); q.c[pane] = PETROL; mix(LIGHT, a)
