// Moor, hills, mountains and the sea around the road of Skye, from 130 m to 7 km. Data: pipeline/skye/hills.py. Comes after SHARED.

struct HillParams { lo: vec2f, cell: f32, low: f32, unit: f32, sea: f32, size: f32, free: f32 }
@group(1) @binding(0) var<uniform> G: HillParams;
@group(1) @binding(1) var hillSampler: sampler;
@group(1) @binding(2) var hillColor: texture_2d<f32>;      // albedo seen from above
@group(1) @binding(3) var hillShape: texture_2d<f32>;      // slope: x, y of the normal; bare rock
@group(1) @binding(4) var hillLight: texture_2d<f32>;      // first sun, second sun, open sky

struct HillIn { @builtin(position) pix: vec4f, @location(0) rel: vec3f }
@vertex fn hill_vs(@location(0) v: vec4u) -> HillIn { var o: HillIn; o.rel = vec3f(G.lo + vec2f(v.xy) * G.cell, f32(v.z) * G.unit + G.low) - V.cam; o.pix = V.viewProj * vec4f(o.rel, 1); return o; }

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

fn hill_shade(rel: vec3f) -> vec3f {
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
