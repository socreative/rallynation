"""Ravneskar ("raven's gap"): the long road in Norway, 3208 m of tarmac, driven whole or in two halves. The first half (Langvik, "long bay") runs along a fjord through birches and spruces, through a short tunnel and up into the wood; the second one (Femsvingen, "the five bends") climbs out of the trees in five hairpins beside a waterfall and goes on over the bare pass."""
L = 3208.0
#         length, radius (+ right, - left, 0 straight); the last one is cut to fit
SEG = [(90, 0), (110, 170), (60, 0), (120, -130), (60, 0), (90, 110), (50, 0), (100, -160), (120, 0), (85, 75), (45, 0), (95, -70), (60, 0), (75, 90), (60, 0), (90, -110), (50, 0), (80, 120), (60, 0), (130, -300), (60, 0), (86, 57),
       (95, 0), (58, -20), (115, 0), (58, 20), (110, 0), (58, -20), (110, 0), (58, 20), (105, 0), (58, -20), (120, 0), (90, 62), (50, 0), (85, -120), (40, 0), (80, 100), (142, 0)]
# s, height of the road. Both ends lie on the top of a rise: the road beyond, which is a mirror image, sinks out of sight
HEIGHT = [(0, 13.0), (45, 12.8), (110, 11.0), (200, 7.4), (300, 4.8), (420, 3.8), (540, 5.0), (620, 7.8), (690, 9.6), (790, 9.4), (870, 7.0), (950, 5.2), (1030, 6.4), (1120, 11.4), (1220, 18.8), (1310, 26.0), (1400, 33.0), (1490, 39.4), (1560, 43.6), (1630, 47.8), (1700, 53.0), (1780, 60.6),
          (1871, 69.6), (1929, 73.6), (2044, 85.2), (2102, 89.2), (2212, 100.2), (2270, 104.2), (2380, 115.2), (2438, 119.2), (2543, 129.8), (2601, 133.8), (2721, 145.4), (2811, 152.4), (2870, 157.4), (2925, 160.6), (2965, 160.4), (3010, 157.6), (3060, 156.0), (3110, 157.6), (3160, 159.8), (3208, 160.6)]
HUMPS = [(1495, 8.0, .50), (2932, 8.0, .34), (1236, 7.0, .14)]; JUMP = 1495.0; JUMPS = [1495.0]                                      # s, width, height: a jump in front of the finish of the first half, where the road is straight on both sides of it; a crest on the pass (it lies in a bend: no higher), a small hump in the wood
SLIDES = [(842, 34), (980, 32), (1900, 26), (2073, 26), (2241, 26), (2409, 26), (2572, 26)]                       # corners in which the computer's car hangs its tail out: s, width


def _heading():
    """s and heading of the road in degrees, from the list alone."""
    import numpy as np
    s, h = [0.0], [0.0]
    for n, r in SEG: s.append(s[-1] + n); h.append(h[-1] + (np.degrees(n / r) if r else 0))
    return np.array(s), np.array(h)


# the hillside: s, where it rises to (degrees, 0 = north), how steep. Along the fjord the mountain stands in the east, the hairpins climb a wall that looks south
HILL = [(0, 90, .16), (120, 92, .24), (300, 88, .30), (640, 90, .34), (800, 90, .34), (960, 80, .26), (1080, 60, .20), (1250, 60, .30), (1450, 70, .30), (1640, 60, .30), (1760, 20, .33), (1850, 2, .34), (2580, 0, .34), (2680, 10, .30), (2790, 60, .20), (2900, 80, .10), (3000, 80, .12), (3120, 85, .06), (3208, 85, .03)]


def _slope():
    """s, left, right: how the ground runs across the road; + = it rises away from it."""
    import numpy as np
    t, h = _heading(); q = np.array(HILL, float).T; s = np.arange(0, L + 1, 8.0); a = np.interp(s, t, h); up, k = np.interp(s, q[0], q[1]), np.interp(s, q[0], q[2]); r = k * np.cos(np.radians(a + 90 - up)); return [(float(x), round(-float(v), 3), round(float(v), 3)) for x, v in zip(s, r)]


SLOPE = _slope()


def _spots():
    """Gravel over the road (s, half length, side, strength) and standing water (s, d, half length, half width, depth), scattered as on the other roads: more water where the road is low, hardly any where it climbs."""
    import numpy as np
    r = np.random.default_rng(53); wash, pool, s = [], [], 110.0
    while s < L - 120: wash.append((round(s), int(r.integers(9, 16)), int(r.choice((-1, 1))), round(float(r.uniform(.5, .95)), 1))); s += r.uniform(70, 150)
    s = 36.0; side = 1
    while s < L - 60:
        z = np.interp([s - 8, s + 8], *np.array(HEIGHT).T); steep = abs(z[1] - z[0]) / 16 > .06; pool.append((round(s), round(float(side * r.uniform(.9, 1.4)), 2), int(r.integers(4, 8)), round(float(r.uniform(.5, .8)), 2), round(float(r.choice((.025, .03, .03, .045 if z[0] < 12 else .03))), 3))); side = side if r.random() < .25 else -side; s += r.uniform(90, 160) if steep else r.uniform(40, 86)
    return wash, pool


WASH, POOL = _spots()

# ---- the wood: s, metres from the middle of the road to the first trees (left, right), how dense (left, right), share of dark spruces, share of birches (left, right). Between road and fjord it stays thin, so that the water shows; above the third hairpin it ends
ZONE = [(0, 8.0, 7.0, .30, .75, .10, .85, .60), (90, 7.6, 6.8, .30, .85, .15, .85, .55), (200, 7.4, 6.6, .34, .90, .25, .80, .50), (320, 7.6, 6.6, .22, .92, .30, .85, .45), (430, 8.0, 6.8, .18, .90, .20, .90, .55), (560, 7.4, 6.6, .34, .92, .30, .75, .45), (650, 7.4, 7.0, .30, .85, .25, .70, .45), (800, 7.6, 7.2, .28, .85, .20, .80, .55),
        (900, 7.6, 6.6, .40, .92, .30, .80, .45), (1000, 7.0, 6.4, .70, .95, .35, .60, .40), (1100, 6.4, 6.2, .92, .95, .45, .40, .30), (1220, 6.2, 6.2, .95, .95, .50, .30, .25), (1340, 6.4, 6.4, .92, .92, .35, .45, .40), (1450, 6.6, 6.6, .88, .88, .20, .60, .55), (1560, 6.8, 6.8, .84, .84, .12, .70, .65), (1680, 7.0, 7.0, .74, .74, .08, .80, .75),
        (1800, 7.4, 7.4, .60, .60, .04, .88, .88), (1920, 8.4, 8.4, .44, .44, .0, .94, .94), (2040, 8.4, 8.4, .30, .30, .0, .95, .95), (2160, 8.6, 8.6, .15, .15, .0, .95, .95), (2300, 9.0, 9.0, .05, .05, .0, .95, .95), (2420, 60, 60, .0, .0, .0, .5, .5), (3208, 60, 60, .0, .0, .0, .5, .5)]
PINE = .16                                                                                                       # share of pines among the trees that are neither birch nor dark spruce
TREES = (96.0, 124.0)                                                                                            # height of the road's world where the trees get small, and where the last one stands
PLANTS = (33, 34)                                                                                                # random numbers of the plants, left and right
BIRCHES = PINES = ROWANS = WOOD = []                                             # Skye's few trees; the ones here are in SOLO
SOLO = [("boulder", 262.0, 6.4, 1.0, 10, 3), ("boulder", 566.0, 6.2, 1.1, 60, 4), ("boulder", 1088.0, -5.8, 1.0, 120, 3), ("boulder", 1352.0, 5.8, 1.1, 40, 4), ("boulder", 1716.0, -6.4, 1.0, 30, 3), ("boulder", 1990.0, 7.2, 1.2, 30, 4), ("boulder", 2322.0, -7.0, 1.2, 80, 4), ("boulder", 2836.0, 7.4, 1.2, 20, 4), ("boulder", 2842.0, 8.8, .9, 70, 3), ("boulder", 3034.0, -7.6, 1.2, 50, 4), ("boulder", 3150.0, 8.4, 1.1, 10, 3),
        ("log", 1172.0, 7.0, 1.0, 24, 2), ("log", 1478.0, -7.2, 1.1, 70, 0), ("stump", 1290.0, -6.6, 1.0, 0, 2), ("stump", 1604.0, 6.8, 1.0, 0, 0), ("root_plate", 1262.0, 9.4, 1.0, 65, 0),
        ("birch", 152.0, -8.4, 1.0, 0, 0), ("birch", 236.0, -8.0, 1.05, 90, 1), ("birch", 402.0, 8.0, 1.0, 40, 0), ("birch", 512.0, -8.6, 1.0, 10, 1), ("birch", 884.0, -8.2, 1.05, 200, 0), ("birch", 1640.0, -7.6, 1.0, 60, 1), ("birch", 1822.0, 7.8, .9, 0, 0), ("birch", 1986.0, -8.6, .8, 30, 1),
        ("rowan", 118.0, 7.8, 1.0, 0, 0), ("rowan", 344.0, 7.4, 1.0, 0, 0), ("rowan", 598.0, -7.6, 1.0, 0, 0), ("rowan", 926.0, 7.2, 1.0, 0, 0), ("rowan", 1546.0, 7.4, 1.0, 0, 0), ("rowan", 1838.0, -8.0, .9, 0, 0), ("rowan", 2030.0, 8.6, .8, 0, 0)]

# where the wood between road and water is cleared, so that one sees the fjord: from s to s, share of the trees that stay
VIEWS = [(226, 700, .07), (786, 1016, .07)]
THINGS = dict(BUILDER="works")                                                                                   # tunnel, guard stones, walls, waterfall (pipeline/norway/works.py)
# the waterfall down the wall west of the hairpins, and the stream that leaves it: points of the world, found by going downhill (over_relief.py digs their bed)
FALL = [(24, 1927), (40, 1930), (60, 1931), (80, 1933), (99, 1937), (119, 1941), (141, 1942)]
STREAM = [[(137, 1942, 136.4), (157, 1934, 135.4), (172, 1915, 134.4), (182, 1890, 132.2), (188, 1860, 126.4), (190, 1828, 111.8), (190, 1806, 104.8)], [(190, 1806, 104.8), (190, 1775, 95.8), (189, 1750, 88.2), (190, 1725, 85.4), (187, 1690, 75.6), (181, 1640, 57.6)]]      # with the height of the water
TUNNEL = (717.5, 766.5)

TAPES = [(200, 252, -6.4), (384, 450, 6.2), (832, 879, -6.4), (946, 998, 6.4), (1700, 1758, -6.4), (1888, 1954, 6.4), (2060, 2107, -6.4), (2224, 2276, 6.4)]                      # outside of the bends; the same places as in PLAN
BOARDS = [(268, -3.7, 1), (924, -3.7, 1), (790, 3.7, -1), (1100, 3.7, -1), (1395, 3.7, -1), (2712, 3.7, -1), (2090, 3.7, -1), (1905, -3.7, 1), (2250, -3.7, 1), (2990, 3.7, -1)]; SIGNS = [("bend", 680, 3.8), ("bend", 1800, 3.8), ("pass", 330, 3.8), ("pass", 2850, 3.8)]
# pipeline/skye/move.py: which things of Trollvei go where. One list for every time its posts and fences are used, with the metres by which they move along;
# type, from s to s of Trollvei, new s of the first one, new distance from the middle (None = as it was)
PLAN = [(0, [("board", 157, 159, 268, -3.7), ("board", 667, 669, 924, -3.7), ("board", 403, 405, 790, 3.7), ("board", 751, 753, 1100, 3.7), ("board", 1375, 1377, 1395, 3.7),
             ("sign", 507, 509, 330, 3.8), ("sign", 1009, 1011, 680, 3.8), ("tape", 195, 253, 200, -6.4), ("tape", 785, 851, 384, 6.2), ("tape", 929, 976, 832, -6.4), ("tape", 429, 481, 946, 6.4)]),
        (1604, [("board", 157, 159, 1905, -3.7), ("board", 667, 669, 2250, -3.7), ("board", 403, 405, 2090, 3.7), ("board", 751, 753, 2712, 3.7), ("board", 1375, 1377, 2990, 3.7),
                ("sign", 507, 509, 2850, 3.8), ("sign", 1009, 1011, 1800, 3.8), ("tape", 195, 253, 1700, -6.4), ("tape", 785, 851, 1888, 6.4), ("tape", 929, 976, 2060, -6.4), ("tape", 429, 481, 2224, 6.4)])]
CLOSE = True

# ---- rock beside the road (relief.py). Where the road was blasted out of the mountain: from s to s, side, height of the wall; where its outer side is held up by a wall above the slope: the same, downward
CUTS = [(140, 212, 1, 3.0), (286, 372, 1, 5.5), (452, 526, 1, 4.0), (596, 712, 1, 7.0), (770, 838, 1, 7.0), (898, 938, 1, 4.0), (1040, 1082, 1, 3.5), (1230, 1296, 1, 3.5), (1700, 1742, 1, 3.0),
        (1786, 1862, -1, 3.6), (1944, 2034, 1, 4.4), (2116, 2202, -1, 4.6), (2284, 2372, 1, 5.2), (2450, 2534, -1, 5.4), (2616, 2690, 1, 5.0), (2752, 2806, 1, 4.0), (2880, 2914, -1, 2.6), (3026, 3066, 1, 2.4)]
DROPS = [(292, 384, -1, 1.6), (598, 690, -1, 2.4), (784, 836, -1, 2.4), (1790, 1860, 1, 2.4), (1940, 2036, -1, 3.0), (2112, 2204, 1, 3.2), (2280, 2374, -1, 3.4), (2446, 2536, 1, 3.6), (2612, 2712, -1, 3.8), (2738, 2800, -1, 3.0)]
# a spur of the mountain through which the road goes in a tunnel: its middle, half its length at the road, how high it stands over the road there, how it rises towards the mountain and falls towards the fjord
NOSE = dict(s=742.0, half=25.0, high=16.0, up=.55, down=.36)

# ---- the country around it, metres in the world of the stage (relief.py)
MIDDLE = (200.0, 1300.0)
# water line of the fjord along the road (s, d), then on over points of the world until it is closed. South of the start it goes on as the mirror image of what lies north of it
SHORE = dict(along=[(0, -74), (110, -62), (200, -44), (300, -36), (420, -30), (540, -35), (630, -40), (700, -52), (745, -58), (800, -50), (870, -36), (950, -40), (1010, -62), (1060, -104), (1110, -170)], mirror=300.0,
             south=[(-60, -700), (120, -1300), (-60, -2100), (240, -3000), (80, -4200), (420, -5600), (300, -7600)], west=[(-1500, -7600), (-1750, -5600), (-1350, -4300), (-1500, -3000), (-1150, -2000), (-1320, -1000), (-1020, -200), (-1100, 500), (-900, 960), (-560, 1240), (-300, 1300)])
# where the mountains stand: middle, radius, how fast they rise
PEAKS = [((1500, -900), 1000, 1.0), ((1750, 700), 1050, 1.25), ((1500, 2300), 900, 1.15), ((1250, 3900), 900, 1.3), ((-900, 2500), 800, 1.2), ((-700, 4200), 900, 1.05), ((-2300, 1500), 1000, 1.2), ((-2700, -400), 1000, 1.0), ((-2900, -2600), 1100, .9), ((300, 5600), 1200, 1.2), ((1700, -3200), 1100, .9), ((3600, 1500), 1500, .8), ((-4300, 3600), 1500, .9)]
TOP, SNOW = 1130.0, 560.0                                                                                        # height of the highest one; where the snow begins
CONES = RIDGE = SCARP = LOCH = OPEN = []; CLIFF = None

# ---- light (light.py)
LIGHT = dict(ds=4.0, evening=0.0, strips=7)
SUN = (214.0, 27.0)                                                                                              # azimuth, elevation in degrees: the same numbers as in src/game/stage.ts. An October afternoon: low over the mouth of the fjord, behind the driver on his left; it lights the wall with the hairpins
RAIN = [(0, 0), (3208, 0)]
