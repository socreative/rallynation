// Fjord and mountain pass in Norway (fell() in ambient.wgsl): grey gneiss, broken in slabs and blocks where the road was blasted through it, black where water runs; snow, the fjord. Used by the land beside the road (land.wgsl), by the country behind it (hills.wgsl) and by the rock over the tunnel (props.wgsl). Comes after downs.wgsl, from which it has lump() and Coast.

/** The rock itself. Up close it is broken in flat faces: each one leans a little differently and has its own grey, and some of the cracks between them stand open. From some way off only the bands in the stone are left, farther away gullies, streaks and large patches. n = normal of the ground, px = metres in a pixel. */
fn gneiss(p: vec3f, n: vec3f, px: f32, mid: f32, fine: f32) -> Coast {
  var o: Coast; o.wet = 0; o.rock = 1; let steep = 1 - n.z; let wide = lump(p * vec3f(.043, .043, .06) + 5); let gully = lump(vec3f(p.xy * .085, p.z * .016) + 7); let run = lump(vec3f(p.xy * .62, p.z * .035) + 21); let lie = p.z + .32 * p.x + .17 * p.y; let band = lump(vec3f(p.xy * .055, lie * .48 + 1.1 * mid) + 41);
  let see = 1 - smoothstep(.03, .15, px); let near = 1 - smoothstep(.02, .20, px); var grain = .5; var gap = 0.0; var own = .5; var lean = vec3f(0); var rough = vec3f(0);
  if (px < 1.2) { let e = .24; let q = p * vec3f(1.9, 1.9, 2.3); grain = lump(q); rough = (vec3f(lump(q + vec3f(e * 1.9, 0, 0)), lump(q + vec3f(0, e * 1.9, 0)), lump(q + vec3f(0, 0, e * 2.3))) - grain) * (.62 * (.25 + .75 * near) * (1 - smoothstep(.4, 1.2, px))); }
  if (see > 0) {                                                            // faces: every place belongs to the nearest of a few points strewn over the wall
    let across = abs(n.x) > abs(n.y); let u = select(p.x, p.y, across) + .45 * p.z; let q = vec2f(u / 1.45 + .30 * (mid - .5), lie / .82 + .60 * (mid - .5)) + (fine - .5) * vec2f(.18, .22); let at = floor(q - .5); var one = 9.0; var two = 9.0; var b = 0u;
    for (var k = 0u; k < 4u; k++) { let cell = at + vec2f(f32(k & 1u), f32(k >> 1u)); let h = (u32(i32(cell.x) + 4096) * 131u) ^ (u32(i32(cell.y) + 4096) * 7919u); let d = q - cell - vec2f(.5) - .42 * (vec2f(hash1(h), hash1(h + 1u)) * 2 - 1); let r = dot(d, d * vec2f(1, 1.5)); if (r < one) { two = one; one = r; b = h; } else if (r < two) { two = r; } }
    let edge = sqrt(two) - sqrt(one); let w = clamp(px * .8, .015, .5); gap = smoothstep(.02 + w, 0, edge) * smoothstep(.48, .86, hash1(b + 9u) * .6 + .4 * grain + .1) * min(.03 / w, 1.0) * see;
    own = mix(.5, hash1(b + 5u), see); let along = select(vec3f(1, 0, 0), vec3f(0, 1, 0), across); lean = (along * ((hash1(b + 21u) - .5) * .95) + vec3f(0, 0, (hash1(b + 22u) - .5) * .85)) * see;
  }
  var c = mix(vec3f(.112, .111, .113), vec3f(.235, .226, .214), .45 * wide + .33 * band + .22 * own); c *= (.72 + .28 * mid + .40 * (fine - .5)) * (.76 + .48 * grain); if (near > 0) { c *= 1 + .42 * near * (lump(p * 8.5) - .5); } c *= 1 - .36 * gap; c *= mix(.60, 1.06, smoothstep(.22, .50, gully));
  c = mix(c, vec3f(.030, .031, .032), .62 * smoothstep(.60, .84, run + .25 * (gully - .5)) * smoothstep(.22, .55, steep)); c = mix(c, vec3f(.215, .120, .036), .30 * smoothstep(.62, .80, wide + .3 * (fine - .5)));          // rust and lichen in some places
  c = mix(c, vec3f(.095, .090, .034), .62 * smoothstep(.50, .22, steep) * smoothstep(.44, .60, .6 * wide + .4 * mid)); o.color = c; o.normal = normalize(n + lean - rough); return o;
}
/** Bare rock at a place of the world; rock = 1: nothing grows here. */
fn gneiss_at(p: vec3f, n: vec3f, px: f32) -> Coast {
  let steep = 1 - n.z; var o: Coast; o.wet = 0; o.color = vec3f(0); o.normal = n; o.rock = 0; if (steep < .06) { return o; } let mid = lump(p * vec3f(.21, .21, .29)); let fine = mix(.5, lump(p * vec3f(1.3, 1.3, 1.9) + 11), 1 - smoothstep(.35, 1.4, px));
  let rock = smoothstep(.17, .31, steep + .20 * (mid - .5) + .10 * (fine - .5)); if (rock <= 0) { return o; } o = gneiss(p, n, px, mid, fine); o.rock = rock; return o;
}
/** Bare rock in winter: snow lies on all that is not steep, in thin broken lines on the ledges of a wall, and as a dusting on slabs that lean back. */
fn winter_rock(p: vec3f, n: vec3f, px: f32) -> Coast {
  let steep = 1 - n.z; var o: Coast; o.wet = 0; o.color = vec3f(0); o.normal = n; o.rock = 0; if (steep < .20) { return o; } let mid = lump(p * vec3f(.21, .21, .29)); let fine = mix(.5, lump(p * vec3f(1.3, 1.3, 1.9) + 11), 1 - smoothstep(.35, 1.4, px)); let rock = smoothstep(.29, .43, steep + .22 * (mid - .5) + .16 * (fine - .5)); if (rock <= 0) { return o; }
  o = gneiss(p, n, px, mid, fine); let flat = smoothstep(.66, .80, .5 * (o.normal.z + n.z) + .30 * (fine - .5) + .16 * (mid - .5));
  let lie = (p.z + .13 * p.x + .07 * p.y) / 1.7 + 1.0 * lump(p * vec3f(.17, .17, .04) + 5) + .13 * fine; /* bent along the wall, hardly with the height: else the lines would close to rings */ let w = clamp(px * .4, .012, .30); let part = lump(vec3f(p.xy * .75, floor(lie) * 7.3)); let thick = .055 * smoothstep(.54, .80, part + .3 * (fine - .5)); let line = smoothstep(thick + w, thick * .4, abs(fract(lie) - .5)) * step(.001, thick) * min(.05 / w, 1.0) * smoothstep(.05, .25, n.z + .12);
  let grain = select(.5, lump(p * 9.0), px < .06); let dust = .42 * smoothstep(.30, .62, o.normal.z + .25 * (fine - .5)) * smoothstep(.30, .70, .5 * grain + .5 * fine); o.color = mix(o.color, SNOW, dust); o.rock = rock * (1 - .95 * max(flat, line)); o.color *= mix(vec3f(1), vec3f(.92, .98, 1.08), .5); return o;
}
/** Water that falls over rock, seen from outside: white strands that slide down, dark wet stone between them and at both sides. u = metres across, from .5 on, v = metres along, t = seconds, much = 1 waterfall, 0 stream */
fn white_water(u: f32, v: f32, wide: f32, t: f32, much: f32) -> vec3f {
  if (frost()) {                                                             // frozen: icicles side by side, blue where the ice is thick, snow on its steps
    let x = u - .5; let a = lump(vec3f(x * 2.1, v * .10, 3)); let b = lump(vec3f(x * 6.3, v * .23, 11)); let c = lump(vec3f(x * .8, v * .33, 23)); let side = smoothstep(.0, .2, x / wide + .2 * (a - .5)) * smoothstep(1.0, .8, x / wide + .2 * (a - .5));
    return mix(vec3f(.115, .118, .124), mix(mix(vec3f(.210, .350, .430), vec3f(.560, .660, .720), smoothstep(.30, .70, .6 * a + .4 * b)), SNOW, smoothstep(.55, .72, c)), side);
  }
  let speed = mix(2.6, 8.5, much); let x = u - .5; let a = lump(vec3f(x * 1.5, (v - t * speed) * .11, 3)); let b = lump(vec3f(x * 4.6, (v - t * speed * 1.25) * .30, 11)); let c = lump(vec3f(x * .75, (v - t * speed * .5) * .045, 23)); let torn = x / wide + .22 * (lump(vec3f(v * .16, x * .3, 37)) - .5) + .10 * (b - .5); let side = smoothstep(.02, .26, torn) * smoothstep(.98, .74, torn);
  let foam = sat((.50 * a + .34 * b + .46 * c - .65) * mix(2.6, 2.9, much) + mix(.12, .60, much)) * side; return mix(mix(vec3f(.050, .052, .054), vec3f(.075, .098, .096), side), vec3f(.60, .65, .68), foam);
}
/** How much of the ground is open fell at this height (world z): the wood ends between these two. */
fn above_wood(z: f32) -> f32 { return smoothstep(66.0, 118.0, z); }
