

# ================================================================ winter: what is left of the plants (pipeline/norway/setup.py puts this behind over_relief.py for a road with WINTER)
_autumn = dry; UNDER = dict(grass_tall=.16, stump=.12, boulder=.16)                                               # the rest stands in the snow as deep as it lies
GONE = ("grass_short", "sedge", "heather", "fern", "bracken", "berry", "moss", "stick", "stone", "leaf", "log")


def dry(q, name=""):
    """The snow covers everything low. Trees and shrubs stand in it, a few dead blades and the tops of the larger stones look out."""
    q = _autumn(q, name); n = len(q["p"]); r = np.random.default_rng(47); k = np.zeros(n, bool) if name in GONE else r.random(n) < .10 if name == "grass_tall" else np.ones(n, bool)
    if name == "grass_tall" and n: _, d = place(q["p"][:, :2].astype(float)); k &= np.abs(d) > 5.6
    q = {a: v[k] for a, v in q.items()}; p = q["p"].copy(); p[:, 2] -= UNDER.get(name, _G.DEEP * .85); return dict(q, p=p)
