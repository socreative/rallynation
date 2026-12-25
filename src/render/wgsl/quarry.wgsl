// A limestone quarry above the sea (quarry() in ambient.wgsl): white gravel on the road (gravel.wgsl), the floor of the pit that it runs out into, cut walls in beds and blocks, the pool. Road and land take the floor from one function of the place in the world, as on the beach (sand.wgsl).

const LIME = vec3f(1.0, .945, .815);                                         // the tint of everything here, white dust with a little cream in it
/** Brown gravel becomes white one: as light or dark as it was against its neighbours. */
fn chalky(c: vec3f) -> vec3f { return LIME * min(pow(max(lum(c), 0.0), .72) * 1.42, .74); }

/** The floor of the quarry at a place in the world: white dust and small stones pressed firm by lorries, broken stone where nobody drives, darker where it stays damp. */
struct Floor { color: vec3f, g: vec2f, rough: f32, lost: f32, damp: f32 }
fn quarry_floor(p: vec2f, dx: vec2f, dy: vec2f, rubble: f32, dug: f32, bed: f32) -> Floor {
  var o: Floor; let px = max(max(length(dx), length(dy)), 1e-5); let lv = log2(px * .7 * f32(textureDimensions(noiseTex).x)); let big = textureSampleLevel(noiseTex, softRepeat, p / 75, N_COARSE, 0); let n7 = textureSampleLevel(noiseTex, softRepeat, p / 7.3 + vec2f(.13, .41), N_ROAD, lv - 2.87); let n1 = textureSampleGrad(noiseTex, softRepeat, p / 1.13 + vec2f(.57, .29), N_ROAD, dx / 1.13, dy / 1.13);
  let R = mat2x2f(-.323, .946, -.946, -.323); let a = textureSampleGrad(tileColor, sharpRepeat, p / 1.9, T_MUD, dx / 1.9, dy / 1.9).rgb; let q = R * p / 2.7 + .37; let b = textureSampleGrad(tileColor, sharpRepeat, q, T_MUD, R * dx / 2.7, R * dy / 2.7).rgb; let cut = smoothstep(.44, .56, n7.w + (n1.x - .5) * .25);
  let ga = slope_of(textureSampleGrad(tileShape, sharpRepeat, p / 1.9, T_MUD, dx / 1.9, dy / 1.9).xy); let gb = transpose(R) * slope_of(textureSampleGrad(tileShape, sharpRepeat, q, T_MUD, R * dx / 2.7, R * dy / 2.7).xy); let s = lum(mix(a, b, cut)) / .062;
  let firm = (1 - rubble) * smoothstep(.36, .60, n7.y + (big.y - .5) * .7); let base = mix(.445, .505, big.x) * mix(1, 1.07, firm); let mip = max(log2(sqrt(max(abs(dx.x * dy.y - dx.y * dy.x), 1e-12)) * 1024), 0);
  var c = LIME * base * mix(1, pow(clamp(s, .2, 3.0), .55), mix(.62, .34, firm)); c *= 1 + (n7.x - .5) * .22 + (n1.z - .5) * .10; c = mix(c, c * vec3f(1.05, .95, .80), .75 * smoothstep(.52, .74, big.z + (n7.z - .5) * .2)); c *= mix(1, .74, smoothstep(.56, .74, big.w + (n7.y - .5) * .3) * (1 - .5 * firm));
  let k = loose(T_GRAVEL, p * .62 + vec2f(.21, .37), dx * .62, dy * .62, .03 + .10 * (1 - firm) * smoothstep(.40, .70, n7.x) + .30 * rubble, .54, .0977, vec3f(.212, .193, .168), mip - .7); c = mix(c, chalky(k.color) * 1.12, k.cover); var g = mix(mix(ga, gb, cut) * mix(.85, .40, firm), k.slope * 1.1, k.cover);
  o.damp = max(max(F.wet * .92, bed), .55 * dug); c = mix(c, pow(c, vec3f(1.12)) * .58, o.damp); c = mix(c, c * vec3f(.80, .77, .70), dug * .6); o.color = c; o.g = g; o.rough = mix(.92, .62, o.damp); o.lost = .030 + .20 * k.lost * k.cover; return o;
}

/** The land beside the road: turf of the plateau, floor, banks of loose stone, walls. m.x = grass, k.x = the shore of the pool. */
fn quarry_land(i: LandIn) -> Ground {
  let dx = dpdx(i.xy); let dy = dpdy(i.xy); let wp = vec3f(i.origin + i.xy, i.rel.z + V.cam.z); let geo = normalize(mix(vec3f(0, 0, 1), normalize(i.normal), smoothstep(3.35, 3.9, abs(i.k.w)))); let px = max(length(dx), length(dy)); let dist = length(i.rel); let east = world_image_dir(vec3f(1, 0, 0), i.end); let north = world_image_dir(vec3f(0, 1, 0), i.end);
  var tyre = vec4f(0); if (i.end == 0u) { tyre = tyre_tracks(vec2f(i.k.w, i.k.z)); } let dug = sat(tyre.z * 1.3); let gf = vec3f(dot(geo, east), dot(geo, north), geo.z); let steep = 1 - geo.z; let fine = textureSampleGrad(noiseTex, softRepeat, wp.xy * .1, N_FINE, dx * .1, dy * .1);
  let q = quarry_floor(wp.xy, dx, dy, smoothstep(.02, .16, steep), dug, i.k.x); var c = q.color; var g = q.g; var lost = q.lost; var damp = q.damp; let green = cov(i.m.x + (fine.w - .5) * .8, .34, .62, .64 * in_pixel(fine.w)) * (1 - smoothstep(.08, .22, steep));
  if (green > .002) { var p: Spot; p.xy = i.xy; p.origin = i.origin; p.dx = dx; p.dy = dy; p.cut = cov(fine.x, .46, .54, .001); let M = scan2(p, T_TURF, 2.0, 1.31); let big = textureSampleLevel(noiseTex, softRepeat, wp.xy / 75, N_COARSE, 0); c = mix(c, mix(M.color, vec3f(1.05, 1.12, .42) * lum(M.color), .80) * mix(vec3f(1.20, 1.08, .92), vec3f(.92, 1.03, .92), smoothstep(.36, .62, big.x)) * downs_lift() * 1.44, green); g = mix(g, M.slope, green); damp *= 1 - green; lost = mix(lost, .05, green); }
  let soil = smoothstep(33.0, 34.6, wp.z + fine.x - .5) * smoothstep(7.5, 10.0, abs(i.k.w)) * (1 - green); c = mix(c, vec3f(.300, .245, .160) * (.72 + .56 * fine.w), .85 * soil);        // under the turf, where the edge breaks off
  let r = coast_at(wp, gf, max(px, 1e-4)); let rock = max(smoothstep(.30, .46, steep + .10 * (fine.w - .5)), r.rock * step(wp.z, SEA_LEVEL + 5)) * step(4.6, abs(i.k.w)); let lod = mix(1, .55, smoothstep(12.0, 60.0, dist)); let T = normalize(east - geo * dot(geo, east)); let B = normalize(north - geo * dot(geo, north));
  // points on the edge of a ledge have normals that lean all ways: on a wall that looks away from the sun single triangles would catch it. Such a wall counts as upright
  let turned = smoothstep(.30, .02, dot(normalize(geo.xy + 1e-5), normalize(F.sunDir.xy + 1e-5))) * smoothstep(.25, .33, steep) * step(4.6, abs(i.k.w)); let wall = normalize(mix(geo, normalize(vec3f(geo.xy, .04 * length(geo.xy) + 1e-4)), turned)); var n = normalize(tilt(geo, g * lod, T, B) - geo + wall); if (rock > 0) { c = mix(c, r.color * mix(1, .55, F.wet), rock); damp *= 1 - .6 * rock; lost *= 1 - rock; n = normalize(mix(n, normalize(east * r.normal.x + north * r.normal.y + vec3f(0, 0, r.normal.z)) - geo + wall, rock)); }
  var o: Ground; var u = surface_default(); u.geo = wall; u.normal = seen(normalize(n - screen_slope(i.rel, geo, -.030 * dug)), wall, i.rel / -dist, .4); u.albedo = c; u.rough = mix(.92, .60, damp); u.f0 = .034 * mix(.5, 1.1, damp); u.coat = .28 * damp; u.coatNormal = normalize(mix(u.normal, geo, .55)); u.coatRough = .34; u.ao = 1; o.s = u; o.sheet = 0; o.sheetNormal = vec3f(0, 0, 1); o.sheetRough = .1; o.sheetF0 = .02; o.lost = lost; o.coatLost = lost * .4; o.glitter = .5; return o;
}

/** The pool: rain and spring water over white mud. */
fn pool_color(depth: f32) -> vec3f { let k = smoothstep(.10, 1.5, depth); return mix(mix(vec3f(.360, .380, .300), vec3f(.150, .430, .365), smoothstep(.0, .40, depth)), vec3f(.028, .270, .275), k); }

/** Mean colours, for the mirror, the cube around the car and far away. */
fn quarry_far(i: LandIn) -> vec3f {
  let n = normalize(i.normal); let p = i.rel + V.cam; let flat = vec3f(dot(n, world_image_dir(vec3f(1, 0, 0), i.end)), dot(n, world_image_dir(vec3f(0, 1, 0), i.end)), n.z); let r = coast_at(vec3f(i.origin + i.xy, p.z), flat, .25); let rock = smoothstep(.30, .46, 1 - n.z) * step(4.6, abs(i.k.w));
  let c = mix(mix(LIME * .46 * mix(1, .56, F.wet), vec3f(.150, .152, .060) * downs_lift(), smoothstep(.3, .7, i.m.x)), r.color, rock); var e = ground_light(i.k.zw, 1) * mix(1, .5 + .5 * n.z, rock); if (F.sun > 0) { let s = F.sunColor * (F.sun / PI); e += s * (sun_visible_vertex(i.rel) * max(dot(n, F.sunDir), 0) + .34 * rock * (.5 - .5 * n.z)); } return c * e;
}
