// Shading of plants (light per vertex), bark and stone (per pixel) and impostors.
struct Imp { rect: vec4f, lo: vec3f, page: f32, size: vec3f, azimuth0: f32, center: vec3f, radius: f32 }
@group(2) @binding(0) var barkBase: texture_2d_array<f32>;
@group(2) @binding(1) var barkNormal: texture_2d_array<f32>;
@group(2) @binding(2) var impBase: texture_2d_array<f32>;
@group(2) @binding(3) var impNormal: texture_2d_array<f32>;
@group(2) @binding(4) var impLight: texture_2d_array<f32>;
@group(2) @binding(5) var<storage, read> imps: array<Imp>;

const LEAF_TINT = vec3f(1.45, 1.38, .80);                                   // light that comes through a leaf is yellower
/** Second layer of the bark and stone pictures: birch trunks turn black at the foot, stones and logs carry moss. */
const SECOND = array<u32, 8>(6, 2, 2, 4, 4, 6, 6, 6);
const RATIO = array<vec2f, 8>(vec2f(1.1, 1.24), vec2f(1), vec2f(1), vec2f(1), vec2f(1), vec2f(3.64), vec2f(1), vec2f(1.2));

/** The sun on plants, measured in the sunny frames of the film (495 and 528): neighbouring leaves pass it on to each other, more in a carpet of small plants (SUN_LOW) than in a tree (SUN_HIGH). In the carpet it hardly matters where one leaf looks (SUN_WRAP), and its gloss is SUN_GLOSS times stronger. */
const SUN_LOW = 2.6; const SUN_HIGH = 1.3; const SUN_WRAP = 0.3; const SUN_GLOSS = 1.6;
fn sun_gain(low: f32) -> f32 { return mix(mix(SUN_HIGH, SUN_LOW, low), mix(1, 1.5, low), dusk()); }
/** The leaves of the film are those of October. In the summer wood everything that is yellow, orange or red turns green, as light or dark as it was against its neighbours. k = 1 for leaves, 0 for wood */
fn summer_leaf(c: vec3f, k: f32) -> vec3f { if (!summer() || fell()) { return c; } let l = lum(c); let g = mix(c, select(vec3f(.76, 1.07, .20), vec3f(.97, 1.0, .33), downs()) * (.088 * pow(l * 8, .55)), k * smoothstep(.70, 1.02, c.r / max(c.g, 1e-4))); return vec3f(max(g.r, .66 * g.g * k), g.g, g.b); }

/** What comes through a leaf is yellow-green; through frosted twigs it is only the light behind them, and less of it. */
fn leaf_tint() -> vec3f { return select(LEAF_TINT, vec3f(.42, .42, .43), frost()); }
/** Winter. Spruces and pines carry snow on the upper side of their branches, less of it inside the crown; birches and shrubs have no leaves: what is left of the crown is frost on the twigs; dead grass has kept its straw. up = how far the place looks up, open = how much sky it sees, leaf = 1 for foliage, 0 for wood, r = a number between 0 and 1 for the place */
fn winter_leaf(c: vec3f, up: f32, open: f32, leaf: f32, low: f32, r: f32) -> vec3f {
  let gold = smoothstep(.72, .92, c.r / max(c.g, 1e-4)); let straw = mix(vec3f(.330, .262, .150), SNOW, .25 * r) * (.75 + .5 * r); let rime = mix(vec3f(.330, .325, .330), SNOW * .92, smoothstep(.15, .85, .55 * open + .45 * r)); let load = smoothstep(.05, .60, up + .55 * (r - .5)) * smoothstep(.18, .60, open + .25 * (r - .5));
  let needle = mix(mix(vec3f(lum(c)), c, .42) * vec3f(.92, 1, .98), SNOW * .95, load * .92); return mix(mix(c, SNOW, .55 * smoothstep(.45, .8, up)), select(mix(needle, rime, gold), straw, low > .5), leaf);
}
/** A leaf has two sides: the viewer sees the light on the side that looks at him, and what comes through from the other one. The change from one side to the other is soft, because one vertex stands for several leaves.
    Colour, sky visibility and translucency of the plants are fitted to renders of the film with exactly these formulas (pipeline/veg/build.py, shader()): changes here must go there too. */
fn leaf_light(albedo: vec3f, n: vec3f, rel: vec3f, sd: vec2f, height: f32, vis: f32, trans: f32, rough: f32, low: f32) -> vec3f {
  let v = normalize(-rel); let d = dot(n, v); let r = 2 * d * n - v; let s = soft_fetch(sd, height); let zz = vec2f(n.z * n.z, r.z * r.z) - .3333; let tint = vec3f(s.tint.x, 0, s.tint.y);
  let k = dot(s.g.xyz, n); let m = 1 + s.g.w * zz.x; let one = max(m + k, .15) * (1 + tint * n.z); let two = max(m - k, .15) * (1 - tint * n.z); let front = mix(two, one, sat(.5 + 2.5 * d)); let back = one + two - front;
  let NoV = max(abs(d), .05); let eb = env_brdf(rough, NoV); let body = albedo * (1 - trans); let through = albedo * leaf_tint() * trans;
  let own = vis * beside_sky(rel); let e0 = s.e * own; let lamps = beside_lamps(rel, n, 1) * vis; var c = e0 * (body * front + through * back) + lamps * (body + through); var g = e0 * (1 + tint * r.z) * (max(1 + dot(s.g.xyz, r) + s.g.w * zz.y, .15) * (.034 * eb.x + eb.y) * .85);
  if (F.sun > 0) {
    let sun = sun_visible_vertex(rel) * F.sun * vis;
    if (sun > 0) {
      let l = F.sunDir; let q = select(-1.0, 1.0, d >= 0); let NoL = dot(n, l) * q; let e = F.sunColor * sun;
      let w = SUN_WRAP * low; let a = max(vec2f(NoL, -NoL), vec2f(0)) * (1 - w) + w * .5; c += e * (sun_gain(low) / PI) * (body * a.x + through * a.y);
      if (NoL > 0) { let h = normalize(l + v); g += e * (NoL * mix(1.0, SUN_GLOSS, low) * fresnel1(.034, sat(dot(v, h))) * ggx(sat(dot(n, h) * q), NoL, NoV, max(rough, .3))); }
    }
  }
  return c + g;
}

/** The low shrub is gorse on the downs (pipeline/dorset/setup.py): dark needles, and yellow flowers at the ends of the branches. twig = a number for each of them, open = how much of the sky it sees */
fn is_gorse(T: Variant) -> bool { return downs() && abs(T.height - 1.76) < .1; }
fn gorse(c: vec3f, id: u32, twig: u32, open: f32) -> vec3f { let much = .25 + .75 * hash1(id * 7u + 5u); let on = step(hash1(twig), much * smoothstep(.25, .75, open) * .95); return mix(vec3f(.060, .088, .022) * (.7 + 6 * lum(c)), vec3f(.80, .52, .015), on * .9); }

/** Grass of the dunes on a beach: marram, pale and stiff, the old blades like straw. up = height above the sea; the meadow on top of the cliffs stays green. */
fn marram(c: vec3f, id: u32, up: f32) -> vec3f { let k = (1 - smoothstep(9.0, 14.0, up)) * .88; let old = smoothstep(.15, .95, hash1(id * 11u + 3u)); return mix(c, pow(lum(c), .62) * mix(vec3f(.62, .64, .36), vec3f(.92, .74, .40), old), k); }
/** Blocks that have fallen from a golden cliff: no moss, layers across. t = the picture of the stone, h = height above the sea */
fn sandstone(t: vec3f, h: f32) -> vec3f { let k = clamp(lum(t) / .096, .35, 1.9); let bed = .5 + .5 * sin(h * 17 + 3 * sin(h * 5.3)); return mix(vec3f(.415, .262, .108), vec3f(.500, .345, .160), bed) * (.45 + .55 * k) * mix(.55, 1.0, smoothstep(.55, 1.35, h)); }

/** Broken limestone: white where it is fresh, grey where it has lain for long. */
fn limestone(t: vec3f, id: f32) -> vec3f { let k = clamp(lum(t) / .096, .35, 1.9); return mix(vec3f(.600, .560, .465), vec3f(.470, .455, .405), id) * (.50 + .50 * k); }

struct LeafOut { @builtin(position) pos: vec4f, @location(0) color: vec3f }
@vertex fn leaf_vertex(v: VegIn) -> LeafOut {
  let p = place(v); var o: LeafOut; o.pos = V.viewProj * vec4f(p.rel, 1);
  let T = variants[p.variant]; let low = select(0.0, 1.0, T.height < 1.3); let cell = vec3u(v.pos.xyz * vec3f(17, 17, 13)); var base = summer_leaf(srgb_to_linear(v.color.rgb) * vary(p.id, T), smoothstep(.02, .10, v.light.y)) * (shot_tone(mix(.5, 1, low)) * downs_lift()); if (is_gorse(T)) { base = gorse(base, p.id, cell.x + cell.y * 31u + cell.z * 977u + p.id * 131u, v.light.x * step(.02, v.light.y)); } if (strand() && low > 0) { base = marram(base, p.id, p.rel.z + V.cam.z + 6); } if (frost()) { base = winter_leaf(base, p.normal.z, v.light.x, smoothstep(.02, .10, v.light.y), low, hash1(cell.x + cell.y * 31u + cell.z * 977u + p.id * 131u)); } o.color = leaf_light(base, p.normal, p.rel, p.sd, p.height, v.light.x, v.light.y, v.color.a, low);
  return o;
}
@fragment fn leaf_fragment(i: LeafOut) -> @location(0) vec4f { return vec4f(i.color, 1); }

struct SolidOut { @builtin(position) pos: vec4f, @location(0) rel: vec3f, @location(1) normal: vec3f, @location(2) color: vec4f, @location(3) uv: vec2f, @location(4) @interpolate(flat) layer: u32, @location(5) e: vec3f, @location(6) g: vec4f, @location(7) vis: vec2f }
@vertex fn solid_vertex(v: VegIn) -> SolidOut {
  let p = place(v); var o: SolidOut; o.pos = V.viewProj * vec4f(p.rel, 1); o.rel = p.rel; o.normal = p.normal; o.color = vec4f(srgb_to_linear(v.color.rgb) * vary(p.id, variants[p.variant]), v.color.a); o.uv = v.uv; let b = u32(v.light.y * 255 + .5); o.layer = select(b & 7u, 255u, b == 255u); o.vis = vec2f(v.light.x, f32(b >> 3u) / 31);
  let s = soft_fetch(p.sd, p.height); o.e = s.e * (1 + vec3f(s.tint.x, 0, s.tint.y) * p.normal.z); o.g = s.g; return o;
}
@fragment fn solid_fragment(i: SolidOut) -> @location(0) vec4f {
  var n = normalize(i.normal); var c = i.color.rgb; var rough = i.color.a; var ao = 1.0;
  let dx = dpdx(i.rel); let dy = dpdy(i.rel); let du = dpdx(i.uv); let dv = dpdy(i.uv);
  if (i.layer < 200u) {
    var t = textureSampleGrad(barkBase, linearRepeat, i.uv, i.layer, du, dv).rgb; var m = textureSampleGrad(barkNormal, linearRepeat, i.uv, i.layer, du, dv); let w = i.vis.y;
    if (w > .004) { let r = RATIO[i.layer]; let l = SECOND[i.layer]; t = mix(t, textureSampleGrad(barkBase, linearRepeat, i.uv * r, l, du * r, dv * r).rgb, w); m = mix(m, textureSampleGrad(barkNormal, linearRepeat, i.uv * r, l, du * r, dv * r), w); }
    c *= t * 2; ao = mix(.8, 1.12, m.a); if (strand() && i.layer == 5u) { c = sandstone(textureSampleGrad(barkBase, linearRepeat, i.uv, 5u, du, dv).rgb, i.rel.z + V.cam.z + 6); } if (quarry() && i.layer == 5u) { c = limestone(textureSampleGrad(barkBase, linearRepeat, i.uv, 5u, du, dv).rgb, sat(lum(i.color.rgb) * 1.6 - .3)); }
    let a = cross(dy, n); let b = cross(n, dx); let T = a * du.x + b * dv.x; let B = a * du.y + b * dv.y; let q = sign(dot(dx, a)) * inverseSqrt(max(max(dot(T, T), dot(B, B)), 1e-20)); let k = m.rg * 2 - 1; n = normalize(n + (T * k.x + B * k.y) * q);   // the sign: y of the screen points down, and mirrored views turn it round again
  }
  if (frost()) { c = mix(c, vec3f(lum(c)) * vec3f(1.04, 1, .95), .85 * smoothstep(.96, 1.12, c.g / max(c.r, 1e-4))); let on = smoothstep(.48, .72, n.z + .5 * (lum(c) * 2 - .3) * step(f32(i.layer), 200)); c = mix(c, SNOW, on); rough = mix(rough, .85, on); }
  let v = normalize(-i.rel); let NoV = max(dot(n, v), .05); let eb = env_brdf(rough, NoV);
  var o = c * soft_eval(i.e, i.g, n) * (i.vis.x * ao); var g = soft_eval(i.e, i.g, normalize(mix(reflect(-v, n), n, rough * rough))) * ((.028 * eb.x + eb.y) * .8 * i.vis.x * ao);
  if (F.sun > 0) { let l = F.sunDir; let NoL = dot(n, l); if (NoL > 0) { let h = normalize(l + v); let e = F.sunColor * (F.sun * sun_visible(i.rel, n, i.pos.xy) * NoL * ao); o += e * c / PI; g += e * (fresnel1(.03, sat(dot(v, h))) * ggx(sat(dot(n, h)), NoL, NoV, max(rough, .25))); } }
  return vec4f(o + g, 1);
}

struct ImpOut { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) @interpolate(flat) rect: vec4f, @location(2) @interpolate(flat) views: vec3f, @location(3) @interpolate(flat) misc: vec4f, @location(4) e: vec3f, @location(5) g: vec4f, @location(6) rel: vec3f, @location(7) @interpolate(flat) tone: vec3f, @location(8) @interpolate(flat) gorse: u32 }
@vertex fn imp_vertex(@builtin(vertex_index) vi: u32, @builtin(instance_index) at: u32) -> ImpOut {
  let id = list[at]; let I = inst[id]; let T = variants[I.w >> 24u]; let m = imps[u32(T.misc.z)]; let scale = f32((I.w >> 8u) & 255u) * .01; let yaw = f32(I.w & 255u) * (2 * PI / 256); let foot = vec3f(I.x, I.y, I.z) - V.cam;
  let q = vec2f(f32((0x1Au >> vi) & 1u), f32((0x34u >> vi) & 1u));         // 0 0, 1 0, 0 1, 1 0, 1 1, 0 1 -> two triangles
  let c = vec2f(q.x * 2 - 1, q.y); let to = normalize(vec2f(-foot.x, -foot.y)); let right = vec2f(-to.y, to.x);   // towards the camera, and to the right as seen from there
  let half = max(m.size.x, m.size.y) * .5 * scale; let h = m.lo.z + m.size.z * c.y;
  let p = vec3f(foot.xy + right * half * c.x + to * 0, foot.z + h * scale);
  var o: ImpOut; o.pos = V.viewProj * vec4f(p + vec3f(to * half * .25, 0), 1); o.uv = vec2f(c.x * .5 + .5, 1 - c.y); o.rel = p; o.tone = vary(id, T) * (shot_tone(select(.5, 1, T.height < 1.3)) * downs_lift()); o.rect = m.rect;
  // direction from the tree to the camera in the space of the tree, as an index of the eight pictures
  let az = atan2(to.y, to.x) - yaw; let k = fract((az - m.azimuth0) / (2 * PI) + 2) * 8; o.views = vec3f(floor(k), fract(k), m.page); o.misc = vec4f(half, right, 0);
  let sd = instSD[id]; let s = soft_fetch(vec2f(f32(sd & 0xffffu) / 20, f32(i32(sd) >> 16u) / 200), max(h * scale, .3)); o.e = s.e * select(1.0, 1.25, T.height < 5.5) * (1 + vec3f(s.tint.x, 0, s.tint.y) * .3); o.g = s.g; o.gorse = select(0u, id + 1u, is_gorse(T)); return o;
}
struct ImpHit { uv: vec2f, page: u32 }
fn imp_pick(i: ImpOut) -> ImpHit {                                          // one of the two nearest pictures, mixed by noise over the pixels
  let n = noise4(i.pos.xy, F.frame).y; var k = u32(i.views.x) + select(0u, 1u, n < i.views.y); k = k & 7u; let cell = vec2f(f32(k & 3u), f32(k >> 2u)); var r: ImpHit; r.uv = (i.rect.xy + (cell + clamp(i.uv, vec2f(.004), vec2f(.996))) * i.rect.zw * vec2f(.25, .5)); r.page = u32(i.views.z); return r;
}
@fragment fn imp_fragment(i: ImpOut) -> @location(0) vec4f {
  let size = vec2f(textureDimensions(impBase)); let ddx = dpdx(i.uv) * i.rect.zw * vec2f(.25, .5) / size; let ddy = dpdy(i.uv) * i.rect.zw * vec2f(.25, .5) / size; let h = imp_pick(i); let uv = h.uv / size;
  let b = textureSampleGrad(impBase, linearClamp, uv, h.page, ddx, ddy); if (sat((b.a - 0.06) * 1.25) < select(.5, clamp(noise4(i.pos.xy, F.frame + 3).x, .04, .96), V.kind == 0)) { discard; }
  let m = textureSampleGrad(impNormal, linearClamp, uv, h.page, ddx, ddy); let q = textureSampleGrad(impLight, linearClamp, uv, h.page, ddx, ddy); let nv = normalize(m.rgb * 2 - 1); let right = vec3f(i.misc.yz, 0); let to = vec3f(right.y, -right.x, 0); let n = normalize(right * nv.x + vec3f(0, 0, 1) * nv.y + to * nv.z);
  var c = summer_leaf(b.rgb * i.tone, smoothstep(.02, .10, q.g)); if (i.gorse > 0) { let twig = vec2u(i.uv * vec2f(34, 30)); c = gorse(c, i.gorse - 1u, twig.x + twig.y * 61u + i.gorse * 131u, q.r); } if (strand() && q.g < .012) { c = sandstone(vec3f(lum(b.rgb) * 1.5), i.rel.z + V.cam.z + 6); } if (quarry() && q.g < .012) { c = limestone(vec3f(lum(b.rgb) * 1.5), .4); }
  if (frost()) { let twig = vec2u(i.uv * vec2f(118, 186)); let fine = 1 - smoothstep(.5, 1.2, fwidth(i.uv.y) * 186); c = winter_leaf(c, n.z, q.r, smoothstep(.02, .10, q.g), 0, mix(.55, hash1(twig.x + twig.y * 211u + 7u), fine)); }
  var o = (c * (1 - q.g) * soft_eval(i.e, i.g, n) + c * leaf_tint() * q.g * soft_eval(i.e, i.g, -n)) * q.r; let v = normalize(-i.rel); let NoV = max(dot(n, v), .08); let eb = env_brdf(q.b, NoV); let g = soft_eval(i.e, i.g, reflect(-v, n)) * ((.034 * eb.x + eb.y) * .8 * q.r);
  if (F.sun > 0) { let NoL = dot(n, F.sunDir); let e = F.sunColor * (F.sun * sun_visible(i.rel, n, i.pos.xy) * q.r * sun_gain(0) / PI); if (NoL > 0) { o += e * NoL * c * (1 - q.g); } else { o += e * -NoL * c * leaf_tint() * q.g; } }
  return vec4f(o + g, 1);
}
@fragment fn imp_depth(i: ImpOut) { let h = imp_pick(i); let size = vec2f(textureDimensions(impBase)); if (textureSampleLevel(impBase, linearClamp, h.uv / size, h.page, 2).a < .5) { discard; } }
