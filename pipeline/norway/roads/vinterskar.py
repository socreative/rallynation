"""Vinterskar ("winter gap"): the road of ravneskar.py in March. The line, the mountains and the tunnel are the same; snow lies on everything, a plough has pushed it into banks along both sides, and the fjord is frozen (pipeline/norway/over_snow.py)."""
import os as _os, runpy as _runpy
globals().update({k: v for k, v in _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "ravneskar.py")).items() if not k.startswith("__")})

WINTER = True
DEEP = .42                                                                                                       # metres of snow beside the road
# the banks that the plough has left: s, height left, height right, over the road. Low where the road is held up by a wall above the fjord, higher in the wood; on the pass the wind blows the snow together until the plough cuts a trench through it
BANKS = [(0, .62, .66), (200, .58, .70), (420, .54, .66), (640, .58, .74), (800, .60, .72), (1000, .66, .74), (1220, .78, .80), (1500, .82, .84), (1700, .84, .86), (1900, .90, .88), (2200, .92, .95), (2450, 1.0, 1.0), (2620, 1.15, 1.2), (2760, 1.5, 1.6), (2880, 1.9, 1.8), (2990, 1.7, 1.9), (3100, 1.3, 1.4), (3208, 1.1, 1.1)]
WASH, POOL = [], []                                                                                              # neither gravel nor water on the road
POSTS = False; POLES = 26.0                                                                                      # no kerb posts, but tall sticks in the banks, so that the plough finds the road: one every so many metres on each side
LITTER = {k: 0 for k in ("litter_leaf", "litter_stone", "litter_crumb", "litter_mud", "litter_twig", "litter_sprout", "litter_moss", "litter_spray", "litter_needle", "litter_cone", "litter_grit")}
SOLO = [q for q in SOLO if q[0] not in ("log", "root_plate")]
