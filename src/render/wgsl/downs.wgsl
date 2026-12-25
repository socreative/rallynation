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
struct Coast { color: vec3f, rock: f32, normal: vec3f, wet: f32 }
/** Cliff, scree and shingle at a place of the world. n = normal of the ground, px = metres in a pixel; rock = 1: no grass here. */
fn coast_at(p: vec3f, n: vec3f, px: f32) -> Coast {
  let z = p.z - SEA_LEVEL; let mid = lump(p * vec3f(.23, .23, .31)); let fine = mix(.5, lump(p * vec3f(1.1, 1.1, 1.7) + 11), 1 - smoothstep(.35, 1.4, px)); let steep = 1 - n.z; var o: Coast;
  let beach = (1 - smoothstep(select(1.3, 2.3, strand()), select(2.6, 4.0, strand()), z + 1.6 * (mid - .5))) * (1 - smoothstep(.10, .28, steep)); o.rock = max(smoothstep(.20, .34, steep + .20 * (mid - .5) + .10 * (fine - .5)), beach);
  if (o.rock <= 0) { o.normal = n; return o; } if (strand()) { return gold_at(p, n, px, z, steep, beach, mid, fine, o.rock); }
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
