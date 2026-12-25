
# ================================================================ Dorset, on the beach: bare sand, and marram between the dunes (pipeline/dorset/setup.py puts this behind over_side.py of a road with SAND = True)
def strand(seed, side, L=_sh.L):
    """Rows of the plan: g = nothing grows there, s and t = the grass of the dunes."""
    r = np.random.default_rng(seed); out = []; x = 0
    while x < L: n = min(L, x + int(r.integers(18, 40))); out.append((x, n, *(("gs", "ss", "sssts", {}) if np.interp((x + n) / 2, *np.array(_N.DUNES, float).T) > .5 else ("g", "g", "g", {})))); x = n
    return out


LEFT, RIGHT = strand(_N.PLANTS[0], -1), strand(_N.PLANTS[1], 1); CULVERTS = []; SOLO = []
_solids = solids
def solids(): return [np.reshape(q, (-1, 3)) for q in _solids()]                                               # without pipes the first list is empty
