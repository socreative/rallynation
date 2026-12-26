// Things beside the road: marker posts, snow poles, tape, arrow boards, signs, fences, culverts, timber. Data: pipeline/stage/make_props.py (docs/stage.md). Comes after SHARED_GROUND.
struct PropsNode { lo: vec4f, size: vec4f }                                // box of 50 m of the stage, world
struct PropsPiece { foot: vec4f, a: vec4f, b: vec4f, c: vec4f }            // something that the car can knock over: foot at rest (world), w = 1 when it has moved; rows of its turn about the foot, w = how far the foot has moved
@group(2) @binding(0) var propsSampler: sampler;
@group(2) @binding(1) var propsBase: texture_2d<f32>;
@group(2) @binding(2) var propsNormal: texture_2d<f32>;
@group(2) @binding(3) var propsOrm: texture_2d<f32>;
@group(2) @binding(4) var<storage, read> propsNodes: array<PropsNode>;
@group(2) @binding(5) var<storage, read> propsPieces: array<PropsPiece>;

struct PropsVertex {
  @location(0) pos: vec4u,      // uint16x4: place in the box; piece << 6 | q
  @location(1) nrm: vec2f,      // snorm16x2, octahedral
  @location(2) tan: vec4f,      // snorm8x4: tangent (octahedral), sign of the bitangent, radius: > 0 round stick around the vertex, < 0 ribbon, 0 = plain surface
  @location(3) uv: vec2f,       // unorm16x2
  @location(4) at: vec4i,       // sint16x4: s * 20 (without a sign: up to 3276 m), d * 200, height above the ground * 100, smallest level of the pictures that is still clean * 100
}
struct PropsIn {
  @builtin(position) pos: vec4f,
  @location(0) rel: vec3f,
  @location(1) n: vec3f,
  @location(2) t: vec4f,
  @location(3) uv: vec2f,
  @location(4) place: vec3f,                          // s, d, height
  @location(5) k: vec3f,                              // share of the pixel that the thing covers, how much of the sky it sees, half of a torn tape: 0 or 1
  @location(6) @interpolate(flat) level: f32,         // smallest level of the pictures
}

fn props_turn(k: PropsPiece, v: vec3f) -> vec3f { return vec3f(dot(k.a.xyz, v), dot(k.b.xyz, v), dot(k.c.xyz, v)); }
/** Where a point of a piece is now. */
fn props_moved(k: PropsPiece, rel: vec3f) -> vec3f { if (k.foot.w == 0) { return rel; } let foot = k.foot.xyz - V.cam; return foot + vec3f(k.a.w, k.b.w, k.c.w) + props_turn(k, rel - foot); }
fn props_way(k: PropsPiece) -> vec3f { if (k.foot.w == 0) { return vec3f(0); } return vec3f(k.a.w, k.b.w, k.c.w) + props_turn(k, vec3f(0, 0, 1)) - vec3f(0, 0, 1); }

@vertex fn props_vs(v: PropsVertex, @builtin(instance_index) node: u32) -> PropsIn {
  let box = propsNodes[node]; let id = v.pos.w >> 6u; let q = f32(v.pos.w & 63u) / 63; let height = f32(v.at.z) * .01; var o: PropsIn;
  var rel = (box.lo.xyz - V.cam) + vec3f(v.pos.xyz) / 65535 * box.size.xyz; var n = oct_decode(v.nrm); var t = oct_decode(v.tan.xy); o.k = vec3f(1, 1, 0);
  if (id == 0u) { o.k.y = q; } else {
    let A = propsPieces[id - 1u];
    if (q == 0) { if (A.foot.w > 0) { rel = props_moved(A, rel); n = props_turn(A, n); t = props_turn(A, t); } }
    else {
      // wire or tape between two posts: follows both of them; when they are too far from each other it tears in the middle and its ends drop
      let B = propsPieces[id]; let gap = distance(props_way(A), props_way(B)); let ground = rel.z - height;
      if (gap > 1.3) {
        let far = q > .5; let end = sat(select(q, 1 - q, far) * 2); var K = A; if (far) { K = B; } o.k.z = f32(far);
        if (length(props_way(K)) > 1) { let foot = K.foot.xyz - V.cam; rel = props_moved(K, foot + (rel - foot) * vec3f(.15, .15, 1)); }                      // a short rest stays at the post that flies
        else { rel = props_moved(K, rel); rel.z = mix(rel.z, ground + .03, smoothstep(0, 1, end)); }
      }
      else if (A.foot.w + B.foot.w > 0) { rel = mix(props_moved(A, rel), props_moved(B, rel), q); }
    }
  }
  // thin things never get thinner than a pixel: they are drawn wider and cover only a part of it
  let code = v.tan.w * 127; var r = abs(code) * .0005; let ribbon = code < -.5;
  if (abs(code) > .5) {
    if (V.kind < 3) { let least = max(dot(V.forward, rel), V.near) * V.tanX * V.size.z * 1.05; if (r < least) { o.k.x = r / least; r = least; } }
    rel += select(n, t, ribbon) * r;
  }
  if (V.kind == 1) { let below = dot(V.mirrorClip.xyz, rel + V.cam) + V.mirrorClip.w; if (below < 0) { rel -= V.mirrorClip.xyz * below; } }
  o.pos = V.viewProj * vec4f(rel, 1); if (o.k.x < .05) { o.pos = vec4f(0, 0, -1, 1); }
  o.rel = rel; o.n = n; o.t = vec4f(t, v.tan.z); o.uv = v.uv; o.place = vec3f(f32(v.at.x & 0xffff) * .05, f32(v.at.y) * .005, height); o.level = f32(v.at.w) * .01; return o;
}

/** Noise whose values are spread evenly in every 3 x 3 pixels, the size of the window that the anti-aliasing looks at. */
fn props_noise(pix: vec2f) -> f32 { let p = floor(pix) + 5.588238 * f32(F.frame & 63u); return fract(52.9829189 * fract(dot(p, vec2f(.06711056, .00583715)))); }
/** Part of the footprint w around x where fract(x) > .5. */
fn props_wave(x: f32, w: f32) -> f32 { let a = x - w * .5; let b = x + w * .5; return ((floor(b) * .5 + max(fract(b) - .5, 0)) - (floor(a) * .5 + max(fract(a) - .5, 0))) / w; }

/** Paint and wood without a picture (pipeline/dorset/things.py): the level of the pictures is 20.48 and more there, what is above it is the colour, 4 bits each. uv = metres / 16 across the boards and along them, u = 0: no boards. */
fn is_painted(i: PropsIn) -> bool { return i.level > 20.4; }
fn grain(p: vec2f) -> f32 { let i = floor(p); let f = p - i; let u = f * f * (3 - 2 * f); let q = vec2u(vec2i(i) + 32768); let k = q.x + q.y * 65536u; return mix(mix(hash1(k), hash1(k + 1u), u.x), mix(hash1(k + 65536u), hash1(k + 65537u), u.x), u.y); }
/** foot = fwidth of the uv and of the place, taken before any branch */
fn painted(i: PropsIn, foot: vec2f) -> vec3f {
  let k = u32(i.level * 100 + .5) - 2048u; var c = pow(vec3f(vec3u(k >> 8u, k >> 4u, k) & vec3u(15u)) / 15, vec3f(2.2)) * .80; let u = i.uv.x * 16 / .145; let v = i.uv.y * 16; let w = max(foot.x * 16 / .145, 1e-4); let p = i.rel + V.cam; let id = floor(u);
  if (i.uv.x > .002) { let f = abs(fract(u) - .5); let line = sat((f - .5 + .05 + w * .5) / w) * min(.05 / (w * .5), 1.0); c *= (1 - .55 * line) * mix(1, .84 + .30 * hash1(u32(i32(id) + 900)), sat(1.5 - w)); }
  let see = 1 - smoothstep(.02, .09, foot.y); let n = mix(vec4f(.5), vec4f(grain(vec2f(u * 6.9 + 3, v * 1.1)), grain(vec2f((p.x + p.y) * 7, p.z * 9)), grain(vec2f(u * 2.3, v * 3.7 + 9)), grain(vec2f((p.x - p.y) * 3, p.z * 4))), see); c *= .86 + .28 * n.x; let low = i.place.z; c = mix(c, vec3f(.34, .26, .165), .45 * smoothstep(.55, .02, low + (n.y - .5) * .3) + .10 * n.z);           // sand on the lowest boards, salt all over
  let sea = p.z + 6; return mix(c, vec3f(.062, .066, .030), .78 * smoothstep(.95, .30, sea + (n.w - .5) * .5));                                                    // weed as far up as the tide goes
}
/** What painted things are made of besides boards: 1 cut blocks with the marks of the drill, 2 walls laid without mortar, 3 rock in beds as in the walls of the quarry, 4 sheet metal (pipeline/dorset/yard.py), 5 water that falls (pipeline/norway/works.py). In Norway 3 is gneiss, and the walls are grey. */
fn props_stuff(i: PropsIn) -> u32 { return (u32(i.level * 100 + .5) - 2048u) >> 12u; }
fn stuff(i: PropsIn, foot: vec2f, kind: u32) -> Coast {
  var o: Coast; let k = u32(i.level * 100 + .5) - 2048u; var c = pow(vec3f(vec3u(k >> 8u, k >> 4u, k) & vec3u(15u)) / 15, vec3f(2.2)) * .80; let n = normalize(i.n); let p = i.rel + V.cam; let px = foot.y; let u = i.uv.x * 16; let v = i.uv.y * 16; let near = 1 - smoothstep(.02, .12, px); o.normal = n; o.rock = 1; o.wet = 0;
  let fine = mix(.5, lump(p * vec3f(5.1, 5.1, 6.3)), 1 - smoothstep(.06, .30, px)); let mid = lump(p * vec3f(.9, .9, 1.3) + 7);
  if (kind == 5u) { let much = f32((k & 4095u) == 4095u); o.color = white_water(u, v * 12, mix(4.2, 7.0, much), F.time, much); return o; }
  if (kind == 3u && fell()) { o = gneiss(p, n, px, lump(p * vec3f(.21, .21, .29)), mix(.5, lump(p * vec3f(1.3, 1.3, 1.9) + 11), 1 - smoothstep(.35, 1.4, px))); let turf = smoothstep(.70, .86, n.z + .16 * (mid - .5)); if (frost()) { let q = winter_rock(p, n, px); if (q.rock > 0) { o.color = mix(SNOW, q.color, q.rock); o.normal = normalize(mix(n, q.normal, q.rock)); } o.color = mix(o.color, SNOW, turf); return o; } o.color = mix(o.color, mix(vec3f(.150, .092, .030), vec3f(.088, .090, .030), mid) * (.8 + .4 * fine), turf); return o; }
  if (kind == 3u) { let own = vec3f(0, 0, select(0.0, 3.0, (k & 4095u) < 3500u)); o = stone_at(p - own, n, px, p.z - SEA_LEVEL, 1 - n.z, 0, lump(p * vec3f(.23, .23, .31)), mix(.5, lump(p * vec3f(1.1, 1.1, 1.7) + 11), 1 - smoothstep(.35, 1.4, px)), 1); return o; }
  if (kind == 4u) { let low = smoothstep(1.6, .1, i.place.z + (mid - .5) * .9); let rust = smoothstep(.66, .80, mid * .7 + fine * .3); c = mix(c, vec3f(.150, .062, .026) * (.7 + .6 * fine), .75 * rust); o.color = mix(c * (.88 + .24 * fine), vec3f(.560, .520, .440), .55 * low + .22 * smoothstep(.5, 1.0, n.z)); return o; }     // white dust lies on it
  if (kind == 2u) {                                                          // stones of all lengths in courses; dark gaps, lichen
    let w = clamp(px, .004, .3); let q = v / .135 + 1.5 * (lump(vec3f(u * .55, v * 1.7, 3)) - .5); let row = floor(q); let f = q - row; let r = u32(i32(row) + 64); let x = u / (.24 + .20 * hash1(r * 7u + 1u)) + hash1(r * 11u) * 5 + .9 * (lump(vec3f(u * 1.3, row * 3.7, 9)) - .5); let no = floor(x); let g = x - no; let id = hash1(r * 131u + u32(i32(no) + 512) * 17u);
    let gap = max(smoothstep(.13 + w * 3, .02, min(f, 1 - f)), smoothstep(.09 + w * 2, .01, min(g, 1 - g))) * (1 - smoothstep(.05, .16, px)); c = mix(vec3f(.330, .315, .265), vec3f(.560, .535, .455), id) * (.80 + .40 * fine); c = mix(c, vec3f(.500, .400, .230), .30 * smoothstep(.70, .95, hash1(r * 17u + u32(i32(no) + 512) * 5u))); c = mix(c, vec3f(.235, .245, .175), .45 * smoothstep(.55, .75, mid)); c *= 1 - .52 * gap; if (fell()) { c = mix(vec3f(lum(c)), c, .45) * vec3f(.50, .50, .52) * (1 - .3 * gap); }
    let along = normalize(vec3f(-n.y, n.x, 0) + vec3f(1e-4, 0, 0)); let a = hash1(r * 23u + u32(i32(no) + 512) * 3u) - .5; o.color = c; o.normal = normalize(n + near * (along * (.5 * a + .6 * (smoothstep(.72, 1.0, g) - smoothstep(.28, 0.0, g))) + vec3f(0, 0, .5 * (smoothstep(.7, 1.0, f) - smoothstep(.3, 0.0, f)) + .3 * (id - .5)))); return o;
  }
  c *= (.80 + .20 * mid + .22 * (fine - .5)); c = mix(c, c * vec3f(1.0, .92, .78), .45 * smoothstep(.62, .85, lump(p * vec3f(.7, .7, 1.1) + 31))); let e = .06; let h = lump(p * 9.0); let r = vec3f(lump((p + vec3f(e, 0, 0)) * 9.0), lump((p + vec3f(0, e, 0)) * 9.0), lump((p + vec3f(0, 0, e)) * 9.0)) - h; o.normal = normalize(n - r * (.55 * near));
  if (u > .03 && px < .10) { let a = fract(u / .23) - .5; let pipe = smoothstep(.27, .20, abs(a)) * smoothstep(.02, .10, v); let along = normalize(vec3f(-n.y, n.x, 0) + vec3f(1e-4, 0, 0)); o.normal = normalize(o.normal + along * (a * 1.9 * pipe * near)); c *= 1 - .07 * pipe * near; }
  o.color = c; return o;
}
fn props_foot(i: PropsIn) -> vec2f { return vec2f(fwidth(i.uv.x), length(fwidth(i.rel))); }
fn props_paint(i: PropsIn, foot: vec2f) -> Surface { var s = surface_default(); s.geo = normalize(i.n); let kind = props_stuff(i); if (kind > 0) { let q = stuff(i, foot, kind); s.normal = q.normal; s.albedo = q.color * mix(1, .56, F.wet * step(f32(kind), 3.5)); s.ao = i.k.y; s.rough = select(.9, .42, kind == 4u); if (frost() && kind < 4u) { let on = smoothstep(.55, .80, q.normal.z); s.albedo = mix(s.albedo, SNOW, on); s.normal = normalize(mix(s.normal, s.geo, on)); } return s; } s.normal = s.geo; s.albedo = painted(i, foot); s.ao = i.k.y; s.rough = .55; return s; }
fn props_surface(i: PropsIn) -> Surface {
  // level of detail limited per picture, so that neighbours in the atlas do not bleed into each other
  let size = vec2f(textureDimensions(propsBase)); var dx = dpdx(i.uv); var dy = dpdy(i.uv); let a = length(dx * size); let b = length(dy * size); let level = log2(max(max(a, b) / min(max(a, b) / max(min(a, b), 1e-4), 8.0), 1e-4)); let k = exp2(min(i.level - level, 0)); dx *= k; dy *= k;
  let c = textureSampleGrad(propsBase, propsSampler, i.uv, dx, dy).rgb; let m = textureSampleGrad(propsNormal, propsSampler, i.uv, dx, dy).rg * 2 - 1; let r = textureSampleGrad(propsOrm, propsSampler, i.uv, dx, dy).rgb;
  var s = surface_default(); let N = normalize(i.n); let T = normalize(i.t.xyz - N * dot(i.t.xyz, N)); let B = cross(N, T) * sign(i.t.w); s.geo = N; s.albedo = c; s.normal = normalize(T * m.x + B * m.y + N * sqrt(max(1 - dot(m, m), .04))); s.ao = r.r * i.k.y; s.rough = max(r.g, .12); s.metal = r.b; return s;
}
/** Red and white tape: the stripes of the film, five per metre, slanted. Two-sided. */
fn props_ribbon(i: PropsIn) -> Surface { var s = surface_default(); let x = i.uv.x * 7 + i.uv.y * .63; s.albedo = mix(vec3f(.62, .62, .60), vec3f(.55, .025, .02), props_wave(x, max(fwidth(x), 1e-4))); s.rough = .35; let n = normalize(i.n); s.geo = select(-n, n, dot(n, i.rel) <= 0); s.normal = s.geo; return s; }

fn props_gone(i: PropsIn) -> bool { return (i.k.z > .001 && i.k.z < .999) || i.k.x < props_noise(i.pos.xy); }
fn props_lit(i: PropsIn, s: Surface) -> vec4f { var c = shade(s, i.rel, ambient_fetch(i.place.xy, i.place.z), sun_visible(i.rel, s.geo, i.pos.xy), vec3f(0)); if (quarry()) { c += s.albedo * (1 - s.metal) * s.ao * quarry_bounce(s.geo); } return vec4f(c, 1); }
@fragment fn props_fs(i: PropsIn) -> @location(0) vec4f { let foot = props_foot(i); var s = props_surface(i); if (is_painted(i)) { s = props_paint(i, foot); } if (props_gone(i)) { discard; } return props_lit(i, s); }
@fragment fn props_tape_fs(i: PropsIn) -> @location(0) vec4f { let s = props_ribbon(i); if (props_gone(i)) { discard; } return props_lit(i, s); }

/** Mirror and cube: no bumps, no gloss. */
fn props_plain(i: PropsIn, c: vec3f, n: vec3f, ao: f32) -> vec4f {
  var o = c * ambient_eval(ambient_fetch(i.place.xy, i.place.z), n) * ao; if (F.sun > 0) { let NoL = dot(n, F.sunDir); if (NoL > 0) { o += F.sunColor * F.sun * sun_visible_vertex(i.rel) * NoL * c / PI; } } return vec4f(o, 1);
}
@fragment fn props_far(i: PropsIn) -> @location(0) vec4f { let foot = props_foot(i); let c = textureSampleBias(propsBase, propsSampler, i.uv, 1).rgb; let ao = textureSampleBias(propsOrm, propsSampler, i.uv, 1).r * i.k.y; if (is_painted(i)) { let kind = props_stuff(i); if (kind > 0) { return props_plain(i, stuff(i, foot, kind).color, normalize(i.n), i.k.y); } return props_plain(i, painted(i, foot), normalize(i.n), i.k.y); } return props_plain(i, c, normalize(i.n), ao); }
@fragment fn props_tape_far(i: PropsIn) -> @location(0) vec4f { let s = props_ribbon(i); if (i.k.z > .001 && i.k.z < .999) { discard; } return props_plain(i, s.albedo, s.normal, 1); }
