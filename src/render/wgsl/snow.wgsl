// Winter (frost() in ambient.wgsl): packed snow with two polished tracks on the road (road.wgsl), the banks of the plough and lying snow beside it (land.wgsl), the ice on the fjord and the white mountains (hills.wgsl), snow on whatever looks up. Comes after fell.wgsl.

const PACKED = vec3f(.590, .606, .632); const ICE = vec3f(.250, .305, .355);

/** Snow that lies. g = slope towards east and north, fine = what a pixel does not show of it, tone = lighter and darker places */
struct Snow { g: vec2f, tone: f32, lost: f32, n: vec4f }
/** p = place in the world. rough = 0 flat as the wind leaves it … 1 lumps and grains */
fn snow_at(p: vec2f, dx: vec2f, dy: vec2f, px: f32, rough: f32) -> Snow {
  var o: Snow; let q = mat2x2f(.8, .6, -.6, .8) * p; let n1 = textureSampleGrad(noiseTex, softRepeat, q / 1.9 + vec2f(.57, .29), N_ROAD, dx / 1.9, dy / 1.9); o.n = n1;
  // the wind has combed it: long low waves across its way, sharper on one side
  let w = vec2f(dot(p, vec2f(.88, .47)), dot(p, vec2f(-.47, .88))); let k = vec2f(.052, .017); let l = textureSampleLevel(noiseTex, softRepeat, w * k * 2, N_WATER, max(log2(px * .1 * f32(textureDimensions(noiseTex).x)), 0)).xy - .5; o.g = vec2f(.88, .47) * (l.x * .34) + vec2f(-.47, .88) * (l.y * .12);
  let f = textureSampleGrad(noiseTex, softRepeat, p * .61, N_WATER, dx * .61, dy * .61); o.g += (f.xy - .5) * mix(.16, .62, rough) + (f.zw - .5) * mix(.10, .34, rough);
  let near = 1 - smoothstep(.004, .020, px); if (near > 0) { let g = textureSampleGrad(noiseTex, softRepeat, q / .21, N_ROAD, dx / .21, dy / .21); o.g += (g.xy - .5) * (near * mix(.20, .46, rough)); o.tone = near * (g.z - .5) * .10; }
  o.tone += (n1.x - .5) * .07 + l.x * .06; o.lost = mix(.004, .030, rough) * (1 - near); return o;
}

/** The ground as a surface: soft light, hardly any gloss but on ice, and in the sun a few crystals that flash. */
fn snow_ground(c: vec3f, g: vec2f, ice: f32, lost: f32, geo: vec3f, east: vec3f, north: vec3f, rel: vec3f, p: vec2f, px: f32) -> Ground {
  var o: Ground; var u = surface_default(); let dist = length(rel); let lod = mix(1, .5, smoothstep(12.0, 70.0, dist)); let T = normalize(east - geo * dot(geo, east)); let B = normalize(north - geo * dot(geo, north));
  u.geo = geo; u.normal = tilt(geo, g * lod, T, B); u.albedo = c; u.rough = mix(.82, .50, ice); u.f0 = .034 * .7; u.coat = ice * .75; u.coatNormal = normalize(mix(u.normal, geo, .5)); u.coatRough = .26; u.ao = 1;
  let near = 1 - smoothstep(.003, .011, px); if (near > 0 && F.sun > 0) { let i = vec2u(vec2i(floor(p / .017)) + 65536); let h = hash1(i.x * 7919u + i.y * 104729u); let look = hash1(i.x * 31u + i.y * 17u + u32(dist * 9)); u.albedo *= 1 + 2.2 * near * (1 - ice) * step(.986, h) * step(.55, look); }
  o.s = u; o.sheet = 0; o.sheetNormal = vec3f(0, 0, 1); o.lost = lost + .010; o.coatLost = .004; o.glitter = mix(.30, .70, ice); return o;
}

/** On a day without sun new snow lies on everything (weatherAt in src/game/stage.ts): the polished tracks are only half to be seen. */
/** The road. Masks of the mesh: b.x = how loose the snow lies, a.z < 0 = under the rock of the tunnel, where the road shows. */
fn fresh_snow() -> f32 { return 1 - sat(F.sun); }
fn snow_road(i: RoadIn) -> Ground {
  let dx3 = dpdx(i.rel); let dy3 = dpdy(i.rel); let wp = world_fold(i.rel + V.cam); let dx = dx3.xy; let dy = dy3.xy; let px = max(length(dx), length(dy)); let d = i.p.x; let s = i.s0 + i.p.y; let geo = normalize(mix(normalize(i.normal), vec3f(0, 0, 1), smoothstep(2.2, 2.6, abs(d)))); let end = select(select(2u, 1u, s < A.d.w * .5), 0u, i.hand > 0); let east = world_image_dir(vec3f(1, 0, 0), end); let north = world_image_dir(vec3f(0, 1, 0), end);
  var tyre = vec4f(0); if (i.hand > 0) { tyre = tyre_tracks(vec2f(d, s)); } let dug = sat(tyre.z * 1.4); let loose = i.b.x; let q = snow_at(wp.xy, dx, dy, px, .35 + .65 * loose);
  // what many wheels have done: streaks along the road, polished where most of them went, and the marks of single tyres in what is loose
  let ax = (abs(dpdx(s)) + abs(dpdy(s))); let along = textureSampleLevel(noiseTex, softRepeat, vec2f(d / 2.3 + .11 * q.n.y, s / 41), N_ROAD, max(log2(max(ax / 41, (abs(dpdx(d)) + abs(dpdy(d))) / 2.3) * .7 * f32(textureDimensions(noiseTex).x)), 0)); let slow = textureSampleLevel(noiseTex, softRepeat, vec2f(.37, fract(s / 47)), N_ROAD, 2).xyz;
  let firm = 1 - loose; var ice = cov(firm + (along.x - .5) * .75 + (q.n.y - .5) * .40 + (slow.z - .5) * .5, .60, .95, .02); let fresh = fresh_snow() * smoothstep(-.3, .5, i.a.z); ice *= (1 - .85 * dug) * (1 - .72 * fresh);
  let x = d - i.a.w; let mark = max(cov(abs(abs(x - (slow.x - .5) * 1.1) - .78), .13, .08, px * px * .1), .8 * cov(abs(abs(x + .6 - (slow.y - .5) * 1.7) - .78), .12, .07, px * px * .1)) * (1 - ice) * (1 - smoothstep(2.2, 2.7, abs(d)));
  var c = mix(mix(PACKED, SNOW, .25 + .75 * smoothstep(.25, .85, loose + (along.y - .5) * .5)), ICE, ice * .72); c *= 1 + q.tone + (along.z - .5) * .13 * firm; c *= 1 - .09 * mark; c = mix(c, SNOW * (1 + q.tone), fresh * .45); var g = q.g * (1 - .75 * ice);
  // grit and earth that cars and plough have brought along
  let dirt = cov(q.n.z * .6 + along.w * .5, .60, .82, .01); c = mix(c, vec3f(.215, .190, .160), dirt * mix(.10, .28, firm) * (1 - .8 * fresh));
  let run = ax / .066; let tread = max(mark, dug * .6) * (1 - smoothstep(.18, .5, run)); let ahead = normalize(vec2f(-i.c.z, i.c.y)); let chev = sin((s + abs(fract((x - .78) / .22) - .5) * .06) / .066 * 2 * PI); g += ahead * (chev * .22 * tread); c *= 1 - .08 * tread * smoothstep(-.3, .9, chev); c = mix(c, PACKED * .86, dug * .55);
  // under the rock: old tarmac with ice on it, snow only where wheels and wind have carried it in
  let bare = cov(i.a.z + (q.n.x - .5) * 2.2 + (along.x - .5) * 1.8, .4, -.8, .05); c = mix(c, vec3f(.062, .062, .064) * (.8 + .5 * q.n.y), bare * (1 - .45 * smoothstep(.45, .8, along.y + .3 * loose))); g *= 1 - .5 * bare; ice = mix(ice, .55, bare);
  var o = snow_ground(c, g, ice, q.lost, geo, east, north, i.rel, wp.xy, px); o.s.normal = normalize(o.s.normal - screen_slope(i.rel, geo, -.035 * dug)); return o;
}

/** The land beside the road. m.x = covered, m.y = the bank of the plough. */
fn snow_land(i: LandIn) -> Ground {
  let dx = dpdx(i.xy); let dy = dpdy(i.xy); let wp = vec3f(i.origin + i.xy, i.rel.z + V.cam.z); let ad = abs(i.k.w); let raw = normalize(i.normal); let geo = normalize(mix(vec3f(0, 0, 1), raw, smoothstep(2.60, 2.95, ad))); let px = max(length(dx), length(dy)); let east = world_image_dir(vec3f(1, 0, 0), i.end); let north = world_image_dir(vec3f(0, 1, 0), i.end);
  var tyre = vec4f(0); if (i.end == 0u) { tyre = tyre_tracks(vec2f(i.k.w, i.k.z)); } let dug = sat(tyre.z * 1.4); let bank = i.m.y; let q = snow_at(wp.xy, dx, dy, px, max(.22 + .78 * bank, dug)); var c = SNOW * (1 + q.tone); var g = q.g;
  // the bank: cut in layers on the side of the road, lumps with grit in them on top
  if (bank > .02) { let cutf = bank * smoothstep(.10, .34, 1 - geo.z); let h = wp.z * 9 + q.n.y * 2.5; let line = .5 + .5 * sin(h * 2 * PI); let see = 1 - smoothstep(.02, .07, px); c *= 1 - cutf * see * (.10 * line); c = mix(c, vec3f(.300, .275, .245), bank * smoothstep(.56, .80, q.n.z * .7 + q.n.w * .35) * .30 * (1 - smoothstep(4.2, 5.2, ad))); c = mix(c, PACKED, cutf * .30); }
  c = mix(c, PACKED * .92, dug * .5);
  let gf = vec3f(dot(geo, east), dot(geo, north), geo.z); let bare = cov(i.m.z + (q.n.x - .5) * .5, .35, .65, .01); var rock = 0.0; var rn = geo;
  if (ad > 4.9) { let r = winter_rock(wp, gf, px); rock = r.rock * smoothstep(4.9, 5.8, ad); c = mix(c, r.color, rock); g *= 1 - rock; rn = normalize(east * r.normal.x + north * r.normal.y + vec3f(0, 0, r.normal.z)); }
  if (bare > .002) { let t = textureSampleGrad(tileColor, sharpRepeat, wp.xy / 1.3, T_MUD, dx / 1.3, dy / 1.3).rgb; c = mix(c, mix(vec3f(lum(t)) * 1.1, vec3f(.070, .068, .066), .4), bare); }
  var o = snow_ground(c, g, 0, q.lost, geo, east, north, i.rel, wp.xy, select(px, 1.0, rock + bare > .4)); o.s.normal = normalize(o.s.normal - screen_slope(i.rel, geo, -.075 * dug)); if (rock > 0) { o.s.normal = normalize(mix(o.s.normal, rn, rock)); } return o;
}

/** Mean colours, for the mirror, the cube around the car and far away. */
fn snow_far(i: LandIn) -> vec3f { let n = normalize(i.normal); return mix(SNOW, vec3f(.150, .150, .155), smoothstep(.36, .50, 1 - n.z) * step(4.9, abs(i.k.w))) * mix(1, .12, i.m.z) * ground_light(i.k.zw, 1); }
fn snow_simple(i: RoadIn) -> vec3f { let sd = vec2f(i.p.y + i.s0, i.p.x); let c = mix(mix(ICE, PACKED, .55), SNOW, smoothstep(.2, .8, i.b.x)) * mix(1, .16, smoothstep(.4, -.8, i.a.z)); var e = ground_light(sd, 1); if (F.sun > 0) { e += F.sunColor * (F.sun * sun_visible_vertex(world_fold(i.rel + V.cam) - V.cam) * max(dot(normalize(i.normal), F.sunDir), 0) / PI); } return c * e; }
