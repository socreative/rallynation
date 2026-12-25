"""Winspit: white gravel through an old limestone quarry above the sea, 1604 m. From the turf of the plateau through a cutting and under an arch down into the pit, around a pool, between stacks of blocks, up two ramps with a hairpin, over a crest and along the edge of the cliffs, the sea on the left. A quarry of this name lies on the real coast; this one is invented."""
L = 1604.0
#         length, radius (+ right, - left, 0 straight); the last one is cut to fit
SEG = [(75, 0), (70, 100), (30, 0), (60, -85), (55, 0), (70, 60), (45, 0), (90, -50), (40, 0), (55, 48), (50, 0), (60, 40), (70, 0), (80, -26), (85, 0), (65, 55), (60, 0), (88, -160), (45, 0), (184, 230), (30, 0), (50, -190), (147, 0)]
VIEW = (150.0, 600.0, 1500.0)
# s, height of the road. The sea is at -6, the plateau at about 38, the floor of the pit at 17
HEIGHT = [(0, 38.4), (60, 38.6), (130, 37.8), (190, 35.8), (250, 30.8), (300, 25.4), (350, 20.2), (390, 17.7), (430, 17.0), (540, 17.0), (640, 17.2), (690, 18.2), (760, 22.2), (810, 24.6), (850, 26.6), (930, 32.2), (985, 36.2), (1030, 38.8), (1080, 37.6), (1140, 37.6), (1200, 38.0), (1260, 38.5), (1330, 38.0), (1380, 35.8), (1430, 32.0), (1480, 32.4), (1530, 36.2), (1570, 38.2), (1604, 38.6)]
HUMPS = [(1030, 8.0, .60), (606, 7.0, .22), (1292, 10.0, .20), (150, 7.0, .14)]; JUMP = 1030.0; JUMPS = [1030.0]     # s, width, height
SLIDES = [(462, 34), (806, 30), (668, 26)]                                                                       # corners in which the computer's car hangs its tail out: s, width
WASH = []
POOL = [(372, 1.0, 2.6, .5, .045), (398, -.9, 3.2, .55, .05), (520, .9, 3.0, .5, .045), (548, -1.0, 2.2, .45, .04), (632, .9, 2.8, .5, .05), (1112, -.9, 2.4, .45, .04), (1436, .8, 3.4, .6, .05), (1450, -.9, 2.6, .5, .045)]      # puddles on a wet day: s, d, half length, half width, depth
RIPPLE = [(278, 14, .8), (392, 12, 1.0), (646, 12, .9), (766, 14, 1.0), (930, 14, .8), (1064, 14, .8), (1366, 14, .7)]                                                          # washboard: s, half length, strength
MIDDLE = (-900.0, 700.0)                                                                                         # of the land that is drawn, 14 km wide

# ---- the coast (relief.py). Water line near the road, points of the world, then on over points of the world until it is closed
SHORE = dict(near=[(-228, -40), (-206, 60), (-186, 160), (-152, 240), (-140, 310), (-150, 370), (-152, 445), (-134, 520), (-120, 600), (-95, 680), (-40, 740), (30, 750), (88, 784), (108, 815), (106, 855), (94, 900), (88, 945), (90, 995), (98, 1045), (100, 1090), (70, 1128), (10, 1175), (-60, 1250), (-112, 1322)],
             north=[(-160, 1400), (-260, 1600), (-310, 1850), (-190, 2080), (-280, 2350), (-640, 2520), (-780, 2700), (-660, 2960), (-900, 3300), (-1500, 3500), (-1900, 3400), (-2050, 3650), (-1800, 4100), (-2400, 4700), (-3600, 5000), (-4300, 5600), (-5600, 5900), (-7600, 7000)],
             south=[(-7600, -7400), (-6000, -5600), (-5100, -4700), (-4300, -4300), (-3700, -3700), (-2700, -3350), (-2300, -2800), (-1700, -2500), (-1300, -2050), (-1150, -1500), (-700, -1250), (-520, -800), (-330, -420)])
FAR_SEA = -9000.0
STACKS = [(-330, 1560, 10, 30), (-352, 1602, 7, 20), (-845, 2760, 14, 42), (-390, -560, 11, 30)]; ARCHES = [(-300, 1890, 250, 95, 20, 52)]    # what the sea has left standing: x, y, radius, height above the water; the arch as beside Worbarrow
RIDGE = [(1500, -3600), (1250, -1900), (1050, -600), (1080, 500), (1000, 1500), (820, 2500), (350, 3500), (-400, 4600), (-1500, 5700), (-2900, 6600)]
VALLEYS = [((420, 200), (1600, 0), 130, .8), ((450, 1350), (1600, 1600), 170, .75)]
SLOPE = [(0, .0, .0), (1604, .0, .0)]

# ---- the quarry (relief.py)
TOP = 38.0                                                                                                       # height of the plateau at the pit
# pits: closed lines of the world, height of the floor, benches from the top: (height of the wall, width of the ledge below it)
PITS = [dict(ring=[(40, 288), (34, 340), (48, 396), (58, 418), (-20, 414), (-140, 408), (-140, 478), (-20, 486), (64, 474), (70, 520), (84, 566), (104, 606), (150, 628), (196, 610), (238, 588), (276, 578), (306, 606), (338, 590), (352, 540), (346, 470), (328, 402), (288, 338), (226, 306), (150, 296), (96, 290)], floor=17.0, walls=[(8.0, 6.0), (7.0, 5.0), (12.0, 0)])]
LAKE = dict(x=111.0, y=396.0, a=40.0, b=29.0, turn=60.0, level=16.72, deep=1.75)                                  # the pool in the pit: middle, half axes, turn, height of the water, depth
HEAPS = [(300, 452, 30, 13), (262, 482, 20, 8), (210, 396, 21, 8), (252, 340, 24, 10), (92, 566, 14, 5), (222, 500, 17, 7), (212, 742, 16, 5), (242, 756, 13, 4)]                 # heaps of waste: x, y, radius of the foot, height

# ---- beside the road
PLANTS = (27, 28)                                                                                                # random numbers of the plants, left and right
SPRINGS = []; BIRCHES = PINES = ROWANS = WOOD = []
GORSE = [(0, 180, -1, .35), (0, 180, 1, .5), (1040, 1180, 1, .4), (1240, 1380, 1, .45), (1500, 1604, 1, .5), (1520, 1604, -1, .4)]    # from s to s, side, how much of the ground
HEDGES = []
TAPES = [(436, 488, 6.4), (782, 832, 6.2), (1204, 1262, -6.4), (560, 608, -6.4)]                                 # the same places as in PLAN
BOARDS = [(404, 3.9, -1), (532, -3.9, 1), (638, -3.9, 1), (752, 3.9, -1), (930, -3.9, 1)]; SIGNS = [("bend", 268, 3.9), ("bend", 738, 3.9)]
PLAN = [(0, [("board", 157, 159, 532, -3.9), ("board", 667, 669, 638, -3.9), ("board", 403, 405, 404, 3.9), ("board", 751, 753, 752, 3.9), ("board", 1375, 1377, 930, -3.9),
             ("sign", 507, 509, 268, 3.9), ("sign", 1009, 1011, 738, 3.9), ("tape", 195, 253, 1204, -6.4), ("tape", 429, 481, 436, 6.4), ("tape", 785, 836, 782, 6.2), ("tape", 929, 976, 560, -6.4)])]
CLOSE = True; SAND = QUARRY = True; POSTS = False; LITTER = dict(litter_leaf=0, litter_stone=1, litter_crumb=1, litter_mud=0, litter_twig=0, litter_sprout=0, litter_moss=0)    # SAND: no tarmac, no ditch, no posts and fences of a road

THINGS = dict(FLAGS=[(30, 170, 28), (412, 640, 28), (1066, 1354, 28)], FLAG_D=4.9)                                # canes with a small flag (things.py)
# what stands in the quarry (yard.py): s, thickness | x, y of the front, where it looks, length | s, d, turn, blocks side by side, on top of each other | from s to s, d, distance of the blocks | from s to s, d of a dry stone wall | x, y, where it looks
# The pool lies straight ahead when one comes out of the arch.
YARD = dict(ARCH=[(277, 6.5)], GALLERIES=[(92, 516, 103, 34), (177, 598, 201, 38)], STACKS=[(498, -11.5, 12, 6, 3), (572, 12.0, -10, 5, 2), (642, -12.5, 25, 6, 3), (416, 10.5, 6, 4, 3), (424, 14.5, 4, 3, 2)],
            ROWS=[(318, 362, -5.9, 4.2), (324, 352, 5.9, 4.2), (700, 772, 5.8, 4.2), (780, 836, 7.1, 3.1), (806, 846, -5.8, 4.0)], WALLS=[(6, 172, -10.0, [(88, 98)]), (28, 150, 11.0), (1062, 1186, 11.0, [(1110, 1120)]), (1562, 1602, -9.5), (1564, 1602, 10.0)],
            MACHINES=[("derrick", 88, 446, 160), ("excavator", 205.5, 512.5, 127), ("dumper", 208, 525, 95), ("blue", 173, 331, 72), ("rust", 182, 336, 58)])

# ---- light (light.py)
LIGHT = dict(ds=2.0, evening=0.0, strips=4)
SUN = (214.0, 43.0)                                                                                              # azimuth, elevation in degrees: the same numbers as in src/game/stage.ts. From the south-west over the sea: it lights the walls ahead
RAIN = [(0, 0), (1604, 0)]
