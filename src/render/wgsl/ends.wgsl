// Behind the start and behind the finish the world goes on as its own mirror image (src/world/ends.ts). The mirrors are upright planes across the road at s = 0 (y = 0) and at s = 1604. Every road has its finish at another place: A.finish = the place, and the direction away from the stage. Comes after frame.wgsl, before ambient.wgsl, which has A.
const STAGE_LENGTH: f32 = 1604;

/** Place of which p (world) is the image, p itself beside the stage. For everything that is looked up by its place in the world: sun, openness, noise. */
fn world_fold(p: vec3f) -> vec3f { let q = vec2f(p.x, abs(p.y)); return vec3f(q - A.finish.zw * (2 * max(dot(q - A.finish.xy, A.finish.zw), 0)), p.z); }
/** The same for metres along the stage. */
fn stage_fold(s: f32) -> f32 { return STAGE_LENGTH - abs(STAGE_LENGTH - abs(s)); }
/** Image of a place given relative to the camera. end: 0 = the thing itself, 1 = its image behind the start, 2 = behind the finish. */
fn world_image(rel: vec3f, end: u32) -> vec3f {
  if (end == 1u) { return vec3f(rel.x, -rel.y - 2 * V.cam.y, rel.z); }
  if (end == 2u) { return vec3f(rel.xy - A.finish.zw * (2 * (dot(rel.xy, A.finish.zw) + dot(V.cam.xy - A.finish.xy, A.finish.zw))), rel.z); }
  return rel;
}
/** Image of a direction or normal. A reflection turns the winding of triangles round. */
fn world_image_dir(n: vec3f, end: u32) -> vec3f {
  if (end == 1u) { return vec3f(n.x, -n.y, n.z); }
  if (end == 2u) { return vec3f(n.xy - A.finish.zw * (2 * dot(n.xy, A.finish.zw)), n.z); }
  return n;
}
