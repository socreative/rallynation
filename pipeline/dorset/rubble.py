def strand():
    """What lies about in a quarry: broken stone below the walls, on the heaps and here and there on the floor; and the water of the pool. (pipeline/dorset/setup.py puts this into env_build.py)"""
    N = R._N; r = rg("blocks"); P, s, d = cand(r, .22, 110, 6.2); f, heap = RELIEF.foot(P), RELIEF.heap(P); lie = np.exp(-((f - 1.6) / 2.2) ** 2) * sst(-.25, .30, R.fbm(P[:, 0] / 17, P[:, 1] / 17, 311, 2)); k = r.random(len(P)) < np.maximum(.75 * lie, .85 * heap); P, s, d, heap = P[k], s[k], d[k], heap[k]
    k_ = np.clip(np.exp(r.normal(-.45, .50, len(P))), .25, 1.7); v = pickv(r, len(P), (2, 2, 3, 3, 2)); rad = size("boulder", v, "radius") * k_; o = np.argsort(-rad, kind="stable"); keep = np.zeros(len(P), bool)
    for i in o: q = np.nonzero(keep)[0]; keep[i] = np.abs(d[i]) - rad[i] > 5.0 and not (np.hypot(*(P[q] - P[i]).T) < .70 * (rad[q] + rad[i])).any()
    P, s, d, k_, v, rad = (x[keep] for x in (P, s, d, k_, v, rad)); z = height(P, s, d)
    for a in np.arange(8) * np.pi / 4: Q = P + .62 * rad[:, None] * np.array([np.cos(a), np.sin(a)]); z = np.minimum(z, height(Q, *sd(Q)))      # on a slope a block lies as deep as its lower edge
    high = size("boulder", v, "height") * k_; z = z - high * r.uniform(.12, .34, len(P)); out = z + high * .8 > height(P, s, d)                   # one that the foot of a wall has swallowed is left out
    P, s, d, k_, v, rad, z = (x[out] for x in (P, s, d, k_, v, rad, z)); put("boulder", P, s, d, k_, v, r, 0, .25, z=z); solid(P, rad * .72); print("blocks", len(P))
    r = rg("chips"); P, s, d = cand(r, .55, 75, 3.6); T, deep, _ = RELIEF.quarry(P); f, heap = RELIEF.foot(P), RELIEF.heap(P); much = np.where(deep > .5, .10 + .8 * np.exp(-((f - 2.0) / 3.0) ** 2) + .8 * heap, .012) * np.where(np.abs(d) < 5, .35, 1); k = (r.random(len(P)) < much) & (RELIEF.lake(P) > 1.05); n = k.sum()
    put("stone", P[k], s[k], d[k], np.clip(r.normal(1.0, .5, n), .35, 2.4), pickv(r, n, (2, 3, 2, 3)), r, .02, .35, z=height(P[k], s[k], d[k])); print("chips", n)
    q = N.LAKE; m = 1.25; g = np.arange(-1.3 * q["a"], 1.3 * q["a"] + m, m); X_, Y_ = np.meshgrid(g + q["x"], g + q["y"], indexing="ij"); P = np.stack([X_.ravel(), Y_.ravel()], 1); s, d = sd(P); at = q["level"] - height(P, s, d); w = len(g)
    i, j = np.meshgrid(np.arange(w - 1), np.arange(w - 1), indexing="ij"); a = (i * w + j).ravel(); F = np.stack([a, a + w, a + w + 1, a + 1], 1); F = F[(at[F] > -.03).any(1) & (RELIEF.lake(P)[F] < 1.3).all(1)]; use = np.unique(F); re = np.full(len(P), -1); re[use] = np.arange(len(use))
    save("ditch", v=np.c_[P, np.full(len(P), q["level"])][use].astype(np.float32), f=re[F].astype(np.int32), depth=at[use].astype(np.float32), s=s[use].astype(np.float32)); print("pool", len(use), "points, deepest", at[use].max().round(2))
