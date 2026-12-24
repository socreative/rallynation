"""Kuusijarvi ("spruce lake"): the first road in Finland, gravel, 1604 m like Trollvei, so that start boards, splits and finish stand at the same distances. Fast bends, long crests, two jumps."""
L = 1604.0
#         length, radius (+ right, - left, 0 straight); the last one is cut to fit
SEG = [(80, 0), (115, 170), (30, 0), (105, -130), (50, 0), (130, 200), (105, -160), (85, 0), (75, 80), (40, 0), (68, -60), (55, 0), (105, 140), (115, -230), (100, 0), (75, 95), (85, -110), (186, 0)]
# s, height of the road. Both ends lie on the top of a rise: the road beyond, which is a mirror image, sinks out of sight
HEIGHT = [(0, 9.0), (45, 8.8), (110, 6.6), (180, 3.6), (240, 2.8), (300, 4.4), (360, 7.4), (420, 8.6), (480, 6.8), (540, 4.4), (600, 5.8), (650, 9.2), (700, 8.0), (755, 5.0), (820, 2.8), (890, 3.4), (955, 6.0), (1030, 8.8), (1090, 9.4), (1150, 11.8), (1212, 15.2), (1265, 13.6), (1320, 9.8), (1385, 7.6), (1450, 8.6), (1525, 11.0), (1604, 11.8)]
HUMPS = [(650, 8.0, .40), (1212, 9.0, .46), (112, 7.0, .14)]; JUMP = 1212.0; JUMPS = [650.0, 1212.0]                 # s, width, height; what the co-driver calls a jump
SLIDES = [(848, 32), (738, 30), (1296, 30)]                                                                      # bends in which the film's car hangs its tail out: s, width
WASH = []                                                                                                        # gravel on tarmac: there is no tarmac
# standing water: s, d, half length, half width, depth. Few, in the hollows
POOL = [(228, -.85, 3.0, .32, .035), (246, .9, 4.0, .36, .04), (252, -1.0, 2.2, .30, .03), (548, .8, 3.0, .34, .035), (556, -.95, 2.6, .30, .03), (818, -.8, 3.4, .36, .045), (836, .95, 4.4, .40, .05), (846, -.9, 2.4, .30, .035), (1396, .85, 3.0, .34, .035), (1412, -.9, 3.6, .34, .04)]
# washboard: s, half length, strength. Where everybody brakes, and where everybody spins the wheels again
RIPPLE = [(214, 16, .8), (688, 14, 1.0), (802, 14, 1.0), (894, 14, .7), (1246, 15, .9), (1432, 16, .6), (508, 12, .5)]
# how the ground runs across the road: s, left, right; + = the land rises away from it
SLOPE = [(0, .06, -.04), (120, .12, -.08), (230, .05, .06), (330, -.05, .14), (420, -.08, .10), (540, .06, .03), (650, .16, -.10), (740, .10, -.12), (830, .03, -.02), (930, -.03, .05), (1040, .10, -.06), (1150, .14, -.12), (1240, .08, -.10), (1340, -.04, .08), (1420, .02, .06), (1530, .05, -.03), (1604, .05, -.03)]

# ---- the wood: s, metres from the middle of the road to the first trees (left, right), how dense (left, right), share of dark spruces, share of birches (left, right)
ZONE = [(0, 7.2, 6.8, .90, .92, .10, .35, .25), (110, 6.4, 7.4, .95, .85, .15, .25, .45), (220, 6.0, 6.0, 1.0, 1.0, .55, .15, .20), (300, 6.8, 6.2, .90, .95, .30, .40, .25), (400, 8.5, 7.0, .75, .85, .05, .55, .35), (500, 7.0, 7.0, .90, .90, .15, .30, .40), (590, 6.0, 6.4, .95, .95, .20, .20, .20),
        (680, 7.4, 9.5, .85, .65, .05, .35, .55), (760, 6.6, 12, .90, .50, .10, .40, .65), (850, 7.0, 18, .90, .35, .10, .35, .70), (950, 7.4, 14, .85, .50, .05, .45, .60), (1040, 6.2, 6.8, .95, .95, .20, .20, .25), (1130, 6.0, 6.0, 1.0, 1.0, .45, .12, .15), (1232, 7.6, 8.4, .80, .75, .05, .35, .40),
        (1330, 6.4, 6.4, .95, .95, .25, .30, .30), (1430, 6.8, 7.4, .90, .85, .15, .45, .40), (1530, 7.0, 6.6, .90, .92, .10, .30, .30), (1604, 7.0, 6.8, .92, .92, .10, .30, .28)]
PINE = .62                                                                                                       # share of pines among the trees that are neither birch nor dark spruce
PLANTS = (5, 6)                                                                                                  # random numbers of the verges, left and right
MEADOW = [(700, 990, 1)]                                                                                         # high grass instead of forest floor up to the trees: from s to s, side
SOLO = [("boulder", 262.0, -5.6, 1.0, 10, 3), ("boulder", 268.0, -6.6, .9, 120, 4), ("boulder", 612.0, 5.6, 1.0, 60, 3), ("boulder", 1118.0, 5.5, 1.1, 40, 4), ("boulder", 1122.0, 6.4, .8, 0, 2), ("log", 446.0, -7.2, 1.0, 24, 2), ("log", 1064.0, -7.4, 1.1, 70, 0), ("stump", 560.0, -6.2, 1.0, 0, 2), ("stump", 1392.0, 6.4, 1.0, 0, 0), ("root_plate", 1146.0, -9.0, 1.0, 65, 0),
        ("birch", 706.0, 7.4, 1.0, 0, 0), ("birch", 716.0, 8.8, .95, 90, 1), ("birch", 921.0, 8.6, 1.05, 30, 0), ("birch", 934.0, 10.2, .9, 200, 0), ("birch", 1240.0, -7.0, 1.0, 0, 0), ("birch", 386.0, -7.4, .95, 40, 1), ("rowan", 812.0, 7.6, 1.0, 0, 0), ("pine", 872.0, 13.5, 1.1, 0, 0), ("pine", 1254.0, 8.0, 1.05, 60, 1), ("pine", 1212.0, -7.2, 1.0, 0, 1)]

TAPES = [(712, 768, -6.0), (822, 880, 6.2), (1268, 1320, -6.0)]                                                  # outside of the bends; the same places as in PLAN
BOARDS = [(690, -3.7, 1), (808, 3.7, -1), (1250, -3.7, 1), (216, 3.7, -1)]; SIGNS = [("moose", 520, 3.8), ("bend", 790, 3.8), ("moose", 1080, 3.8)]
# pipeline/skye/move.py: which things of Trollvei go where: type, from s to s of Trollvei, new s of the first one, new distance from the middle (None = as it was)
PLAN = [(0, [("board", 157, 159, 690, -3.7), ("board", 403, 405, 808, 3.7), ("board", 667, 669, 1250, -3.7), ("board", 751, 753, 216, 3.7),
             ("sign", 261, 263, 520, 3.8), ("sign", 1009, 1011, 790, 3.8), ("sign", 1289, 1291, 1080, 3.8), ("tape", 195, 252, 712, -6.0), ("tape", 785, 851, 822, 6.2), ("tape", 929, 976, 1268, -6.0)])]
CLOSE = False

# ---- light (light.py)
LIGHT = dict(ds=2.0, evening=0.0, strips=4)
SUN = (28.0, 36.0)                                                                                               # azimuth, elevation in degrees: the same numbers as in src/game/stage.ts. Ahead of the driver, so that leaves and dust glow
RAIN = [(0, 0), (1604, 0)]
