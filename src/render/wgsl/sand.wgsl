// A beach (strand() in ambient.wgsl): the sand of the track (road.wgsl) and of the land beside it (land.wgsl) from one function of the place in the world, so that nobody sees where one mesh ends and the other begins.
// Pale and loose where the sun has dried it, dark and firm where the last tide was, a mirror where the last wave was. Heights are metres above the sea.

const SAND_DRY = vec3f(.455, .335, .205); const SAND_DAMP = vec3f(.285, .212, .134); const SAND_WET = vec3f(.158, .118, .076);

/** g = slope of the ground towards east and north. sheet = closed water of the last wave, foam = what it carries */
struct Sand { color: vec3f, g: vec2f, damp: f32, wet: f32, sheet: f32, foam: f32, lost: f32 }

/** A wave runs up the beach fast and back slowly. Height that it reaches at a place, metres above the sea; y = how fresh it is, 1 = on its way up. */
fn swash(p: vec2f) -> vec2f {
  let along = p.y + .25 * p.x; let a = hill_noise2(vec2f(along / 34.0, 3.7)) * 2.6 + hill_noise2(vec2f(along / 9.0, 11.2)) * .7; let u = fract(F.time / 7.4 + a); let up = smoothstep(0.0, .30, u) * (1 - smoothstep(.30, 1.0, u)); let k = .55 + .75 * hill_noise2(vec2f(along / 52.0, floor(F.time / 7.4 + a) * 1.37));
  return vec2f(.03 + .29 * up * k + .07 * (hill_noise2(p / 3.1) - .5) * up, 1 - smoothstep(.26, .62, u));
}
fn hill_noise2(p: vec2f) -> f32 { let i = floor(p); let f = p - i; let u = f * f * (3 - 2 * f); let q = vec2u(vec2i(i) + 32768); let k = q.x + q.y * 65536u; return mix(mix(hash1(k), hash1(k + 1u), u.x), mix(hash1(k + 65536u), hash1(k + 65537u), u.x), u.y); }

/** p = place in the world, up = metres above the sea, rolled = how firmly wheels have pressed it (0 .. 1), dug = torn open by a tyre just now */
fn sand_at(p: vec2f, up: f32, dx: vec2f, dy: vec2f, rolled: f32, dug: f32) -> Sand {
  var o: Sand; let px = max(max(length(dx), length(dy)), 1e-5); let lv = log2(px * .7 * f32(textureDimensions(noiseTex).x));
  let big = textureSampleLevel(noiseTex, softRepeat, p / 75, N_COARSE, 0); let n7 = textureSampleLevel(noiseTex, softRepeat, p / 7.3 + vec2f(.13, .41), N_ROAD, lv - 2.87); let n1 = textureSampleGrad(noiseTex, softRepeat, p / 1.13 + vec2f(.57, .29), N_ROAD, dx / 1.13, dy / 1.13); let q = mat2x2f(.8, .6, -.6, .8) * p;
  let l2 = textureSampleGrad(noiseTex, softRepeat, p * .43, N_WATER, dx * .43, dy * .43); let l6 = textureSampleGrad(noiseTex, softRepeat, q * .131 + .37, N_WATER, dx * .131, dy * .131);
  // how damp: below about a metre it is the beach that the tide has left; rain makes everything dark
  let h = up + (n7.x - .5) * .34 + (n1.y - .5) * .10 + (big.y - .5) * .5; let film = 1 - smoothstep(.16, .44, up + (n7.y - .5) * .12 + (n1.x - .5) * .05); let damp = max(max(1 - smoothstep(.62, 1.55, h), dug * .75), F.wet * .92);
  let loose = (1 - damp * .85) * (1 - rolled);
  var c = mix(SAND_DRY, SAND_DAMP, damp); c = mix(c, SAND_WET, film); c *= 1 + (big.x - .5) * .28 + (n7.z - .5) * .16 + (n1.z - .5) * .10; c = mix(c, c * vec3f(1.05, .96, .86), smoothstep(.45, .7, big.z)); c = mix(c, c * mix(.80, .90, damp), rolled * .8);
  // lumps and hollows that feet and wind have made; near the water it lies flat
  var g = ((l2.xy - .5) * .42 + (l6.zw - .5) * .30) * mix(.16, 1, loose); g += (l6.xy - .5) * .10;
  // ripples: of the wind on the dry sand, of the water on the damp one; they come and go
  let dir = normalize(vec2f(-.93, .30) + (big.xy - .5) * .9); let size = mix(.105, .19, damp); let phase = dot(p, dir) / size + n1.x * 1.1 + n7.w * 7; let there = mix(smoothstep(.44, .60, n7.y + (n1.w - .5) * .3) * .9, smoothstep(.50, .66, n7.w) * .75, damp) * (1 - rolled) * (1 - film);
  let blur = (abs(dot(dx, dir)) + abs(dot(dy, dir))) / size; let sharp = 1 - smoothstep(.22, .60, blur); let s = sin(phase * 2 * PI); let steep = mix(.22, .26, damp) * there; g += dir * (s * steep * sharp); c *= 1 + .10 * there * sharp * cos(phase * 2 * PI); o.lost = steep * steep * .5 * (1 - sharp);
  // grains, shells and small stones close by
  let near = 1 - smoothstep(.004, .016, px); if (near > 0) { let k = textureSampleGrad(noiseTex, softRepeat, q / .173, N_ROAD, dx / .173, dy / .173); c *= 1 + near * ((k.x - .5) * .42 + (k.y - .5) * .24); g += (k.zw - .5) * (.34 * near * mix(1, .45, damp)); c = mix(c, vec3f(.52, .48, .42), near * smoothstep(.86, .93, k.y + (n1.w - .5) * .16) * .5); }
  // the tide line: weed and bits of wood in thin broken lines
  let line = up - 1.02 - (n7.x - .5) * .30 - (big.w - .5) * .3; let weed = exp(-sq(line / .022)) + .7 * exp(-sq((line + .17) / .014)); let n04 = textureSampleGrad(noiseTex, softRepeat, q / .43, N_ROAD, dx / .43, dy / .43); let bits = smoothstep(.56, .66, n04.w * .55 + n1.w * .45 + (n7.w - .5) * .35); let w = sat(weed * bits * 1.3) * (1 - rolled) * (1 - smoothstep(.03, .25, px)); c = mix(c, mix(vec3f(.060, .040, .020), vec3f(.085, .080, .030), n04.x), w * .75); g += (n04.xz - .5) * (w * .8);
  // the last wave
  let sw = swash(p); let front = sw.x - up; o.sheet = .85 * smoothstep(-.006, .060, front); if (o.sheet > 0) { let lace = hill_noise2(p / .34 + vec2f(F.time * .10, 0)) * .55 + hill_noise2(p / .11) * .45; let band = 1 - smoothstep(.0, .055, front); o.foam = o.sheet * sat(band * (.35 + .75 * sw.y) * smoothstep(.25, .60, lace + band * .2) + .55 * sw.y * smoothstep(.50, .72, lace) * (1 - smoothstep(.05, .30, front))); }
  g *= 1 - .9 * film; o.color = c; o.g = g; o.damp = damp; o.wet = max(film, o.sheet); return o;
}

/** The sand as a surface. east, north = the axes of the world, in an image behind an end those of the mirror. */
fn sand_ground(q: Sand, geo: vec3f, east: vec3f, north: vec3f, rel: vec3f) -> Ground {
  var o: Ground; var u = surface_default(); let dist = length(rel); let lod = mix(1, .55, smoothstep(12.0, 60.0, dist)); let T = normalize(east - geo * dot(geo, east)); let B = normalize(north - geo * dot(geo, north)); let up = vec3f(0, 0, 1);
  u.geo = geo; u.normal = seen(tilt(geo, q.g * lod, T, B), geo, rel / -dist, .4); u.albedo = mix(q.color, vec3f(.60, .62, .60), q.foam); u.rough = mix(.92, .55, q.damp); u.f0 = .034 * mix(.5, 1.2, q.damp); u.coat = q.wet * .9 * (1 - q.foam) + .06 * q.damp * (1 - q.wet); u.coatNormal = normalize(mix(u.normal, geo, .55 + .4 * q.wet)); u.coatRough = mix(.38, .10, q.wet); u.ao = 1; o.s = u;
  let t = F.time * .22; let p = world_fold(rel + V.cam).xy; let a = textureSampleLevel(noiseTex, softRepeat, p * .5 + vec2f(.35, .9) * t, N_WATER, 0); let wn = (a.xy - .5) * .05; o.sheet = q.sheet * (1 - q.foam * .85); o.sheetNormal = normalize(mix(geo, up, .5) - (east * wn.x + north * wn.y)); o.sheetRough = .07; o.sheetF0 = .02; o.lost = q.lost + .012; o.coatLost = q.lost * .4; o.glitter = mix(.22, .62, q.damp) + .38 * q.wet; return o;
}

/** The track: two ruts that the cars before have pressed, wheel marks in them, water in the ford. Masks of the mesh: b.x = how loose it lies, a.x = level of the water over the ground. */
fn sand_road(i: RoadIn) -> Ground {
  let dx3 = dpdx(i.rel); let dy3 = dpdy(i.rel); let wp = world_fold(i.rel + V.cam); let dx = dx3.xy; let dy = dy3.xy; let d = i.p.x; let s = i.s0 + i.p.y; let geo = normalize(mix(normalize(i.normal), vec3f(0, 0, 1), smoothstep(2.75, 3.10, abs(d))));      /* both meshes dive under each other at 3.2 m: that slope must not show */ let end = select(select(2u, 1u, s < A.d.w * .5), 0u, i.hand > 0); let east = world_image_dir(vec3f(1, 0, 0), end); let north = world_image_dir(vec3f(0, 1, 0), end);
  var tyre = vec4f(0); if (i.hand > 0) { tyre = tyre_tracks(vec2f(d, s)); } let dug = sat(tyre.z * 1.3); let fade = 1 - smoothstep(2.3, 3.0, abs(d)); let px = max(length(dx), length(dy));
  let n3 = textureSampleLevel(noiseTex, softRepeat, vec2f(.37, fract(s / 29)), N_ROAD, log2(max(px, 1e-5) * .7 * f32(textureDimensions(noiseTex).x) / 29)).xyz; let x = d - i.a.w; let old = max(cov(abs(abs(x - (n3.x - .5) * .8) - .78), .19, .07, px * px * .1), .7 * cov(abs(abs(x + .5 - (n3.y - .5) * 1.3) - .78), .16, .06, px * px * .1)) * fade; let rolled = max(old * .85, (1 - smoothstep(.10, .60, i.b.x)) * .75 * fade) * (1 - dug * .6);
  var q = sand_at(wp.xy, wp.z - SEA_LEVEL, dx, dy, rolled, dug);
  // the pattern of a tread, as long as one can see it
  let run = (abs(dpdx(s)) + abs(dpdy(s))) / .062; let tread = old * (1 - smoothstep(.18, .5, run)) * (1 - q.wet); let ahead = normalize(vec2f(-i.c.z, i.c.y)); let chev = sin((s + abs(fract((x - .78) / .20) - .5) * .05) / .062 * 2 * PI); q.g += ahead * (chev * .20 * tread); q.color *= 1 - .10 * tread * smoothstep(-.3, .9, chev);
  // water: no drain on a beach, a stream runs in all weathers
  let n = textureSampleLevel(noiseTex, softRepeat, wp.xy / 1.13, N_ROAD, max(log2(px * 700.0), 0)); let w = i.a.x * 1000 + (n.x - .5) * 5 - tyre.x * clamp(.5 * (i.a.x * 1000 + 5), 2.0, 30.0) + tyre.w * 2; let wm = cov(w, -1, 3, in_pixel(w) + 1); let near_water = cov(w, -34, -6, in_pixel(w) + 20); q.color = mix(q.color, SAND_WET * (1 + (n.y - .5) * .3), near_water * .8); q.wet = max(q.wet, near_water * .6); q.damp = max(q.damp, near_water);
  q.color = mix(q.color, mix(SAND_WET * .85, vec3f(.050, .056, .040), smoothstep(10.0, 90.0, w)), wm); q.g *= 1 - wm; let foam = tyre.y * smoothstep(.38, .75, tyre.y * .55 + n.x * .5 + n.z * .25) * wm; q.foam = max(q.foam, foam * .5);
  var o = sand_ground(q, geo, east, north, i.rel); o.s.normal = normalize(o.s.normal - screen_slope(i.rel, geo, -.030 * dug) * (1 - wm));
  if (wm > .001) { let t = F.time * .9; let f = p_flow(wp.xy, t); o.sheet = max(o.sheet, wm * (1 - foam)); o.sheetNormal = normalize(vec3f(-(f.x * east.xy + f.y * north.xy), 1)); o.sheetRough = mix(.05, .10, smoothstep(8.0, 60.0, length(i.rel))); }
  return o;
}
/** Small waves of running water. */
fn p_flow(p: vec2f, t: f32) -> vec2f { let a = textureSampleLevel(noiseTex, softRepeat, p * .55 + vec2f(.30, -.04) * t, N_WATER, 0); let b = textureSampleLevel(noiseTex, softRepeat, p * .91 + vec2f(.21, .10) * t + .37, N_WATER, 0); return (a.xy + b.zw - 1) * .11; }

/** The land beside the track: sand, the grass of the dunes and of the land above, the cliff. m.x = grass, k.x = the bed of the stream. */
fn sand_land(i: LandIn) -> Ground {
  let dx = dpdx(i.xy); let dy = dpdy(i.xy); let wp = vec3f(i.origin + i.xy, i.rel.z + V.cam.z); let geo = normalize(mix(vec3f(0, 0, 1), normalize(i.normal), smoothstep(3.35, 3.9, abs(i.k.w)))); let up = wp.z - SEA_LEVEL; let px = max(length(dx), length(dy)); let east = world_image_dir(vec3f(1, 0, 0), i.end); let north = world_image_dir(vec3f(0, 1, 0), i.end);
  var tyre = vec4f(0); if (i.end == 0u) { tyre = tyre_tracks(vec2f(i.k.w, i.k.z)); } let dug = sat(tyre.z * 1.3); var q = sand_at(wp.xy, up, dx, dy, dug * .5, dug); let bed = i.k.x; q.color = mix(q.color, SAND_WET, bed * .9); q.damp = max(q.damp, bed); q.wet = max(q.wet, bed * .5); q.g *= 1 - .8 * bed; let fine = textureSampleGrad(noiseTex, softRepeat, wp.xy * .1, N_FINE, dx * .1, dy * .1);
  let green = cov(i.m.x + (fine.w - .5) * .8, .34, .62, .64 * in_pixel(fine.w)); var o: Ground; let gf = vec3f(dot(geo, east), dot(geo, north), geo.z); let r = coast_at(wp, gf, px); let rock = r.rock * (1 - r.wet) * step(9.0, abs(i.k.w));
  if (green > .002) { var p: Spot; p.xy = i.xy; p.origin = i.origin; p.dx = dx; p.dy = dy; p.cut = cov(fine.x, .46, .54, .001); let M = scan2(p, T_TURF, 2.0, 1.31); let big = textureSampleLevel(noiseTex, softRepeat, wp.xy / 75, N_COARSE, 0); let dune = 1 - smoothstep(9.0, 15.0, up); var c = mix(M.color, vec3f(1.05, 1.12, .42) * lum(M.color), .80) * mix(vec3f(1.20, 1.08, .92), vec3f(.92, 1.03, .92), smoothstep(.36, .62, big.x)) * downs_lift() * 1.44; c = mix(c, vec3f(.225, .200, .092) * (.7 + .8 * lum(M.color) * 4), dune * .75); q.color = mix(q.color, c, green); q.g = mix(q.g, M.slope, green); q.damp *= 1 - green; q.wet *= 1 - green; q.lost = mix(q.lost, .05, green); }
  q.color = mix(q.color, r.color, rock); q.g *= 1 - rock; q.damp *= 1 - rock; q.wet *= 1 - rock; q.sheet *= 1 - rock; o = sand_ground(q, geo, east, north, i.rel); o.s.normal = normalize(o.s.normal - screen_slope(i.rel, geo, -.030 * dug)); if (rock > 0) { let n = normalize(east * r.normal.x + north * r.normal.y + vec3f(0, 0, r.normal.z)); o.s.normal = normalize(mix(o.s.normal, n, rock)); } return o;
}

/** Mean colours, for the mirror, the cube around the car and far away. */
fn sand_mean(up: f32) -> vec3f { return mix(SAND_DRY, SAND_DAMP, max(1 - smoothstep(.62, 1.55, up), F.wet * .92)) * .95; }
fn sand_far(i: LandIn) -> vec3f {
  let n = normalize(i.normal); let p = i.rel + V.cam; let flat = vec3f(dot(n, world_image_dir(vec3f(1, 0, 0), i.end)), dot(n, world_image_dir(vec3f(0, 1, 0), i.end)), n.z); let r = coast_at(vec3f(i.origin + i.xy, p.z), flat, .25); let rock = r.rock * (1 - r.wet) * step(9.0, abs(i.k.w));
  let c = mix(land_color(i.m, i.k.x, 0), r.color, rock); var e = ground_light(i.k.zw, 1) * mix(1, .5 + .5 * n.z, rock); if (F.sun > 0) { let s = F.sunColor * (F.sun / PI); e += s * (sun_visible_vertex(i.rel) * max(dot(n, F.sunDir), 0) + .30 * rock * (.5 - .5 * n.z)); } return c * e;
}
fn sand_simple(i: RoadIn) -> vec3f { let n = normalize(i.normal); let p = world_fold(i.rel + V.cam); var e = ground_light(vec2f(i.p.y + i.s0, i.p.x), 1); if (F.sun > 0) { e += F.sunColor * (F.sun * sun_visible_vertex(p - V.cam) * max(dot(n, F.sunDir), 0) / PI); } return sand_mean(p.z - SEA_LEVEL) * e; }
