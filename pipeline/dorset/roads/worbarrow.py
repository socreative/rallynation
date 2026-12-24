"""Worbarrow: a narrow road along the chalk cliffs of Dorset, 1604 m. It dips to the head of two bays and climbs over the headlands between them, the sea always on the right. No real road: Povington Hill, Gad Cliff and the bays of Purbeck were the idea."""
L = 1604.0
#         length, radius (+ right, - left, 0 straight); the last one is cut to fit
SEG = [(85, 0), (100, -120), (55, 0), (125, 140), (45, 0), (105, 88), (95, 0), (82, -58), (70, 0), (85, -165), (105, 0), (72, 72), (55, 0), (95, -105), (45, 0), (95, 82), (90, 0), (90, -170), (130, 0)]
# s, height of the road. Both ends lie on the top of a rise: the road beyond, which is a mirror image, sinks out of sight
HEIGHT = [(0, 56.0), (45, 55.6), (115, 51.0), (200, 41.5), (285, 35.0), (370, 32.6), (450, 36.0), (530, 44.0), (600, 50.0), (650, 51.6), (710, 49.0), (780, 45.6), (840, 48.4), (888, 52.6), (945, 48.4), (1010, 41.0), (1080, 35.4), (1140, 34.0), (1210, 37.6), (1290, 46.0), (1345, 51.4), (1400, 52.0), (1470, 54.6), (1540, 56.4), (1604, 56.8)]
HUMPS = [(888, 8.0, .36), (1345, 7.5, .22), (150, 6.0, .10)]; JUMP = 888.0; JUMPS = [888.0]                      # s, width, height
SLIDES = [(652, 34), (458, 32), (984, 28)]                                                                       # corners in which the computer's car hangs its tail out: s, width
WASH = []; POOL = []
MIDDLE = (900.0, 700.0)                                                                                          # of the land that is drawn, 14 km wide

# ---- the coast (relief.py). Water line along the road (s, d), then on over points of the world until it is closed: headland behind headland to the north and to the south
SHORE = dict(along=[(0, 262), (55, 196), (120, 128), (200, 78), (290, 56), (380, 50), (460, 50), (540, 54), (610, 56), (652, 54), (720, 52), (800, 58), (888, 62), (960, 56), (1040, 50), (1130, 47), (1210, 50), (1300, 58), (1380, 70), (1460, 114), (1530, 186), (1604, 262)],
             north=[(380, 1640), (300, 1830), (330, 2050), (560, 2230), (840, 2330), (900, 2440), (760, 2620), (700, 2860), (860, 3100), (1230, 3260), (1420, 3330), (1400, 3520), (1290, 3800), (1500, 4120), (1980, 4300), (2250, 4420), (2180, 4700), (2300, 5200), (2900, 5500), (3300, 5900), (3400, 6600), (3600, 9000)],
             south=[(3600, -8000), (2100, -6200), (1500, -5700), (1450, -5000), (1250, -4500), (900, -4200), (1050, -3800), (1000, -3450), (640, -3150), (560, -2700), (700, -2350), (660, -2100), (380, -1900), (300, -1550), (460, -1250), (470, -1050), (260, -860), (190, -620), (300, -400), (330, -230)])
FAR_SEA = 9000.0                                                                                                 # from the last point of the north due east, and back to the first one of the south
STACKS = [(195, 255, 13, 46), (228, 232, 8, 35), (166, 288, 6, 22), (560, 2130, 15, 40), (612, 2100, 10, 30), (648, 2082, 7, 18), (925, 3170, 18, 44)]                      # what the sea has left standing in front of the headlands: x, y, radius, height above the water
ARCHES = [(24, 1140, 125, 122, 22, 60)]                                                                           # a wall of rock with a gate: where it leaves the land, its direction, length, width, height. As high as the cliffs, or the driver would see only its back
RIDGE = [(-1000, -3600), (-720, -1900), (-600, -600), (-610, 500), (-560, 1500), (-430, 2500), (-150, 3400), (350, 4300), (900, 5400), (1700, 7000)]   # the long back of the downs, inland
VALLEYS = [((-20, 392), (-900, 250), 105, .80), ((60, 1080), (-1000, 1300), 120, .70), ((520, 2300), (-700, 2750), 150, .65), ((160, -900), (-1200, -1150), 160, .75)]                  # dry valleys that cut through it: from, to, half width, share of its height that is gone
# how the ground runs across the road: s, left, right; + = the land rises away from it. Left the down, right the grass that falls towards the edge, so that the driver sees the water
SLOPE = [(0, .10, -.05), (90, .12, -.06), (170, .16, -.09), (260, .20, -.10), (370, .22, -.09), (470, .16, -.08), (560, .10, -.07), (640, .04, -.06), (720, .12, -.08), (800, .14, -.10), (888, .10, -.09), (980, .16, -.10), (1080, .24, -.11), (1180, .22, -.10), (1280, .14, -.08), (1380, .08, -.07), (1480, .10, -.06), (1604, .10, -.05)]

# ---- beside the road
PLANTS = (7, 8)                                                                                                  # random numbers of the plants, left and right
SPRINGS = [374, 1136]                                                                                            # on the left, at the bottom of the two valleys: chalk lets the water out only there
BIRCHES = PINES = ROWANS = WOOD = []
GORSE = [(20, 150, -1, .8), (150, 330, -1, 1.0), (330, 520, -1, .5), (560, 700, -1, .9), (700, 860, -1, .5), (900, 1130, -1, 1.0), (1130, 1300, -1, .7), (1300, 1604, -1, .6), (60, 230, 1, .5), (230, 420, 1, .25), (520, 640, 1, .35), (690, 860, 1, .3), (930, 1010, 1, .35), (1220, 1420, 1, .3), (1420, 1604, 1, .6)]    # yellow gorse: from s to s, side, how much of the ground
HEDGES = [(0, 118, -8.2, 0), (1402, 1604, -8.6, 0), (1450, 1604, 9.2, 0), (520, 520, -9, -128), (872, 872, -10, -128), (1335, 1335, -9, -128), (118, 118, -8.2, -128)]   # hawthorn: from s to s along the road at d; or, both the same, from d to d away from it
TAPES = [(384, 434, 6.4), (952, 1004, 6.4), (1086, 1138, -6.2), (614, 666, -6.2)]                                 # the same places as in PLAN
BOARDS = [(424, 3.6, -1), (616, -3.6, 1), (945, 3.6, -1), (1072, -3.6, 1), (1222, 3.6, -1)]; SIGNS = [("bend", 586, 3.7), ("bend", 1046, 3.7)]
# pipeline/skye/move.py: which things of Trollvei go where: type, from s to s of Trollvei, new s of the first one, new distance from the middle (None = as it was)
PLAN = [(0, [("board", 157, 159, 616, -3.6), ("board", 667, 669, 1072, -3.6), ("board", 403, 405, 424, 3.6), ("board", 751, 753, 945, 3.6), ("board", 1375, 1377, 1222, 3.6),
             ("sign", 507, 509, 586, 3.7), ("sign", 1009, 1011, 1046, 3.7), ("tape", 195, 253, 384, 6.4), ("tape", 429, 481, 1086, -6.2), ("tape", 785, 851, 952, 6.4), ("tape", 929, 976, 614, -6.2)])]
CLOSE = False

# ---- light (light.py)
LIGHT = dict(ds=2.0, evening=0.0, strips=4)
SUN = (130.0, 42.0)                                                                                              # azimuth, elevation in degrees: the same numbers as in src/game/stage.ts. Over the sea behind the driver, so that the cliffs ahead are lit
RAIN = [(0, 0), (1604, 0)]
