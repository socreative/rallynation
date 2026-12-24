"""Step 4 of the second car: how much light every texel gets out of each of the 24 directions of ARCHITECTURE.md, like pipeline/car/out_light.py does it for the first car. Every material is replaced by its brightness, the car stands on grey ground.

    blender -b --factory-startup --python pipeline/car2/light.py -- work_folder [size=2048] [spp=48] [ks=0,1,...]      shape.npz, uv.npz -> prt_<k>.npy (three lobes each, half floats, row 0 = top)"""
import math, os, sys, time
import bpy, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; WORK = a[0]; opt = dict(q.split("=") for q in a[1:]); S, SPP = int(opt.get("size", 2048)), int(opt.get("spp", 48)); z = np.load(f"{WORK}/shape.npz"); uv = np.load(f"{WORK}/uv.npz")["uv"]; P, N, T, mat, node, kind = (z[k] for k in ("P", "N", "T", "mat", "node", "kind")); names = 11; t0 = time.time()
GREY = {0: .05, 1: .55, 2: .2, 3: .09, 4: .05, 6: .2, 7: .05, 8: .35, 9: .25, 10: .2, 11: .05, 12: .4, 13: .06, 14: .04, 15: .1, 16: .15, 17: .35, 18: .3, 19: .15, 20: .2, 21: .2, 22: .12, 23: .05, 25: .03, 99: .03}
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene; c = scene.render; c.engine = "CYCLES"; cy = scene.cycles; cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = cy.diffuse_bounces = 4; cy.transparent_max_bounces = 12; cy.samples = SPP; cy.use_light_tree = False; cy.sample_clamp_indirect = cy.sample_clamp_direct = 0
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", d.type == "METAL") for d in p.devices]; cy.device = "GPU"
picture = bpy.data.images.new("t", S, S, alpha=True, float_buffer=True, is_data=True)


def grey(name, v, clear=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o, d = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (v, v, v, 1); t.links.new(d.outputs[0], o.inputs[0])
    if clear: x, g = t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeBsdfTransparent"); x.inputs[0].default_value = clear; t.links.new(d.outputs[0], x.inputs[1]); t.links.new(g.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0])
    i = t.nodes.new("ShaderNodeTexImage"); i.image = picture; t.nodes.active = i; return m
def build(name, P, T, N=None, uv=None, mats=(), mi=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(P).tolist(), [], np.asarray(T).tolist())
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set("material_index", mi)
    if uv is not None: l = me.uv_layers.new(name="g"); l.data.foreach_set("uv", (uv * [1, -1] + [0, 1]).reshape(-1).astype(np.float32))
    if N is not None: me.polygons.foreach_set("use_smooth", np.ones(len(T), bool)); me.normals_split_custom_set(N[np.asarray(T)].reshape(-1, 3).tolist())
    me.update(); o = bpy.data.objects.new(name, me); scene.collection.objects.link(o); return o


keys = sorted({int(m) for m in mat}); mats = [grey(f"m{m}", *((z["t_grey"][m], z["t_clear"][m]) if "t_grey" in z else (GREY.get(m, .1) if m != 5 else .05, {5: .85, 11: .5}.get(m, 0)))) for m in keys]; car = build("car", P, T, N, uv, mats, np.searchsorted(keys, mat).astype(np.int32)); assert len(car.data.polygons) == len(T)
for n in (1, 2): k = node == n; u, t = np.unique(T[k], return_inverse=True); build("rear", P[u] - [0, 2.46, 0], t.reshape(-1, 3), mats=[grey("rear", .12)])
build("ground", [(-150, -150, 0), (150, -150, 0), (150, 150, 0), (-150, 150, 0)], [(0, 1, 2), (0, 2, 3)], mats=[grey("ground", .12)])


def lobes(ids, w=512, h=256):
    im = bpy.data.images.new("lobes", w, h, float_buffer=True, is_data=True); a = np.ones((h, w, 4), np.float32); x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); az = np.degrees((x - .25) * 2 * math.pi); el = np.degrees(math.pi / 2 - (1 - y) * math.pi); a[..., :3] = 0
    for c, i in enumerate(ids): j, b = i % 8, i // 8; d = np.abs((az - 45 * j + 180) % 360 - 180); A = np.cos(np.pi / 2 * np.minimum(d / 45, 1)) ** 2; t0, t1 = np.clip((el + 25) / 33, 0, 1), np.clip((el - 8) / 37, 0, 1); a[..., c] = A * (np.cos(np.pi / 2 * t0) ** 2, np.where(el < 8, np.sin(np.pi / 2 * t0) ** 2, np.cos(np.pi / 2 * t1) ** 2), np.sin(np.pi / 2 * t1) ** 2)[b]
    im.pixels.foreach_set(a.ravel()); im.update(); return im
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); o, b, env = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeTexEnvironment"); nt.links.new(env.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], o.inputs[0]); w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512
bpy.context.view_layer.objects.active = car; car.select_set(True); print("scene", round(time.time() - t0, 1), flush=True)
for k in [int(q) for q in opt.get("ks", "0,1,2,3,4,5,6,7").split(",")]:
    if os.path.exists(f"{WORK}/prt_{k}.npy"): continue
    env.image = lobes([k * 3, k * 3 + 1, k * 3 + 2]); cy.seed = k; picture.pixels.foreach_set(np.full(S * S * 4, -1, np.float32)); picture.update()
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=False); r = np.empty(S * S * 4, np.float32); picture.pixels.foreach_get(r); r = r.reshape(S, S, 4)[::-1, :, :3]; np.save(f"{WORK}/tmp.npy", r.astype(np.float16)); os.replace(f"{WORK}/tmp.npy", f"{WORK}/prt_{k}.npy"); ok = r[..., 0] >= 0; print("picture", k, "covered", round(float(ok.mean()), 3), "mean", r[ok].mean(0).round(4), round(time.time() - t0, 1), flush=True)
