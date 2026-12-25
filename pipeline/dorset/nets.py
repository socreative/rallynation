"""Rock that no height field can hold: the surface of a field as a mesh. Stacks and arches in the sea (hills.py), arch and galleries of a quarry (yard.py)."""
import numpy as np


def surface(f, lo, step):
    """Surface nets: the surface f = 0 of a field (inside > 0) as points and triangles that look outwards."""
    s = f > 0; n = np.array(f.shape); P = np.zeros((*(n - 1), 3)); c = np.zeros(n - 1); g = np.indices(n - 1).transpose(1, 2, 3, 0).astype(float); at = lambda a, o: a[o[0]:n[0] - 1 + o[0], o[1]:n[1] - 1 + o[1], o[2]:n[2] - 1 + o[2]]
    for ax in range(3):
        for u in (0, 1):
            for v in (0, 1):
                o = np.insert([u, v], ax, 0); e = o.copy(); e[ax] = 1; a, b = at(f, o), at(f, e); m = (a > 0) != (b > 0); t = np.where(m, a / np.where(m, a - b, 1), 0); q = g + o; q[..., ax] += t; P[m] += q[m]; c += m
    on = c > 0; ids = np.full(n - 1, -1); ids[on] = np.arange(on.sum()); V = lo + P[on] / c[on][:, None] * step; F = []
    for ax in range(3):
        d = np.eye(3, dtype=int)[ax]; a, b = s, np.roll(s, -1, ax); m = a != b; m[tuple(slice(None) if i != ax else -1 for i in range(3))] = False; i = np.argwhere(m); u, v = np.eye(3, dtype=int)[(ax + 1) % 3], np.eye(3, dtype=int)[(ax + 2) % 3]; i = i[(i[:, (ax + 1) % 3] > 0) & (i[:, (ax + 2) % 3] > 0) & (i < n - 1).all(1)]
        q = np.stack([ids[tuple((i - x).T)] for x in (u + v, v, 0 * u, u)], 1); k = s[tuple(i.T)]; q[~k] = q[~k][:, ::-1]; F += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    F = np.concatenate(F); return smooth(V, F), F


def smooth(V, F, rounds=6):
    """Takes the steps out of the points (Taubin: in and out again, so that the rock keeps its size). Every triangle is shaded flat."""
    from scipy.sparse import coo_matrix
    i = F[:, [0, 1, 2]].ravel(); j = F[:, [1, 2, 0]].ravel(); A = coo_matrix((np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, i])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; w = np.maximum(np.asarray(A.sum(1)), 1)
    for _ in range(rounds):
        for k in (.60, -.62): V = V + k * (A @ V / w - V)
    return V
