// Moor, hills, mountains and the sea around the road of Skye, from 130 m to 7 km. Data: pipeline/skye/hills.py. Comes after SHARED and downs.wgsl. The downs of Dorset (pipeline/dorset/hills.py) have the same mesh and pictures with other colours: downs_shade(). So have the mountains of Norway (pipeline/norway/hills.py): fell_shade().

struct HillParams { lo: vec2f, cell: f32, low: f32, unit: f32, sea: f32, size: f32, free: f32 }
@group(1) @binding(0) var<uniform> G: HillParams;
@group(1) @binding(1) var hillSampler: sampler;
@group(1) @binding(2) var hillColor: texture_2d<f32>;      // albedo seen from above
@group(1) @binding(3) var hillShape: texture_2d<f32>;      // slope: x, y of the normal; bare rock
@group(1) @binding(4) var hillLight: texture_2d<f32>;      // first sun, second sun, open sky

struct HillIn { @builtin(position) pix: vec4f, @location(0) rel: vec3f }
@vertex fn hill_vs(@location(0) v: vec4u) -> HillIn { var o: HillIn; o.rel = vec3f(G.lo + (vec2f(v.xy) + vec2f(f32(v.w & 255u), f32(v.w >> 8u)) / 256) * G.cell, f32(v.z) * G.unit + G.low) - V.cam; o.pix = V.viewProj * vec4f(o.rel, 1); return o; }

fn hill_noise(p: vec2f) -> f32 {
  let i = floor(p); let f = p - i; let u = f * f * (3 - 2 * f); let q = vec2u(vec2i(i) + 32768); let k = q.x + q.y * 65536u;
  return mix(mix(hash1(k), hash1(k + 1u), u.x), mix(hash1(k + 65536u), hash1(k + 65537u), u.x), u.y);
}

fn water_height(p: vec2f) -> f32 { let t = F.time; return hill_noise(p / 2.9 + vec2f(.31, .22) * t) * 1.5 + hill_noise(vec2f(p.x * .8 - p.y * .6, p.x * .6 + p.y * .8) / 1.1 + vec2f(-.35, .5) * t) * .55; }
/** Loch and sea: dark water that shows the sky; far away the waves are only roughness, and they lift the mirrored ray. Beside the road one sees them, driven by the wind. */
fn hill_water(rel: vec3f, dist: f32) -> vec3f {
  let v = rel / dist; let near = 1 - smoothstep(40.0, 420.0, dist); var m = vec2f(0); if (near > 0) { let p = rel.xy + V.cam.xy; let h = water_height(p); let e = .35; m = vec2f(water_height(p + vec2f(e, 0)) - h, water_height(p + vec2f(0, e)) - h) * (near * .22 / e); }
  var r = normalize(vec3f(v.xy, abs(v.z) + .10)); r = normalize(r - vec3f(m * (2 * abs(v.z) + .35), 0)); let f = .02 + .98 * pow(1 - sat(-v.z + .11 + dot(v.xy, m) * -1.2), 5.0); var c = mix(vec3f(.010, .017, .020) * F.sky, sky_color(r), f);
  if (F.sun > 0) { let h = normalize(F.sunDir - v); let a = h.xy / max(h.z, .02); let s2 = .034; c += F.sunColor * F.sun * sun_glitter() * f * exp(-dot(a, a) / s2) / (4 * PI * s2 * max(-v.z, .04) * sq(sq(h.z))) * .5; }
  return c;
}

/** The sea in front of the cliffs, e = metres to the water line, < 0: milky and green over the shallows, blue further out, surf that runs up the beach. */
fn downs_sea(rel: vec3f, dist: f32, e: f32, light: vec3f) -> vec3f {
  let v = rel / dist; let p = rel.xy + V.cam.xy; let t = F.time; let up = (A.up.rgb * (closed_gain() * (1 - evening())) + A.lateUp.rgb * evening()) * F.sky; let sun = F.sunColor * (F.sun * light.x * max(F.sunDir.z, 0) / PI);
  let near = 1 - smoothstep(60.0, 900.0, dist); let by = max(.35, dist * .004); let h = water_height(p / 1.7); let m = vec2f(water_height((p + vec2f(by, 0)) / 1.7) - h, water_height((p + vec2f(0, by)) / 1.7) - h) * (near * .30 / by);
  var r = normalize(vec3f(v.xy, abs(v.z) + .10)); r = normalize(r - vec3f(m * (2 * abs(v.z) + .35), 0)); let f = .02 + .98 * pow(1 - sat(-v.z + .13 + dot(v.xy, m) * -1.2), 5.0);
  let patches = hill_noise(p / 210.0) - .5; let deep = 1 - exp(min(e + 14 * patches, 0) / 46.0); let far = 1 - exp(min(e, 0) / 420.0); var c = mix(vec3f(.115, .215, .180), vec3f(.022, .082, .100), deep); c = mix(c, vec3f(.009, .033, .058), far); c *= (up + sun) * (1 + .25 * patches);
  // surf: three waves on their way to the beach, torn into pieces, and the edge of the last one
  let bend = hill_noise(p / 37.0) * 1.7 + hill_noise(p / 11.0) * .5; let run = -e / 15.0 + t * .085 + bend; let wave = fract(run); let torn = hill_noise(p / 2.3 + vec2f(.2, .1) * t); let lace = hill_noise(p / .8 + 3); let reach = exp(min(e, 0) / 17.0);
  let crest = smoothstep(0.0, .08, wave) * smoothstep(.55, .10, wave); let edge = smoothstep(-5.5, -.8, e + 2.2 * sin(t * .53 + bend * 2.5)); let foam = sat(crest * reach * smoothstep(.12, .62, torn + reach * .35) * 1.15 + edge * (.55 + .5 * lace));
  // the swell is no mirror: it shows the sky from low down to high up at once, more of it the further away
  let swell = .10 + .22 * smoothstep(80.0, 900.0, dist); let sky = (sky_color(r) + sky_color(normalize(r + vec3f(.05, -.04, swell))) + sky_color(normalize(r + vec3f(-.06, .05, swell * 2.2)))) / 3;
  c = mix(c, sky, f * (1 - .8 * foam)); c = mix(c, vec3f(.62, .65, .64) * (up + sun), foam * mix(1, .7, smoothstep(300.0, 1500.0, dist)));
  if (F.sun > 0) { let q = normalize(F.sunDir - v); let a = (q.xy / max(q.z, .02)) - m * .5; let s2 = .022; c += F.sunColor * F.sun * light.x * f * exp(-dot(a, a) / s2) / (4 * PI * s2 * max(-v.z, .04) * sq(sq(q.z))) * .35; }
  return c;
}
/** Grass, fields, chalk and sea of Dorset. n of the grass comes from the picture, a cliff has that of its own triangles. */
fn downs_shade(rel: vec3f) -> vec3f {
  let p = rel + V.cam; let uv = (p.xy - G.lo) / G.size; let dist = length(rel); let a = dpdx(rel); let b = dpdy(rel); let px = max(length(a), length(b)); var g = normalize(cross(a, b)); if (dot(g, rel) > 0) { g = -g; }
  let col = textureSample(hillColor, hillSampler, uv).rgb; let shape = textureSample(hillShape, hillSampler, uv).rgb; let light = textureSample(hillLight, hillSampler, uv).rgb; let e = (shape.z - .5) * 200;
  if (p.z < G.sea + .12) { return downs_sea(rel, dist, e, light); }
  var n = vec3f(shape.xy * 2 - 1, 0); n.z = sqrt(max(1 - dot(n.xy, n.xy), .02)); if (quarry() && n.z < .6) { let side = length(g.xy); g = normalize(vec3f(mix(g.xy, normalize(n.xy) * side, smoothstep(.55, .85, side)), g.z)); n = g; } /* the wall of a pit is lit as one, and not triangle by triangle */ var c = col * downs_lift(); let far = smoothstep(260.0, 1300.0, dist);
  if (far < 1) { let q = mat2x2f(.8, .6, -.6, .8) * p.xy; let x = hill_noise(q / 9.0) - .5; let y = hill_noise(p.xy / 2.6 + 17) - .5; let k = (hill_noise(q / .9 + 5) - .5) * (1 - smoothstep(120.0, 420.0, dist)); c *= 1 + (1 - far) * (x * .32 + y * .34 + k * .4); n = normalize(n + vec3f(y * .16, x * .14, 0) * (1 - far)); }
  let q = coast_at(p, g, min(px, dist * .004)); let rock = q.rock * select(smoothstep(100.0, 75.0, e), 1.0, quarry()); c = mix(c, q.color, rock); n = normalize(mix(n, q.normal, rock)); let grass = 1 - rock;                // chalk lies open only at the sea
  let w = evening(); let up = (A.up.rgb * (closed_gain() * (1 - w)) + A.lateUp.rgb * w) * F.sky; let sun = F.sunColor * (F.sun * light.x / PI);
  // a cliff also gets what beach, water and the wall beside it throw back
  var l = up * ((.5 + .5 * n.z) * mix(light.z, 1, rock)) + (up * .34 + sun * vec3f(.36, .34, .29)) * ((.5 - .5 * n.z) * rock); if (quarry()) { l += quarry_bounce(n) * ((1 - rock) * smoothstep(34.0, 31.0, p.z) * smoothstep(8.0, 12.0, e)); } if (F.sun > w) { l += sun_tint() * (haze() * .174 * max(dot(n, F.sunDir), 0)); }
  return c * (l + sun * (max(dot(n, F.sunDir), 0) * (1 - .15 * grass) + .10 * grass));
}

/** The fjord: dark green water, calm, so that it shows the mountains on its other side and the sky only from high up. light.y = wood on the shore */
fn fjord(rel: vec3f, dist: f32) -> vec3f {
  let v = rel / dist; let p = rel.xy + V.cam.xy; let near = 1 - smoothstep(60.0, 700.0, dist); let e = max(.35, dist * .004); let h = water_height(p / 1.6); let m = vec2f(water_height((p + vec2f(e, 0)) / 1.6) - h, water_height((p + vec2f(0, e)) / 1.6) - h) * (near * .16 / e);
  let up = (A.up.rgb * (closed_gain() * (1 - evening())) + A.lateUp.rgb * evening()) * F.sky; var r = normalize(vec3f(v.xy, abs(v.z) + .07)); r = normalize(r - vec3f(m * (2 * abs(v.z) + .35), 0)); let f = .02 + .98 * pow(1 - sat(-v.z + .10 + dot(v.xy, m) * -1.2), 5.0);
  let gust = smoothstep(.45, .75, hill_noise(p / vec2f(240, 90)) + .3 * (hill_noise(p / 31.0) - .5)); let walls = mix(vec3f(.085, .082, .066), vec3f(.200, .215, .235), smoothstep(.10, .34, r.z)) * (up + F.sunColor * (F.sun * .10));
  var c = mix(vec3f(.010, .024, .024) * (up + F.sunColor * (F.sun * .10)), mix(walls, sky_color(r), smoothstep(.16, .46, r.z + .22 * gust + .10 * (hill_noise(p / 9.0) - .5))), f);
  if (F.sun > 0) { let q = normalize(F.sunDir - v); let a = q.xy / max(q.z, .02) - m * .5; let s2 = .016; c += F.sunColor * F.sun * f * exp(-dot(a, a) / s2) / (4 * PI * s2 * max(-v.z, .04) * sq(sq(q.z))) * .35; }
  return c;
}
/** The fjord in March: snow on the ice, swept away by the wind here and there down to the dark ice, cracks where the tide lifts it, and open water far out. light.x = sun */
fn frozen_fjord(rel: vec3f, dist: f32, light: vec3f) -> vec3f {
  let v = rel / dist; let p = rel.xy + V.cam.xy; let up = (A.up.rgb * (closed_gain() * (1 - evening())) + A.lateUp.rgb * evening()) * F.sky; let sun = F.sunColor * (F.sun * light.x / PI); let q = mat2x2f(.8, .6, -.6, .8) * p; let e = max(1.0, dist * .006);
  let big = hill_noise(p / vec2f(210, 130)); let mid = hill_noise(q / vec2f(47, 19)); let small = mix(.5, hill_noise(q / vec2f(9, 3.4)), 1 - smoothstep(150.0, 700.0, dist)); let swept = smoothstep(.56, .66, .55 * big + .33 * mid + .12 * small);
  let a = hill_noise(p / 96.0 + 9) + .16 * hill_noise(q / 14.0); let w = .0035 * e; let crack = smoothstep(.010 + w, .003, abs(a - .56)) * min(1.0, 2.4 / e); let ridge = smoothstep(.030 + w, .008, abs(a - .56)) * (1 - crack);
  let n = normalize(vec3f((small - .5) * .16 + (mid - .5) * .05, (hill_noise(q / vec2f(5, 7) + 31) - .5) * .12, 1)); let lit = up + sun * max(dot(n, F.sunDir), 0); var c = SNOW * .97 * (1 + .10 * (mid - .5) + .08 * (small - .5) + .05 * ridge) * lit;
  let r = normalize(vec3f(v.xy, abs(v.z) + .05)); let f = .03 + .97 * pow(1 - sat(-v.z + .06), 5.0); let mirror = mix(vec3f(.30, .32, .35) * up, sky_color(r), smoothstep(.12, .40, r.z)); let ice = mix(vec3f(.060, .105, .125) * lit * (1 + .8 * (small - .5)), mirror, f * .75); c = mix(c, ice, swept * .86); c = mix(c, vec3f(.045, .075, .090) * lit, crack * .8);
  let open = smoothstep(.60, .635, .72 * hill_noise(p / vec2f(520, 900) + 5) + .28 * hill_noise(p / 120.0)) * smoothstep(260.0, 520.0, dist); return mix(c, mix(vec3f(.010, .024, .026) * lit, mirror, f), open);
}
/** The mountains in March: snow, grey walls that are too steep for it, woods of dark spruce and frosted birch. */
fn winter_shade(rel: vec3f) -> vec3f {
  let p = rel + V.cam; let uv = (p.xy - G.lo) / G.size; let dist = length(rel); let a = dpdx(rel); let b = dpdy(rel); let px = max(length(a), length(b)); var g = normalize(cross(a, b)); if (dot(g, rel) > 0) { g = -g; }
  let shape = textureSample(hillShape, hillSampler, uv).rgb; let light = textureSample(hillLight, hillSampler, uv).rgb; if (p.z < G.sea + .12) { return frozen_fjord(rel, dist, light); }
  var n = vec3f(shape.xy * 2 - 1, 0); n.z = sqrt(max(1 - dot(n.xy, n.xy), .02)); let far = smoothstep(260.0, 1300.0, dist); let tree = light.y; let q = mat2x2f(.8, .6, -.6, .8) * p.xy; let x = hill_noise(q / 9.0) - .5; let y = hill_noise(p.xy / 3.1 + 17) - .5; let wide = hill_noise(q / 61.0 + 3) - .5;
  var c = SNOW * (1 + .10 * wide + (1 - far) * .08 * x); var see = 1 - smoothstep(1500.0, 3200.0, dist); let steep = 1 - n.z; var rock = smoothstep(.27, .42, steep + .26 * wide * .8 + .16 * x) * .85; var wall = vec3f(.140, .142, .150) * (1 + .5 * x);
  if (see > 0) { let r = winter_rock(p, normalize(mix(g, n, .45)), min(px, dist * .004)); if (r.rock > 0) { wall = mix(wall, r.color, see); n = normalize(mix(n, r.normal, r.rock * .7 * see)); } rock = mix(rock, r.rock, see); } rock *= 1 - tree; c = mix(c, wall, rock);
  let kind = smoothstep(.44, .58, hill_noise(q / 5.3 + 40)); let k = (hill_noise(q / .9 + 5) - .5) * (1 - smoothstep(120.0, 420.0, dist)); let crown = mix(mix(vec3f(.050, .066, .054), vec3f(.400, .425, .455), .34 + .5 * (y + .5) * (1 - far)), vec3f(.300, .308, .325), .55 * kind) * (1 + (1 - far) * (.8 * y + .5 * k)); c = mix(c, crown, tree * .92); n = normalize(n + vec3f(y, x, 0) * ((1 - far) * .6 * tree));
  let w = evening(); let up = (A.up.rgb * (closed_gain() * (1 - w)) + A.lateUp.rgb * w) * F.sky; let sun = F.sunColor * (F.sun * light.x / PI); var l = up * ((.5 + .5 * n.z) * light.z) + (up * .6 + sun * max(F.sunDir.z, 0)) * SNOW * (.5 - .5 * n.z); if (F.sun > w) { l += sun_tint() * (haze() * .174 * max(dot(n, F.sunDir), 0)); }
  return c * (l + sun * max(dot(n, F.sunDir), 0) * (1 - .25 * tree));
}
/** Mountains around the fjord: golden wood, fell in rust and straw, gneiss, snow. The light map has the sun, the wood, the open sky. */
fn fell_shade(rel: vec3f) -> vec3f {
  let p = rel + V.cam; let uv = (p.xy - G.lo) / G.size; let dist = length(rel); let a = dpdx(rel); let b = dpdy(rel); let px = max(length(a), length(b)); var g = normalize(cross(a, b)); if (dot(g, rel) > 0) { g = -g; }
  let col = textureSample(hillColor, hillSampler, uv).rgb; let shape = textureSample(hillShape, hillSampler, uv).rgb; let light = textureSample(hillLight, hillSampler, uv).rgb; if (p.z < G.sea + .12) { return fjord(rel, dist); }
  var n = vec3f(shape.xy * 2 - 1, 0); n.z = sqrt(max(1 - dot(n.xy, n.xy), .02)); var c = col; let far = smoothstep(260.0, 1300.0, dist); let tree = light.y; var deep = 0.0;
  if (far < 1) {                                                             // the pictures have 7 m per dot: crowns, tufts and stones come from noise
    let q = mat2x2f(.8, .6, -.6, .8) * p.xy; let x = hill_noise(q / 9.0) - .5; let y = hill_noise(p.xy / 3.1 + 17) - .5; let k = (hill_noise(q / .9 + 5) - .5) * (1 - smoothstep(120.0, 420.0, dist)); let kind = hill_noise(q / 5.3 + 40);
    c *= 1 + (1 - far) * (x * .50 + y * mix(.45, .95, tree) + k * mix(.45, .70, tree)); c = mix(c, mix(vec3f(.030, .042, .017), vec3f(.310, .185, .030), smoothstep(.46, .54, kind)) * (.7 + 1.2 * (y + .5) * (k + .7)), .45 * tree * (1 - far)); n = normalize(n + vec3f(y, x, 0) * ((1 - far) * mix(.22, .75, tree))); deep = tree * (1 - far) * sat(.35 - y);
  }
  let snow = smoothstep(.42, .62, col.b); let see = 1 - smoothstep(900.0, 2200.0, dist); var rock = 0.0; if (see > 0 && snow < 1) { let q = gneiss_at(p, normalize(mix(g, n, .35)), min(px, dist * .004)); rock = max(q.rock, smoothstep(.55, .9, shape.z)) * (1 - tree) * (1 - snow) * see; if (q.rock > 0) { c = mix(c, q.color, rock * min(q.rock * 1.4, 1)); n = normalize(mix(n, q.normal, rock * .8)); } }
  let w = evening(); let up = (A.up.rgb * (closed_gain() * (1 - w)) + A.lateUp.rgb * w) * F.sky; let sun = F.sunColor * (F.sun * light.x / PI); let soft = (1 - max(rock, shape.z)) * (1 - snow);
  var l = up * ((.5 + .5 * n.z) * light.z * (1 - .55 * deep)) + sun * (.10 * (1 - n.z)); if (F.sun > w) { l += sun_tint() * (haze() * .174 * max(dot(n, F.sunDir), 0)); }
  return c * shot_tone(.9 * soft) * (l + sun * (max(dot(n, F.sunDir), 0) * (1 - .25 * soft) + .16 * soft) * (1 - .4 * deep));
}

fn hill_shade(rel: vec3f) -> vec3f {
  if (downs()) { return downs_shade(rel); } if (frost()) { return winter_shade(rel); } if (fell()) { return fell_shade(rel); }
  let p = rel.xy + V.cam.xy; let uv = (p - G.lo) / G.size; let dist = length(rel); let far = smoothstep(260.0, 1300.0, dist);
  let col = textureSample(hillColor, hillSampler, uv).rgb; let shape = textureSample(hillShape, hillSampler, uv).rgb; let light = textureSample(hillLight, hillSampler, uv).rgb;
  if (rel.z + V.cam.z < G.sea + .12) { return hill_water(rel, dist); }
  var n = vec3f(shape.xy * 2 - 1, 0); n.z = sqrt(max(1 - dot(n.xy, n.xy), .02)); let grass = 1 - shape.z; var c = col;
  if (far < 1) {                                                             // the pictures have 7 m per dot: tufts and stones close by come from noise
    let q = mat2x2f(.8, .6, -.6, .8) * p; let a = hill_noise(q / 9.0) - .5; let b = hill_noise(p / 2.6 + 17) - .5; let k = (hill_noise(q / .9 + 5) - .5) * (1 - smoothstep(120.0, 420.0, dist));
    c *= 1 + (1 - far) * (a * .55 + b * .55 + k * .5); c = mix(c, c * vec3f(1.18, .90, .70), (1 - far) * sat(a * 1.6 + .2) * grass); n = normalize(n + vec3f(b * .25, a * .20, 0) * (1 - far));
  }
  let w = evening(); let l = F.sunDir; let up = (A.up.rgb * (closed_gain() * (1 - w)) + A.lateUp.rgb * w) * F.sky; var e = up * ((.5 + .5 * n.z) * light.z);
  if (F.sun > 0) {
    if (F.sun > w) { e += sun_tint() * (haze() * .174 * max(dot(n, l), 0)); }
    // blades of grass stand upright: a low sun finds them where the ground itself is hardly lit
    let shine = max(dot(n, l), 0) * (1 - .3 * grass) + .24 * grass; e += F.sunColor * (F.sun * mix(light.x, light.y, step(1e-4, w)) * shine / PI);
  }
  return c * shot_tone(.9 * grass) * e;
}
@fragment fn hill_fs(i: HillIn, @builtin(front_facing) front: bool) -> @location(0) vec4f { return vec4f(hill_shade(i.rel), select(-1.0, 1.0, front || V.kind < .5)); }
