"""Step 2 of the second car: islands of a texture layout, no point used twice (each has its own light), in metres times the density of their material; pack.py puts them together. Good islands of the model are kept, folded ones are unwrapped again. Runs in Blender, without the pictures of the model.

    blender -b --factory-startup --python pipeline/car2/unwrap.py -- work_folder        shape.npz -> islands.npz"""
import sys, time
import bpy, numpy as np
WORK = sys.argv[sys.argv.index("--") + 1]; z = np.load(f"{WORK}/shape.npz"); P, T, UV, mat, node, kind, part, seat = (z[k] for k in ("P", "T", "UV", "mat", "node", "kind", "part", "seat")); n = len(T); t0 = time.time()
KEEP = (0, 1, 4, 13, 14, 17, 19)
# texels per metre relative to the paint
D = {0: .85, 1: .95, 2: .4, 4: .33, 5: .6, 6: .3, 7: .3, 8: .6, 9: .6, 10: 1.6, 11: .8, 12: .8, 13: .22, 14: .7, 15: .4, 16: .28, 17: 1.7, 18: .2, 19: .2, 20: .4, 21: .8, 22: .45, 23: 1.0, 25: .4, 99: .5}
dens = np.array([D.get(int(m), 1.0) for m in mat]); dens[(mat == 6) & (kind == 1)] = 1.0; dens[(part == 2) & (mat == 3)] = 1.15
if "t_dens" in z: dens = z["t_dens"][mat]                                      # the other cars (pipeline/cars) bring their own table, and good islands wherever something is from the model
me = bpy.data.meshes.new("car"); k = np.unique(np.c_[np.round(P * 1e5), mat[np.searchsorted(np.maximum.accumulate(T.max(1)), np.arange(len(P)))]].astype(np.int64), axis=0, return_index=True, return_inverse=True); W, new = P[k[1]], k[2].ravel(); t = new[T]
good = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); ids = np.nonzero(good)[0]; me.from_pydata(W.tolist(), [], t[good].tolist()); print("mesh", len(me.polygons), "of", n, "lost", n - len(ids))
ob = bpy.data.objects.new("car", me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True); lay = me.uv_layers.new(name="a"); lay.data.foreach_set("uv", UV[T[good]].reshape(-1).astype(np.float32))
def choose(m): bpy.ops.object.mode_set(mode="OBJECT"); me.polygons.foreach_set("select", m); me.update(); bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.object.mode_set(mode="EDIT"); bpy.context.tool_settings.mesh_select_mode = (False, False, True); m = mat[good]; fold = z["fold"][good] if "fold" in z else ~np.isin(m, KEEP); choose(fold); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0, area_weight=.3, correct_aspect=False, scale_to_bounds=False); bpy.ops.object.mode_set(mode="OBJECT"); print("unwrapped", round(time.time() - t0, 1))
u = np.zeros(len(ids) * 6, np.float32); me.uv_layers["a"].data.foreach_get("uv", u); u = u.reshape(-1, 3, 2).astype(float)
# islands: triangles that share an edge in the layout and turn the same way; each gets its density, islands of the model that lie on one another are moved apart
from collections import defaultdict
a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; ua = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2; key = np.unique(np.c_[t[good].reshape(-1), np.round(u.reshape(-1, 2) * 2e4), np.repeat(ua > 0, 3), np.repeat(m, 3)].astype(np.int64), axis=0, return_inverse=True)[1].ravel().reshape(-1, 3); root = np.arange(key.max() + 1)
while True:
    lo = root[key].min(1); r = root.copy(); [np.minimum.at(r, key[:, i], lo) for i in range(3)]; r = r[r]
    if (r == root).all(): break
    root = r
isl = np.unique(root[key[:, 0]], return_inverse=True)[1].ravel(); K = isl.max() + 1; q = W[t[good]]; A = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2
s = np.sqrt(np.bincount(isl, A) / np.maximum(np.bincount(isl, abs(ua)), 1e-14)) * np.bincount(isl, A * dens[good]) / np.maximum(np.bincount(isl, A), 1e-14); s = np.minimum(s, 1e3); c = np.stack([np.bincount(isl, u[:, :, j].mean(1)) / np.bincount(isl) for j in (0, 1)], 1); mirrored = np.bincount(isl, ua) < 0
u = (u - c[isl][:, None]) * s[isl][:, None, None]; u[mirrored[isl], :, 0] *= -1; full = np.zeros((n, 3, 2)); full[ids] = u; which = np.full(n, -1); which[ids] = isl; print("islands", K, "area at the density of the paint, m2", round((A * dens[good] ** 2).sum(), 1)); np.savez(f"{WORK}/islands.npz", uv=full, isl=which)
