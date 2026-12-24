"""The long road of Skye: 3208 m, driven whole or in two halves. The first half runs fast along a loch, the second one climbs in two hairpins to a pass below a long cliff, as the road from Staffin to Uig does at the Quiraing."""
L = 3208.0
#         length, radius (+ right, - left, 0 straight); the last one is cut to fit
SEG = [(95, 0), (115, 190), (70, 0), (145, -165), (120, 0), (80, 118), (55, 0), (95, -85), (70, 0), (115, 130), (150, 0), (105, 220), (50, 0), (92, -95), (85, 0), (62, 72), (175, 0),
       (62, -48), (55, 0), (92, 36), (85, 0), (86, -36), (66, 0), (66, 75), (95, 0), (72, -110), (42, 0), (60, 50), (32, 0), (58, -42), (64, 0), (100, 160), (90, 0), (76, -70), (48, 0), (80, 58), (85, 0), (80, -150), (60, 0)]
# s, height of the road. Both ends lie on the top of a rise: the road beyond, which is a mirror image, sinks out of sight
HEIGHT = [(0, 9.0), (45, 8.7), (110, 7.0), (200, 4.2), (300, 2.8), (420, 2.4), (540, 3.2), (640, 5.2), (730, 4.4), (820, 2.9), (890, 4.2), (940, 6.6), (990, 8.0), (1030, 7.2), (1090, 4.0), (1150, 2.9), (1240, 2.8), (1340, 3.2), (1430, 4.8), (1520, 8.4), (1600, 13.4), (1690, 20.4), (1780, 28.2), (1860, 35.6),
          (1950, 43.6), (2040, 51.2), (2130, 58.4), (2200, 63.0), (2235, 64.0), (2275, 62.6), (2340, 58.4), (2420, 53.6), (2520, 49.0), (2610, 46.4), (2700, 46.6), (2750, 48.0), (2800, 47.2), (2880, 43.2), (2960, 41.0), (3040, 41.6), (3120, 44.0), (3170, 45.2), (3208, 45.6)]
HUMPS = [(1012, 8.0, .40), (2250, 7.5, .36), (2766, 6.0, .16), (428, 6.0, .14)]; JUMP = 1012.0; JUMPS = [1012.0, 2250.0]                # s, width, height: a jump beside the loch, one on the pass, two small ones
SLIDES = [(1842, 40), (2016, 32), (2520, 28), (2430, 28), (2842, 28)]                                           # corners in which the computer's car hangs its tail out: s, width


def _spots():
    """Gravel over the road (s, half length, side, strength) and standing water (s, d, half length, half width, depth), scattered as on the other roads: more water where the road is low."""
    import numpy as np
    r = np.random.default_rng(29); wash, pool, s = [], [], 110.0
    while s < L - 120: wash.append((round(s), int(r.integers(9, 16)), int(r.choice((-1, 1))), round(float(r.uniform(.6, 1.0)), 1))); s += r.uniform(62, 128)
    s = 36.0; side = 1
    while s < L - 60:
        low = np.interp(s, *np.array(HEIGHT).T) < 6; pool.append((round(s), round(float(side * r.uniform(.9, 1.4)), 2), int(r.integers(5, 9)), round(float(r.uniform(.5, .85)), 2), round(float(r.choice((.025, .03, .03, .045 if low else .03))), 3))); side = side if r.random() < .25 else -side; s += r.uniform(34, 78)
    return wash, pool


WASH, POOL = _spots()
# how the hillside runs across the road: s, left, right; + = the land rises away from it. Left lies the loch, right the moor below the cliff
SLOPE = [(0, -.07, -.05), (80, -.08, .04), (180, -.10, .12), (300, -.10, .18), (430, -.09, .14), (560, -.10, .20), (680, -.12, .26), (800, -.09, .16), (920, -.10, .10), (1000, -.14, .12), (1090, -.10, .20), (1220, -.09, .14), (1340, -.10, .12), (1440, -.14, .18), (1540, -.18, .22), (1640, -.20, .24),
         (1740, -.22, .20), (1800, -.18, .10), (1860, -.02, -.02), (1920, .14, -.14), (1970, .10, -.10), (2020, .02, .06), (2080, -.18, .20), (2160, -.22, .16), (2230, -.14, .10), (2310, -.20, .18), (2420, -.18, .26), (2540, -.22, .24), (2640, -.12, .16), (2750, -.10, .08), (2860, -.20, .20), (2980, -.14, .22), (3090, -.08, .10), (3160, -.06, -.03), (3208, -.06, -.06)]

# ---- beside the road
PLANTS = (13, 14)                                                                                               # random numbers of the plants, left and right
BIRCHES = [(330, 36, 7, 9), (850, 34, 8, 10), (1330, 30, 8, 9), (1560, -38, 7, 9), (2640, 40, 6, 8)]             # in the shelter of a burn: s, d, how many, how far apart
PINES = [(560, 47), (1470, -44), (3010, 50)]; ROWANS = [(318, 17), (842, 19), (1346, 18), (1548, -19), (1905, 17), (2618, 18), (2960, -18)]
WOOD = [("root_plate", 858.0, 44.0, .9, 40.0, 0), ("stump", 1322.0, 27.0, 1.0, 0.0, 0), ("log", 338.0, 30.0, 1.0, 70.0, 1)]
TAPES = [(1000, 1058, 6.4), (1688, 1740, 6.2), (1800, 1866, -6.4), (690, 737, 6.2), (1980, 2038, 6.4), (2225, 2277, -6.2), (2400, 2466, -6.4), (2494, 2541, 6.2)]                                          # the same places as in PLAN
BOARDS = [(1447, -3.6, 1), (1800, -3.6, 1), (686, 3.6, -1), (1271, 3.6, -1), (1685, 3.6, -1), (2405, -3.6, 1), (2933, -3.6, 1), (1979, 3.6, -1), (2498, 3.6, -1), (2811, 3.6, -1)]; SIGNS = [("pass", 330, 3.7), ("bend", 1640, 3.7), ("pass", 2150, 3.7), ("bend", 2290, 3.7)]
# move.py: which things of Trollvei go where. One list for every time its posts, fences and culverts are used, with the metres by which they move along;
# type, from s to s of Trollvei, new s of the first one, new distance from the middle (None = as it was)
PLAN = [(0, [("board", 157, 159, 1447, -3.6), ("board", 667, 669, 1800, -3.6), ("board", 403, 405, 686, 3.6), ("board", 751, 753, 1271, 3.6), ("board", 1375, 1377, 1685, 3.6),
             ("sign", 507, 509, 330, 3.7), ("sign", 1009, 1011, 1640, 3.7), ("tape", 195, 253, 1000, 6.4), ("tape", 429, 481, 1688, 6.2), ("tape", 785, 851, 1800, -6.4), ("tape", 929, 976, 690, 6.2)]),
        (1604, [("board", 157, 159, 2405, -3.6), ("board", 667, 669, 2933, -3.6), ("board", 403, 405, 1979, 3.6), ("board", 751, 753, 2498, 3.6), ("board", 1375, 1377, 2811, 3.6),
                ("sign", 507, 509, 2150, 3.7), ("sign", 1009, 1011, 2290, 3.7), ("tape", 195, 253, 1980, 6.4), ("tape", 429, 481, 2225, -6.2), ("tape", 785, 851, 2400, -6.4), ("tape", 929, 976, 2494, 6.2)])]

# ---- the country around it, metres in the world of the stage (relief.py): the sea in the west, over which the evening sun stands (azimuth -100), the cliff in the east, which it lights
MIDDLE = (0.0, 1500.0)
#         middle, radius, how fast it rises
CONES = [((-2300, -1500), 1000, .70), ((-1500, -2600), 1100, .80), ((700, -2700), 1500, .60), ((-1900, 4500), 900, .62), ((2700, 4300), 1200, .70), ((2600, 200), 1300, .42), ((-3300, 3600), 700, .34)]
RIDGE = [(-900, 5500), (-100, 5900), (900, 5900), (1700, 5500)]                                                  # black and jagged, straight ahead at the finish
SCARP = [(3300, -1800), (3000, 200), (3100, 2200), (3700, 4200)]
LOCH = [(-900, -500), (-1000, 400), (-1050, 1100)]
OPEN = [(-1100, 1250), (-2600, 1400), (-4600, 1300), (-7300, 1000)]
# its near bank along the road (s, d), then on over points of the world until it is closed
SHORE = dict(along=[(95, -190), (150, -110), (230, -62), (320, -44), (430, -38), (560, -44), (680, -52), (800, -40), (900, -42), (1000, -54), (1100, -44), (1220, -37), (1330, -42), (1420, -70), (1490, -130)], beyond=[(-420, 1560), (-900, 1720), (-1700, 1900), (-2300, 700), (-1900, -700), (-900, -900), (-420, -420)])
# the edge of the cliff; behind = side of the line on which the high land lies (-1 = right); blocks that have slid down: x, y, radius, height, how flat their top is
CLIFF = dict(line=[(1500, 100), (1060, 850), (800, 1450), (750, 2050), (820, 2700), (760, 3250), (430, 3850), (240, 4700)], behind=-1, height=345.0,
             blocks=[(520, 2230, 66, 70, 4.0), (600, 2480, 15, 62, 2.2), (565, 2440, 26, 40, 2.0), (625, 2560, 20, 46, 2.0), (470, 1720, 52, 36, 2.6), (545, 1830, 24, 44, 2.0), (500, 2900, 60, 42, 2.6), (450, 3060, 18, 50, 2.0), (600, 1420, 60, 34, 2.4)])
CLOSE = True

# ---- light (light.py): metres between two places of the light volume, where the volume of the evening begins; strips of the picture of the ground by day
LIGHT = dict(ds=4.0, evening=2080.0, strips=7)
RAIN = [(0, 0), (1300, 0), (1440, .3), (1580, .7), (1760, .6), (1900, .15), (1980, 0), (3208, 0)]
