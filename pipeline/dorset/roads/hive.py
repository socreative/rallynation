"""Hive Beach: a track over the sand at the foot of golden sandstone cliffs, 1604 m. Out of the dunes, along the water, through a stream, between the blocks that have fallen from the cliff, over the dunes, back to the beach. The sea is always on the left. A beach of this name lies on the real coast; this one is invented."""
L = 1604.0
#         length, radius (+ right, - left, 0 straight); the last one is cut to fit
SEG = [(82, 0), (88, -118), (52, 0), (112, 152), (74, 0), (92, -176), (62, 0), (86, 112), (44, 0), (74, -78), (40, 0), (78, 74), (46, 0), (84, -92), (38, 0), (66, 60), (42, 0), (72, -66), (78, 0), (104, 148), (30, 0), (66, -180), (94, 0)]
VIEW = (-160.0, 750.0, 2000.0)
# s, height of the track. The sea is at -6. Both ends lie between dunes, on the top of a rise
HEIGHT = [(0, -1.1), (45, -1.3), (100, -2.6), (160, -4.25), (220, -4.96), (300, -5.27), (420, -5.22), (520, -5.14), (556, -5.30), (600, -5.08), (680, -4.76), (760, -4.58), (850, -4.88), (930, -4.78), (985, -4.20), (1035, -2.60), (1085, -.6), (1130, .3), (1170, -.7), (1215, .2), (1262, 1.6), (1300, .9), (1345, -1.7), (1400, -3.6), (1450, -4.2), (1510, -3.3), (1560, -1.9), (1604, -1.4)]
HUMPS = [(1262, 7.5, .53), (1118, 7.0, .14), (120, 7.0, .12), (338, 8.0, .20), (655, 8.0, .34), (905, 7.0, .18)]; JUMP = 1262.0; JUMPS = [1262.0]                  # s, width, height
SLIDES = [(724, 32), (806, 30), (1096, 30)]                                                                      # corners in which the computer's car hangs its tail out: s, width
WASH = []
# the stream that runs over the beach, and shallow pools that the tide has left: s, d, half length, half width, depth
POOL = [(556, 0, 4.4, 9.0, .105), (402, 1.0, 3.6, .5, .03), (470, -.9, 4.2, .6, .03), (905, .9, 3.0, .45, .03)]
RIPPLE = [(206, 14, .5), (690, 14, .9), (782, 12, .8), (1066, 14, .8), (1398, 16, .7)]                           # washboard: s, half length, strength
MIDDLE = (-900.0, 700.0)                                                                                         # of the land that is drawn, 14 km wide

# ---- the coast (relief.py). Water line along the road (s, d), then on over points of the world until it is closed
SHORE = dict(along=[(0, -92), (60, -76), (120, -50), (180, -29), (240, -17), (300, -13), (380, -12.5), (460, -13), (540, -15), (600, -18), (680, -24), (760, -29), (840, -23), (920, -21), (990, -34), (1050, -56), (1130, -74), (1220, -80), (1300, -62), (1370, -38), (1440, -31), (1500, -44), (1560, -66), (1604, -84)],
             north=[(-600, 1940), (-700, 2090), (-860, 2180), (-930, 2300), (-900, 2520), (-960, 2830), (-1160, 3120), (-1440, 3310), (-1640, 3430), (-1700, 3650), (-1800, 4100), (-2500, 4600), (-3400, 4900), (-4300, 5350), (-5200, 5500), (-7000, 6400)],
             south=[(-7600, -7400), (-6300, -5700), (-5200, -4900), (-4900, -4400), (-4000, -3900), (-2900, -3500), (-2300, -2900), (-1900, -2350), (-1350, -2050), (-1150, -1700), (-900, -1500), (-640, -1150), (-480, -760), (-300, -440)])
FAR_SEA = -9000.0
STACKS = [(-985, 2235, 11, 24), (-1745, 3470, 16, 38), (-1010, -1640, 14, 30)]; ARCHES = []                       # what the sea has left standing in front of the headlands: x, y, radius, height above the water
RIDGE = [(1500, -3600), (1150, -1900), (980, -600), (1000, 500), (900, 1500), (700, 2500), (250, 3500), (-500, 4600), (-1600, 5700), (-3000, 6600)]
VALLEYS = [((250, 560), (1500, 420), 120, .8), ((250, 1180), (1500, 1500), 170, .75)]
# s, from the water to the foot of the cliff, height of the land above the sea, how steep it goes up there (3.4 = cliff, .4 = dunes and grass)
BEACH = [(0, 128, 11, .42), (90, 116, 14, .45), (150, 104, 24, 1.2), (215, 92, 36, 4.3), (300, 80, 41, 4.5), (400, 72, 37, 4.5), (480, 64, 26, 4.1), (528, 62, 9, .6), (556, 72, 5, .16), (588, 60, 10, .7), (630, 47, 33, 4.3), (700, 43, 45, 4.7), (780, 48, 49, 4.7), (850, 41, 44, 4.7), (930, 45, 36, 4.5), (985, 66, 22, 1.8), (1040, 104, 12, .5), (1130, 128, 10, .4), (1260, 132, 11, .4), (1340, 104, 18, .8), (1400, 88, 32, 4.1), (1480, 98, 38, 4.5), (1550, 116, 28, 2.0), (1604, 126, 14, .5)]
DUNES = [(-300, 1), (110, 1), (185, 0), (985, 0), (1050, 1), (1330, 1), (1395, 0), (1500, 0), (1565, 1), (1904, 1)]                                                                    # s, 1 = dunes on both sides of the track
STREAM = [(556, -26), (557, -12), (556, -4), (556, 4), (551, 14), (560, 34), (552, 60), (566, 95), (556, 130)]   # s, d: its bed, from the sea up into its valley
CAPE = [(-1420, 3560, 360, 118), (-760, 2330, 190, 26), (-4600, 5500, 700, 120), (-2300, -3300, 600, 60)]         # headlands that stand higher: x, y, half width, metres more
# how the ground runs across the road: s, left, right; + = the land rises away from it
SLOPE = [(0, .05, .08), (110, -.03, .07), (200, -.055, .05), (520, -.055, .045), (700, -.05, .05), (960, -.05, .05), (1060, .02, .10), (1290, .02, .10), (1380, -.05, .05), (1500, -.04, .05), (1604, .05, .08)]

# ---- beside the road
PLANTS = (17, 18)                                                                                                # random numbers of the plants, left and right
SPRINGS = []; BIRCHES = PINES = ROWANS = WOOD = []
GORSE = [(505, 535, 1, .7), (578, 612, 1, .8), (1010, 1320, 1, .30), (0, 120, 1, .25)]                            # from s to s, side, how much of the ground
HEDGES = []
TAPES = [(236, 288, 6.6), (640, 692, -6.4), (748, 806, 6.4), (836, 888, -6.4)]                                     # the same places as in PLAN
BOARDS = [(690, 3.7, -1), (770, -3.7, 1), (870, 3.7, -1), (1062, -3.7, 1), (1150, 3.7, -1)]; SIGNS = [("bend", 1040, 3.8), ("bend", 660, 3.8)]
PLAN = [(0, [("board", 157, 159, 770, -3.7), ("board", 667, 669, 1062, -3.7), ("board", 403, 405, 690, 3.7), ("board", 751, 753, 870, 3.7), ("board", 1375, 1377, 1150, 3.7),
             ("sign", 507, 509, 660, 3.8), ("sign", 1009, 1011, 1040, 3.8), ("tape", 195, 253, 748, 6.4), ("tape", 429, 481, 640, -6.4), ("tape", 785, 851, 236, 6.6), ("tape", 929, 976, 836, -6.4)])]
CLOSE = False; SAND = True; POSTS = False; LITTER = dict(litter_leaf=0, litter_stone=.03, litter_crumb=0, litter_mud=0, litter_twig=.15, litter_sprout=0, litter_moss=0)                                                                        # no posts and fences of a road
# single blocks beside the track that the cliff has thrown down there: s, d, size. Many more lie at the foot of the wall
BLOCKS = [(688, 7.6, 1.5), (694, 9.2, 2.3), (741, 8.4, 1.8), (786, 7.4, 1.6), (791, 9.4, 2.4), (799, 8.6, 1.2), (828, -7.2, 1.3), (836, -8.8, 2.0), (872, 7.3, 1.5), (879, 9.0, 2.5), (884, 7.9, .9), (914, 8.2, 1.7), (926, -8.6, 1.5), (386, 9.6, 1.6), (450, 8.8, 1.2), (1430, 9.0, 1.7), (1441, 8.0, 1.1)]

# ---- light (light.py)
LIGHT = dict(ds=2.0, evening=0.0, strips=4)
SUN = (238.0, 31.0)                                                                                              # azimuth, elevation in degrees: the same numbers as in src/game/stage.ts. An afternoon sun over the sea: it lights the cliffs
RAIN = [(0, 0), (1604, 0)]
# what people have left on the beach (pipeline/dorset/things.py). Huts: s of the first, number, d of their middle, metres from one to the next; boats: s, d, turn against the road, paint, inside, keel up; groynes: s and where they begin; flags: from, to, metres; colours with 4 bits each
THINGS = dict(HUTS=[(136, 13, 16.5, 3.05), (1455, 15, 14.5, 3.05)], BOATS=[(520, -8.6, 62, 0x27A, 0xDDC, False), (526, -10.4, 75, 0xEEE, 0xA75, False), (532.5, -9.2, 100, 0xC33, 0x986, True), (594, 11.5, -70, 0x4A8, 0xEEE, False), (205, 13.0, 40, 0xEB4, 0xDDC, True), (1430, 13.5, 80, 0x27A, 0xEEE, False)],
              GROYNES=[(236, -8.8), (274, -9.2), (312, -8.6), (350, -8.6), (388, -8.8), (426, -9.0), (1400, -9.2), (1436, -9.0)], FLAGS=[(172, 530, 26), (586, 980, 26), (1390, 1482, 23)], FLAG_D=5.0,
              PAINT=[(0x6BC, 0xEEE), (0xF9A, 0xEEE), (0xFD6, 0xEEE), (0x8CA, 0xEEE), (0xEEE, 0x38B), (0xEEE, 0xD55), (0x59A, 0xFD8), (0xFB8, 0xEEE), (0xAAD, 0xEEE), (0xD66, 0xEEE), (0xBDC, 0x487)])
