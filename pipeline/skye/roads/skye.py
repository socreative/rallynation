"""The first road of Skye: 1604 m, as long as Trollvei, so that start boards, splits and finish stand at the same distances."""
L = 1604.0
#         length, radius (+ right, - left, 0 straight); the last one is cut to fit
SEG = [(80, 0), (95, 150), (45, 0), (120, -170), (105, 0), (70, 85), (55, 0), (96, -35), (60, 0), (112, 92), (105, 0), (90, -210), (60, 0), (58, 56), (28, 0), (66, -52), (80, 0), (105, 150), (45, 0), (70, -95), (60, 0)]
# s, height of the road. Both ends lie on the top of a rise: the road beyond, which is a mirror image, sinks out of sight
HEIGHT = [(0, 15.0), (45, 14.6), (100, 12.6), (170, 9.0), (250, 5.6), (330, 3.2), (400, 2.4), (470, 3.8), (540, 7.4), (610, 11.6), (680, 14.6), (750, 16.6), (815, 17.4), (870, 16.4), (930, 12.6), (990, 9.6), (1050, 9.0), (1110, 10.8), (1180, 10.2), (1250, 7.6), (1320, 6.6), (1400, 8.6), (1470, 11.6), (1540, 14.4), (1604, 15.6)]
HUMPS = [(890, 8.0, .42), (372, 6.0, .16)]; JUMP = 890.0                                                         # s, width, height: a jump over the brow, a hump at the bottom of the first descent
SLIDES = [(616, 40), (1120, 30), (1212, 30)]                                                                     # corners in which the computer's car hangs its tail out: s, width
# gravel over the road: s, half length, side, strength; standing water: s, d, half length, half width, depth
WASH = [(128, 10, -1, .8), (262, 14, 1, .9), (338, 12, -1, .7), (470, 13, 1, .9), (548, 9, -1, .6), (596, 12, -1, 1.0), (636, 13, 1, .9), (742, 15, -1, .8), (905, 12, 1, .7), (1008, 12, 1, .8), (1112, 14, -1, .9), (1204, 11, 1, .9), (1330, 13, -1, .7), (1452, 12, 1, .7)]
POOL = [(38, 1.4, 5, .55, .02), (96, -1.3, 7, .5, .025), (150, 1.1, 5, .6, .025), (205, -1.0, 4, .7, .025), (258, 1.3, 7, .55, .03), (318, -1.35, 6, .5, .03), (352, .9, 5, .9, .04), (384, -1.1, 9, .8, .05), (402, 1.2, 8, .8, .05), (447, -1.3, 6, .6, .03), (502, 1.2, 6, .6, .03),
        (560, -1.2, 5, .6, .025), (618, 1.0, 5, .7, .03), (690, -1.3, 7, .5, .025), (770, 1.2, 6, .6, .03), (846, -1.0, 5, .7, .025), (955, 1.2, 7, .6, .03), (1012, -1.1, 8, .8, .045), (1040, 1.0, 7, .9, .05), (1072, -1.3, 6, .6, .03), (1140, 1.2, 5, .6, .025), (1216, -1.1, 6, .6, .03),
        (1286, 1.0, 9, .8, .05), (1312, -1.2, 8, .8, .045), (1368, 1.3, 6, .6, .03), (1436, -1.1, 6, .6, .03), (1512, 1.2, 7, .5, .025)]
# how the hillside runs across the road: s, left, right; + = the land rises away from it
SLOPE = [(0, -.06, -.08), (60, -.05, -.06), (150, .10, -.10), (240, .20, -.16), (330, .10, .02), (400, .03, .05), (470, -.05, .16), (540, -.06, .26), (610, .04, .34), (680, -.03, .30), (750, -.14, .26), (830, -.20, .16), (900, -.12, .10), (980, .08, .02), (1060, .20, -.08),
         (1130, .24, -.14), (1200, .10, .04), (1280, .02, .12), (1360, .03, .20), (1440, -.06, .16), (1530, -.07, -.04), (1604, -.06, -.07)]

# ---- beside the road
PLANTS = (3, 4)                                                                                                 # random numbers of the plants, left and right
BIRCHES = [(372, -34, 7, 9), (1024, 38, 8, 10), (1306, -30, 6, 8), (705, 46, 5, 7)]                              # in the shelter of a burn: s, d, how many, how far apart
PINES = [(236, 52), (1168, -47)]; ROWANS = [(352, -17), (384, -20), (1012, 19), (1290, -18), (620, 15)]
WOOD = [("root_plate", 1040.0, 47.0, .9, 40.0, 0), ("stump", 1030.0, 31.0, 1.0, 0.0, 0), ("log", 366.0, -29.0, 1.0, 70.0, 1)]
TAPES = [(546, 604, 6.4), (1094, 1146, -6.2), (1180, 1246, 6.4), (765, 812, -6.2)]                               # the same places as in PLAN
BOARDS = [(734, -3.6, 1), (1097, -3.6, 1), (578, 3.6, -1), (1188, 3.6, -1), (222, 3.6, -1)]; SIGNS = [("pass", 300, 3.7), ("bend", 505, 3.7)]
# move.py: which things of Trollvei go where. One list for every time its posts, fences and culverts are used, with the metres by which they move along;
# type, from s to s of Trollvei, new s of the first one, new distance from the middle (None = as it was)
PLAN = [(0, [("board", 157, 159, 734, -3.6), ("board", 667, 669, 1097, -3.6), ("board", 403, 405, 578, 3.6), ("board", 751, 753, 1188, 3.6), ("board", 1375, 1377, 222, 3.6),
             ("sign", 507, 509, 300, 3.7), ("sign", 1009, 1011, 505, 3.7), ("tape", 195, 253, 546, 6.4), ("tape", 429, 481, 1094, -6.2), ("tape", 785, 851, 1180, 6.4), ("tape", 929, 976, 765, -6.2)])]

# ---- the country around it, metres in the world of the stage (relief.py)
MIDDLE = (-300.0, 500.0)
#         middle, radius, how fast it rises
CONES = [((-900, 4250), 1050, 1.00), ((-1750, 2850), 620, .34), ((350, 4700), 1150, .95), ((1750, 3950), 900, .72), ((2900, 2500), 1000, .60), ((-2350, -2300), 1300, .62), ((900, -3100), 1500, .50)]
RIDGE = [(-4450, 2000), (-4600, 2750), (-4100, 3550), (-3300, 4100), (-2500, 4450)]                              # the black Cuillin: an arc that is open towards the road, north of the evening sun (azimuth -100)
SCARP = [(4100, -2600), (3700, -900), (3950, 900), (4400, 2600)]
LOCH = [(-1500, -1500), (-1750, -500), (-2050, 300), (-2250, 1050)]
OPEN = [(-2500, 250), (-4200, -150), (-7300, -500)]                                                             # and the sea into which it opens: the sun goes down over it
SHORE = CLIFF = None; CLOSE = False                                                                             # CLOSE: stretches of the road come so close to each other that plants of one would stand on the other

# ---- light (light.py): metres between two places of the light volume, where the volume of the evening begins; strips of the picture of the ground by day
LIGHT = dict(ds=2.0, evening=1040.0, strips=4)
RAIN = [(0, .8), (60, .9), (230, .85), (300, .6), (560, .35), (690, .45), (760, .8), (1040, .75), (1130, .4), (1255, 0), (1604, 0)]
