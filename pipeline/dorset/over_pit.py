
# ================================================================ Dorset, in a quarry: the plants of the downs, but no pipes and ditches (pipeline/dorset/setup.py puts this behind over_side.py of a road with QUARRY = True)
CULVERTS = []; SOLO = []
_solids = solids
def solids(): return [np.reshape(q, (-1, 3)) for q in _solids()]                                               # without pipes the first list is empty
