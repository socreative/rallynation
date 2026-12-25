// Chalk downs above the sea (downs() in ambient.wgsl): what the sea has cut open. Used by the land beside the road (land.wgsl) and by the country behind it (hills.wgsl), so that a cliff looks the same on both.

const SEA_LEVEL = -6.0;                                                      // as in pipeline/dorset/relief.py
fn lump(p: vec3f) -> f32 {                                                   // 0..1, one lump per metre
  let i = floor(p); let f = p - i; let u = f * f * (3 - 2 * f); let q = vec3u(vec3i(i) + 32768); let k = q.x + q.y * 65536u + q.z * 2654435761u; let a = vec4f(hash1(k), hash1(k + 1u), hash1(k + 65536u), hash1(k + 65537u)); let m = k + 2654435761u;
  let b = vec4f(hash1(m), hash1(m + 1u), hash1(m + 65536u), hash1(m + 65537u)); let c = mix(a, b, u.z); return mix(mix(c.x, c.y, u.x), mix(c.z, c.w, u.x), u.y);
}
/** (wet = the share of flat beach in it) Golden sandstone: hard ledges about every metre stand out of soft sand that crumbles away between them, clefts from top to bottom, browner towards the edge. */
fn gold_at(p: vec3f, n: vec3f, px: f32, z: f32, steep: f32, beach: f32, mid: f32, fine: f32, rock: f32) -> Coast {
  var o: Coast; o.rock = rock; let big = lump(p * vec3f(.028, .028, .05) + 5); let cleft = lump(vec3f(p.xy * .42, p.z * .035)); let slit = lump(vec3f(p.xy * 1.25, p.z * .06) + 31); let run = lump(vec3f(p.xy * .55, p.z * .05) + 21);
  let level = p.z + 3.0 * (lump(vec3f(p.xy * .012, 3)) - .5) + .22 * (mid - .5) + .42 * sin(p.z * .83) + .30 * sin(p.z * 1.97 + 1.3); let bed = level / 1.22; let id = floor(bed); let f = bed - id; let k = u32(i32(id) + 4096); let thick = .22 + .34 * hash1(k); let w = clamp(px / 1.22 * .8, .035, .6); let see = 1 - smoothstep(.30, 1.1, px / 1.22);
  let firm = smoothstep(-w, w, f - .06) * smoothstep(w, -w, f - .06 - thick); let gone = smoothstep(.30, .55, lump(vec3f(p.xy * .13, id * 5.1)) + .25 * (fine - .5)); let ledge = mix(.40, firm * gone, see); let under = smoothstep(.16 + w, 0.0, abs(f - .02)) * gone * see;
  var c = mix(vec3f(.500, .315, .118), vec3f(.560, .400, .185), ledge); c = mix(c, vec3f(.395, .225, .085), .60 * smoothstep(.45, .80, big + .22 * (hash1(k + 77u) - .5))); c *= .80 + .26 * mid + .22 * (fine - .5); c *= 1 - .36 * under * (.4 + .9 * fine); c *= mix(.50, 1.05, smoothstep(.14, .50, cleft)) * mix(.78, 1.03, smoothstep(.16, .42, slit));
  c = mix(c, vec3f(.225, .150, .082), .50 * smoothstep(.62, .88, run)); c = mix(c, vec3f(.560, .400, .215), .55 * smoothstep(.95, .45, steep * 1.7) * (1 - beach));          // what has crumbled lies pale at its foot
  o.wet = beach; o.color = mix(c, mix(vec3f(.270, .200, .126), vec3f(.430, .316, .193), smoothstep(.62, 1.55, z)) * (.88 + .24 * fine), beach);
  let e = .45; let h0 = cleft + .35 * slit; let gx = lump(vec3f((p.x + e) * .42, p.y * .42, p.z * .035)) + .35 * lump(vec3f((p.x + e) * 1.25, p.y * 1.25, p.z * .06) + 31) - h0; let gy = lump(vec3f(p.x * .42, (p.y + e) * .42, p.z * .035)) + .35 * lump(vec3f(p.x * 1.25, (p.y + e) * 1.25, p.z * .06) + 31) - h0;
  let lip = (smoothstep(.07 + w, 0.0, abs(f - .06 - thick)) - smoothstep(.07 + w, 0.0, abs(f - .06))) * gone * see; o.normal = normalize(n + vec3f(0, 0, .75 * lip * steep) - vec3f(gx, gy, 0) * (1.9 * (1 - beach) * (1 - smoothstep(1.5, 7.0, px)))); return o;
}
/** (wet = the share of flat beach in it) Limestone as it was cut: beds of uneven height, upright joints that divide each of them into blocks, rows of drill holes on some, dark streaks where water runs down; thin brown beds under the turf. */
fn stone_at(p: vec3f, n: vec3f, px: f32, z: f32, steep: f32, beach: f32, mid: f32, fine: f32, rock: f32) -> Coast {
  var o: Coast; o.rock = rock; let across = abs(n.x) > abs(n.y); let u = select(p.x, p.y, across); let level = p.z + .9 * (lump(vec3f(p.xy * .017, 3)) - .5) + .30 * sin(p.z * 1.31) + .22 * sin(p.z * 2.9 + 1.1) + .10 * (fine - .5); let bed = level / 1.45; let id = floor(bed); let f = bed - id; let k = u32(i32(id) + 4096);
  let long = 1.5 + 2.6 * hash1(k * 3u + 1u); let v = u / long + hash1(k * 5u + 2u) * 7 + .10 * (mid - .5); let no = floor(v); let g = v - no; let b = k * 131u + u32(i32(no) + 4096) * 7u; let tone = hash1(b); let w = clamp(px * .55, .012, .4);
  let see = 1 - smoothstep(.25, 1.2, px); let gapz = min(f, 1 - f) * 1.45; let gapu = min(g, 1 - g) * long; let wide = .018 + .05 * hash1(k + 55u); let jz = sat((wide + w * .5 - gapz) / w) * min(wide / (w * .5), 1.0); let ju = sat((.020 + w * .5 - gapu) / w) * min(.020 / (w * .5), 1.0) * step(.25, hash1(b + 9u)); let worn = smoothstep(.28, .58, lump(vec3f(p.xy * .42, id * 3.7 + 13)) + .30 * (fine - .5)); let joint = max(jz * (.40 + .60 * mid) * mix(.35, 1, worn), ju * worn) * see;
  let top = smoothstep(33.2, 34.6, p.z + 1.6 * (mid - .5)) ; let thin = p.z / .34 + .7 * mid; let t = fract(thin); let slab = hash1(u32(i32(floor(thin)) + 7000));
  let run = lump(vec3f(p.xy * .75, p.z * .045) + 21); let big = lump(p * vec3f(.040, .040, .07) + 5); let old = lump(vec3f(p.xy * .16, p.z * .10) + 41);
  var c = mix(vec3f(.585, .545, .455), vec3f(.665, .640, .565), tone); c = mix(c, vec3f(.560, .440, .275), .55 * smoothstep(.62, .86, old + .22 * (tone - .5))); c = mix(c, vec3f(.355, .345, .310), .60 * smoothstep(.50, .80, big + .25 * (hash1(b + 3u) - .5))); c *= .82 + .22 * mid + .20 * (fine - .5);
  c = mix(c, vec3f(.170, .160, .135), .58 * smoothstep(.60, .90, run) * smoothstep(.2, .6, steep)); c *= 1 - .62 * joint;
  c = mix(c, mix(vec3f(.265, .215, .140), vec3f(.430, .385, .290), slab) * (.72 + .30 * fine + .25 * smoothstep(.0, .35, t)), top * (1 - .35 * smoothstep(.55, .2, steep)));
  c = mix(c, vec3f(.150, .148, .120), .62 * smoothstep(9.0, 1.0, z + 4 * (mid - .5)) * (1 - beach));                                                  // the sea keeps the foot of the cliffs dark
  let stones = mix(vec3f(.400, .365, .300), vec3f(.500, .465, .385), lump(vec3f(p.xy * .10, 9))) * (.80 + .40 * fine); o.wet = beach * (1 - smoothstep(.15, .55, z + .3 * (mid - .5))); o.color = mix(c, stones * mix(1, .48, o.wet), beach);
  // relief: blocks lean a little to each other, half pipes of the drill, rough break
  let along = select(vec3f(1, 0, 0), vec3f(0, 1, 0), across); let near = 1 - smoothstep(.02, .10, px); let bored = step(.62, hash1(b + 17u)) * (1 - top); let drill = cos(u / .31 * 2 * PI) * near * bored; o.color *= 1 - .10 * bored * near * smoothstep(-.2, -1.0, sin(u / .31 * 2 * PI));
  let lean = (vec2f(hash1(b + 21u), hash1(b + 22u)) - .5) * vec2f(.34, .22) * see * (1 - top); let e = .22; let h0 = lump(p * vec3f(2.1, 2.1, 2.6)); let r = vec3f(lump((p + vec3f(e, 0, 0)) * vec3f(2.1, 2.1, 2.6)), lump((p + vec3f(0, e, 0)) * vec3f(2.1, 2.1, 2.6)), lump((p + vec3f(0, 0, e)) * vec3f(2.1, 2.1, 2.6))) - h0;
  o.normal = normalize(n + (along * (lean.x + .40 * drill) + vec3f(0, 0, lean.y + .35 * (smoothstep(.10, .0, f) - smoothstep(.90, 1.0, f)) * see)) * (1 - beach) - r * (.75 * (1 - beach) * (1 - smoothstep(.25, 1.5, px)))); return o;
}
struct Coast { color: vec3f, rock: f32, normal: vec3f, wet: f32 }
/** Cliff, scree and shingle at a place of the world. n = normal of the ground, px = metres in a pixel; rock = 1: no grass here. */
fn coast_at(p: vec3f, n: vec3f, px: f32) -> Coast {
  let z = p.z - SEA_LEVEL; let mid = lump(p * vec3f(.23, .23, .31)); let fine = mix(.5, lump(p * vec3f(1.1, 1.1, 1.7) + 11), 1 - smoothstep(.35, 1.4, px)); let steep = 1 - n.z; var o: Coast;
  let beach = (1 - smoothstep(select(1.3, 2.3, strand()), select(2.6, 4.0, strand()), z + 1.6 * (mid - .5))) * (1 - smoothstep(.10, .28, steep)); o.rock = max(smoothstep(.20, .34, steep + .20 * (mid - .5) + .10 * (fine - .5)), beach);
  if (o.rock <= 0) { o.normal = n; return o; } if (strand()) { return gold_at(p, n, px, z, steep, beach, mid, fine, o.rock); } if (quarry()) { return stone_at(p, n, px, z, steep, beach, mid, fine, o.rock); }
  // chalk: white to cream, in level beds with thin lines of flint, dark in the clefts, brown where rain has washed soil down from the edge, grey-green at the foot
  let big = lump(p * vec3f(.031, .031, .06) + 5); let cleft = lump(vec3f(p.xy * .30, p.z * .045)); let run = lump(vec3f(p.xy * .62, p.z * .05) + 21); let level = p.z + 2.2 * (lump(vec3f(p.xy * .021, 3)) - .5) + .35 * (mid - .5);
  let bed = level / 2.7; let w = clamp(px * .55, .045, .5); let line = (1 - smoothstep(w * .4, w, abs(fract(bed) - .5))) * (.045 / w) * step(.30, hash1(u32(i32(floor(bed)) + 4096))) * smoothstep(.30, .62, lump(vec3f(p.xy * .16, floor(bed) * 7.3)) * .62 + fine * .5); let slab = hash1(u32(i32(floor(level / 6.1)) + 9000));
  var c = mix(vec3f(.66, .635, .565), vec3f(.52, .485, .40), big); c *= .86 + .16 * slab; c *= .74 + .34 * mid + .20 * (fine - .5); c *= mix(.62, 1.04, smoothstep(.16, .52, cleft)); c *= 1 - .42 * line;
  c = mix(c, vec3f(.36, .265, .155), .55 * smoothstep(.60, .86, run)); c = mix(c, vec3f(.21, .215, .15), .60 * smoothstep(7.5, .8, z + 3 * (mid - .5)));
  // shingle, dark where the last wave has been
  let stones = mix(vec3f(.355, .285, .185), vec3f(.44, .385, .29), lump(vec3f(p.xy * .10, 9))) * (.80 + .40 * fine); o.wet = beach * (1 - smoothstep(.15, .55, z + .3 * (mid - .5))); o.color = mix(c, stones * mix(1, .48, o.wet), beach);
  let e = .55; let h0 = cleft + .5 * mid; let gx = lump(vec3f((p.x + e) * .30, p.y * .30, p.z * .045)) + .5 * lump(vec3f(p.x + e, p.y, p.z) * vec3f(.23, .23, .31)) - h0; let gy = lump(vec3f(p.x * .30, (p.y + e) * .30, p.z * .045)) + .5 * lump(vec3f(p.x, p.y + e, p.z) * vec3f(.23, .23, .31)) - h0;
  o.normal = normalize(n - vec3f(gx, gy, 0) * (1.5 * (1 - beach) * (1 - smoothstep(1.5, 7.0, px)))); return o;
}
