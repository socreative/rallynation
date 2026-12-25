// Gravel road of the summer wood (gravel() in ambient.wgsl): sand and dust pressed firm around small stones, two tracks that the wheels have swept, loose stones between them and along both edges, water in the potholes on a wet day.
// The same idea as in road.wgsl, whose helpers it uses: heights in millimetres decide. Here the fine sand is the level that drowns the stones one by one, high in the swept tracks and low where the gravel lies loose. The masks of the mesh mean: dirt = how loose the gravel lies (0 swept firm .. 1).

/** The same loose things a second time, turned and `size` times as large. */
fn loose_more(p: vec2f, s0: f32, dx: vec2f, dy: vec2f, size: f32, density: f32, mean: vec3f, mip: f32) -> Loose {
  let k = 1 / size; let R = vec2f(-.32328957, .94630009) * k; let M = mat2x2f(R.x, R.y, -R.y, R.x); var o = loose(T_GRAVEL, M * p + fract(M * vec2f(0, s0) + vec2f(.61, .17)), M * dx, M * dy, density, .54, .0977, mean, mip - log2(size));
  o.slope = vec2f(R.x * o.slope.x + R.y * o.slope.y, -R.y * o.slope.x + R.x * o.slope.y) * size; return o;
}

fn gravel_ground(i: RoadIn) -> Ground {
  let near = 1 - REF; let p = i.p; let d = p.x; let s0 = i.s0; let dx = dpdx(p) * near; let dy = dpdy(p) * near; let wx = dpdx(i.rel).xy * near; let wy = dpdy(i.rel).xy * near; let foot = max(vec2f(length(vec2f(dx.x, dy.x)), length(vec2f(dx.y, dy.y))), vec2f(1e-6)); let lg = log2(foot); let dist = length(i.rel); let e2 = foot.x * foot.x * .0833;
  let geo = normalize(i.normal); let T = normalize(vec3f(i.c.yz, 0) - geo * dot(vec3f(i.c.yz, 0), geo)); let B = cross(geo, T) * i.hand; let over = i.a.y; let wide = in_pixel(over);

  // --- noises as on tarmac: four at 7.3 m, four at 1.13 m, one along the road only, long waves
  let size = max(max(foot.x, foot.y), 1e-5) * .7 * f32(textureDimensions(noiseTex).x); let n1 = textureSampleLevel(noiseTex, softRepeat, p / 7.3 + vec2f(.13, fract(s0 / 7.3 + .41)), N_ROAD, log2(size / 7.3)); let n2 = textureSampleGrad(noiseTex, softRepeat, p / 1.13 + vec2f(.57, fract(s0 / 1.13 + .29)), N_ROAD, dx / 1.13, dy / 1.13);
  let n3 = textureSampleLevel(noiseTex, softRepeat, vec2f(.37, fract(s0 / 29 + p.y / 29)), N_ROAD, log2(size / 29)).xyz; let wv = textureSampleLevel(noiseTex, softRepeat, p / 11.3 + vec2f(.31, fract(s0 / 11.3 + .77)), N_WAVE, log2(size / 11.3)); let big = textureSampleLevel(noiseTex, softRepeat, vec2f(d / 19, p.y / 47 + fract(s0 / 47)), N_COARSE, 0);
  let v2 = VU * (1 - keep(lg, vec4f(1.03, 1.09, .92, .84), vec4f(-3.16, -3.06, -6.67, -4.49), vec4f(-2.84, -2.99, -6.67, -2.21))) * near;
  var tyre = vec4f(0); if (i.hand > 0) { tyre = tyre_tracks(vec2f(d, s0 + p.y)); } let dug = sat(tyre.z * 1.3);

  // --- how loose it lies: the mask of the mesh with ragged borders; thin lines where single wheels ran, and what the car has just torn open
  let line = cov(abs(d - i.a.w - (n3.x - .5) * 1.5), .11, .02, e2) * .5 + cov(abs(d - i.a.w + 1.45 - (n3.y - .5) * 1.1), .10, .02, e2) * .4; let berm = cov(abs(abs(d - i.a.w) - 1.32 - (n3.z - .5) * .3), .30, .02, e2) * .35;
  let raw = i.b.x + (n1.y - .5) * .35 + (n2.x - .5) * .38 + berm - line * .55; let free = cov(raw, .18, .92, .144 * v2.x) * (1 - .75 * dug); let firm = 1 - free;

  // --- small stones, pressed into the sand
  let k = 1 / 2.1; let R = vec2f(.93232729, .36161543); let au = vec2f(R.x * d - R.y * p.y, R.y * d + R.x * p.y) * k + fract(vec2f(-R.y, R.x) * (s0 * k)); let ax = vec2f(R.x * dx.x - R.y * dx.y, R.y * dx.x + R.x * dx.y) * k; let ay = vec2f(R.x * dy.x - R.y * dy.y, R.y * dy.x + R.x * dy.y) * k;
  let cs = textureSampleGrad(aggColor, sharpRepeat, au, ax, ay).rgb; let an = textureSampleGrad(aggShape, sharpRepeat, au, ax, ay); let hs = an.w * 4 - 3; let gs = slope_of(an.xy); let g = vec2f(R.x * gs.x + R.y * gs.y, -R.y * gs.x + R.x * gs.y); let ka = keep(lg + log2(k * 1.5), vec4f(1.52, 1.52, 1.22, 1.37), vec4f(-8.97, -7.68, -7.22, -7.28), vec4f(-7.68, -8.97, -7.22, -7.29)); let vh = .3015 * (1 - ka.w) * near;
  let stone = mix(vec3f(lum(cs)), cs, 1.15) * mix(vec3f(2.35, 2.15, 1.95), vec3f(3.15, 2.95, 2.70), an.z); let sand = mix(vec3f(.190, .158, .121), vec3f(.262, .226, .180), n2.z * .5 + n2.x * .5);
  let level = mix(-1.9, -.12, firm) + (n2.y - .5) * 1.5 + (n2.z - .5) * .7 + (n1.x - .5) * .8 - .5 * dug; let bare = cov(hs - level, -.12, .30, vh + 2.25 * v2.y + .49 * v2.z); var col = mix(sand, stone, bare); var h = soft_max(hs, level, vh + .4 * v2.y);

  // --- loose stones of two sizes: hardly any in the tracks, a carpet along the edges
  let mip = max(log2(sqrt(max(abs(dx.x * dy.y - dx.y * dy.x), 1e-12)) * 1024), 0); let pebble = vec3f(.212, .193, .168);
  let gv = loose(T_GRAVEL, p * .8 + vec2f(.21, fract(s0 * .8 + .37)), dx * .8, dy * .8, .012 + free * free * .56 + dug * .05, .54, .0977, pebble, mip - .32); let cg = loose_more(p, s0, dx, dy, 2.2, .004 + free * free * free * .30, pebble, mip);
  let gm = gv.cover; let cm = cg.cover; col = mix(mix(col, gv.color * 1.25, gm), cg.color * 1.20, cm); let top = h + gm * gv.height * 9 + cm * cg.height * 18;

  // --- needles that have blown onto it, near the edges
  let nd = i.b.z * cov(n1.w + (n2.w - .5) * .35, .56, .86, .1225 * v2.w) * .8; let lv = loose(T_NEEDLES, p * 1.25 + vec2f(.43, fract(s0 * 1.25 + .11)), dx * 1.25, dy * 1.25, nd, 1.30, .0499, vec3f(.116, .070, .032), mip + .32); let lm = lv.cover; col = mix(col, lv.color, lm);

  // --- dust makes everything alike; browner and darker patches where it was damp for longer, the swept tracks a little darker than what lies loose
  col = mix(col, vec3f(.236, .202, .160), .22 + .12 * firm); col *= mix(vec3f(1.10, 1.08, 1.05), vec3f(.80, .77, .72), cov(big.x * .65 + n1.z * .35 + (n2.y - .5) * .14, .40, .66, .02 * v2.y)) * mix(1.06, .82, firm) * mix(1, .92, line) * vec3f(.80, .735, .655); col = mix(col, saturate_color(col, 1.12) * vec3f(.64, .61, .57), dug * .8); if (quarry()) { col = chalky(col); }

  // --- water: only in the potholes and only on a wet day; what is damp is darker and browner
  let drain = (1 - F.wet) * 60; let wc = max(i.a.x * 1000, i.a.x * 360) - drain; var w = wc + (n2.x - .5) * 2.4 + (n2.z - .5) + (wv.z - .5) * 1.7; w -= tyre.x * clamp(.5 * (w + 5), 2.0, 14.0) - tyre.w * 1.4; let dep = w - top; let vd = vh + 5.76 * v2.x + v2.z + in_pixel(wc); let wm = cov(dep, -.10, .30, vd); let full = cov(dep, .9, 1.6, vd);
  let damp = max(F.wet * mix(.93, .74, max(gm, cm)), cov(max(w, wc), -9, -4, 9 * v2.x)); col = mix(col, pow(saturate_color(col, 1.22), vec3f(1.12)) * select(.46, .56, quarry()), damp); let murk = select(vec3f(.070, .054, .038), vec3f(.300, .285, .235), quarry()); col = mix(col, mix(col, murk, .45 + smoothstep(.5, 14.0, dep) * .45), wm);

  // --- relief. What a pixel cannot show becomes roughness; far away the stones stand less against the light
  let lod = mix(1, .55, smoothstep(9.0, 45.0, dist)); let ws = (wv.xy * .16 - .08) * .8; let slost = .1419 * (1 - .5 * (ka.x + ka.y)) * near; var sl = mix(mix(mix(g * (.30 + .55 * bare), gv.slope * 1.1, gm), cg.slope, cm), lv.slope * .8, lm); let vs = mix(mix(slost * sq(.30 + .55 * bare), .24 * gv.lost, gm), .24 * cg.lost, cm); sl = sl * lod + ws; let shown = vs * lod * lod; let up = vec3f(0, 0, 1); let dry = 1 - wm; let things = max(gm, cm);
  var o: Ground; var u = surface_default(); u.geo = geo; u.normal = normalize(mix(seen(tilt(geo, sl, T, B), geo, i.rel / -dist, max(things, .6)), up, wm)); u.coatNormal = normalize(mix(tilt(geo, sl * .7, T, B), up, wm)); u.albedo = col; u.rough = wider(mix(.88, .56, damp), sq(1 - lod) * .1); u.f0 = .034 * 2 * mix(.20, .34, damp); u.coat = damp * mix(.36, .22, things) * dry; u.coatRough = .30; u.ao = (1 - .5 * min(shown, .5)) * mix(1, .90, things * (1 - gv.height)); o.lost = shown; o.coatLost = shown * .5;
  var wn = vec2f(0); var wz = 0.0; if (full > .001 || wm > .001) { let t = F.time * .22; let q = p * .5 + vec2f(0, fract(s0 * .5)); let a = textureSampleGrad(noiseTex, softRepeat, q + vec2f(.35, .9) * t * .5, N_WATER, dx * .5, dy * .5); let b = textureSampleGrad(noiseTex, softRepeat, q + vec2f(-.31, .22) * t * .5 + .37, N_WATER, dx * .5, dy * .5); wn = (a.xy + b.zw - 1) * .7071 * .034; let fade = 1 - smoothstep(5.0, 12.0, dist); if (fade > 0 && F.rain > 0) { let r = rain_rings(vec2f(d, p.y + (s0 - 64 * floor(s0 / 64))), dx, dy, F.time, F.rain); wn += r.xy * fade; wz = r.z * fade * fade; } }
  o.sheet = wm; o.sheetNormal = tilt(up, wn * sat(full), T, B); o.sheetRough = sqrt(sqrt(sq(sq(mix(.05, mix(.012, .045, smoothstep(8.0, 60.0, dist)), full))) + wz * full)); o.sheetF0 = mix(.035, .02, full); let foam = tyre.y * smoothstep(.38, .75, tyre.y * .55 + n2.x * .5 + n2.z * .25) * wm; u.albedo = mix(u.albedo, vec3f(.36, .34, .31), foam * .55); o.sheet *= 1 - foam * .75; o.sheetRough = mix(o.sheetRough, .22, sat(tyre.x * 1.2) * .8);

  // --- beyond the edge: sand and stones that run out into the grass, over half a metre and raggedly
  let off = cov(over + (n1.y - .5) * .34 + (n2.x - .5) * .24 + (n2.z - .5) * .10, .02, .20, .0576 * v2.x + .01 * v2.z + wide);
  if (off > .001 && quarry()) {
    let wp = world_fold(i.rel + V.cam).xy; let q = quarry_floor(wp, wx, wy, 0, dug, 0); let end = select(select(2u, 1u, s0 + p.y < A.d.w * .5), 0u, i.hand > 0); let ex = world_image_dir(vec3f(1, 0, 0), end); let ny = world_image_dir(vec3f(0, 1, 0), end); let flat = normalize(mix(geo, up, smoothstep(2.75, 3.10, abs(d)))); let E = normalize(ex - flat * dot(flat, ex)); let N = normalize(ny - flat * dot(flat, ny));      // both meshes dive under each other at 3.2 m
    u.geo = normalize(mix(geo, flat, off)); u.albedo = mix(u.albedo, q.color, off); u.normal = normalize(mix(u.normal, seen(tilt(flat, q.g * lod, E, N), flat, i.rel / -dist, .4), off)); u.rough = mix(u.rough, q.rough, off); u.coat = mix(u.coat, .28 * q.damp, off); o.sheet *= 1 - off; o.lost = mix(o.lost, q.lost, off);
  } else if (off > .001) {
    let c = textureSampleGrad(tileColor, sharpRepeat, p / 1.3 + vec2f(0, fract(s0 / 1.3)), T_MUD, dx / 1.3, dy / 1.3).rgb; let m = slope_of(textureSampleGrad(tileShape, sharpRepeat, p / 1.3 + vec2f(0, fract(s0 / 1.3)), T_MUD, dx / 1.3, dy / 1.3).xy);
    var sc = mix(saturate_color(c, .75) * 1.7, vec3f(.150, .118, .080), .35); sc = mix(sc, gv.color, gm * .8); sc = mix(sc, vec3f(.050, .062, .020) * (.8 + .6 * n2.y), cov(i.b.w + (n2.y - .5) * .7 + (n2.z - .5) * .35, .52, .66, .49 * v2.y + .1225 * v2.z) * .85); sc = mix(sc, pow(saturate_color(sc, 1.15), vec3f(1.08)) * .55, F.wet);
    u.albedo = mix(u.albedo, sc, off); u.normal = normalize(mix(u.normal, seen(tilt(geo, m * .8 * lod, T, B), geo, i.rel / -dist, 1), off)); u.rough = mix(u.rough, .85, off); u.coat *= 1 - off; o.sheet *= 1 - off; o.lost = mix(o.lost, .036, off);
  }
  o.s = u; o.glitter = mix(.55, 1, damp); return o;
}

/** Mean colour of the gravel, for the mirror and the cube around the car. */
fn gravel_simple(i: RoadIn) -> vec3f {
  let sd = vec2f(i.p.y + i.s0, i.p.x); let c = mix(vec3f(.157, .123, .087), vec3f(.130, .102, .066), smoothstep(.02, .20, i.a.y)) * mix(1, .46, F.wet) * select(vec3f(1), vec3f(3.0, 3.6, 4.4), quarry()); let n = normalize(i.normal); var e = ground_light(sd, 1);
  if (F.sun > 0) { e += F.sunColor * (F.sun * sun_visible_vertex(world_fold(i.rel + V.cam) - V.cam) * max(dot(n, F.sunDir), 0) / PI); } return c * e;
}
