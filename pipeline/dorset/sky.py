"""A summer sky over the sea: fair-weather clouds, 900 m high, seen from the ground all around. Rays are marched through a field of noise, each step looks towards the sun; no pictures needed.
    clouds(azimuth, elevation) -> (1024, 2048) u8 how much the cloud covers, (1024, 2048) u8 how bright it is: 0 its grey foot, 255 its sunlit top
Columns: u = .5 - atan2(y, x) / 2 pi as in the closed sky; rows: 1 - sqrt(elevation / 90 degrees), so that the lowest degrees, which the driver sees, get most of them. downs_sky() of src/render/wgsl/ambient.wgsl reads it."""
import os, sys
import numpy as np
from numba import njit, prange
W, H = 2048, 1024; LOW, TOP = .90, 2.05                                                                        # kilometres


@njit(cache=True)
def vn(x, y, z, seed):
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); u, v, w = x - i, y - j, z - k; u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w); o = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                n = ((i + a) * 374761393 + (j + b) * 668265263 + (k + c) * 1440662683 + seed * 974634777) & 0xFFFFFFFF; n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF; n ^= n >> 16
                o += (n / 4294967295.0 * 2 - 1) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return o


@njit(cache=True)
def cover(x, y): return .50 * vn(x * .30, y * .30, .5, 1) + .46 * vn(x * .95, y * .95, .5, 2) + .24 * vn(x * 2.2, y * 2.2, .5, 3) - .21


@njit(cache=True)
def dens(x, y, z):
    c = cover(x, y)
    if c < -.10: return 0.0
    h = (z - LOW) / (.13 + 1.05 * np.sqrt(max(c, 0.0)))                                                      # a dome: steep at its rim, round on top
    if h < -.12 or h > 1.35: return 0.0
    b = 0.0; a = .5; f = 2.6
    for o in range(4): b += a * abs(vn(x * f + o * 7.1, y * f, z * f * 1.1, 11 + o)); a *= .55; f *= 2.1
    d = min(2.6 * c + .30, .62) - .80 * max(h, 0.0) ** 2.2 + 1.5 * (b - .37) * (.35 + .65 * min(max(h, 0.0) * 2.5, 1.0)); return max(0.0, d) * min(max((h + .12) * 9, 0.0), 1.0)


@njit(parallel=True, cache=True)
def march(sx, sy, sz):
    A, S = np.zeros((H, W)), np.zeros((H, W)); far = np.array([.05, .12, .24, .45, .80]); wide = np.array([.05, .08, .14, .24, .40])
    for r in prange(H):
        e = np.pi / 2 * (1 - (r + .5) / H) ** 2; se, ce = np.sin(e), np.cos(e); t0, t1 = LOW / max(se, .012), min(TOP / max(se, .012), 90.0)
        for q in range(W):
            a = (.5 - (q + .5) / W) * 2 * np.pi; dx, dy = np.cos(a) * ce, np.sin(a) * ce; t = t0; T = 1.0; L = 0.0; D = 0.0
            while t < t1 and T > .02:
                st = max(.035, t * .0075); x, y, z = dx * t, dy * t, se * t; d = dens(x, y, z)
                if d > 0:
                    tau = 0.0
                    for i in range(5): tau += dens(x + sx * far[i], y + sy * far[i], z + sz * far[i]) * wide[i]
                    k = 1 - np.exp(-d * st * 26); light = .74 * np.exp(-tau * 13) + .26 * np.exp(-tau * 1.8); h = min(max((z - LOW) / .55, 0.0), 1.0); l = .74 * light + .26 * (.10 + .90 * h); L += T * k * l; D += T * k * t; T *= 1 - k
                else: st *= 1.6 if cover(x, y) < -.25 else 1.0
                t += st
            o = 1 - T
            if o > 1e-3: A[r, q] = o * np.exp(-max(D / o - 6, 0) / 34); S[r, q] = L / o
    return A, S


def clouds(azimuth, elevation):
    a, e = np.radians(azimuth), np.radians(elevation); A, S = march(np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)); from scipy.ndimage import gaussian_filter
    w = gaussian_filter(A, 3, mode=("nearest", "wrap")) + 1e-4; S = np.where(A > .02, S, gaussian_filter(A * S, 3, mode=("nearest", "wrap")) / w); return np.round(np.clip(A, 0, 1) * 255).astype(np.uint8), np.round(np.clip(S * 1.12, 0, 1) * 255).astype(np.uint8)


def clear(d, sun):
    """clear_sky() of ambient.wgsl: the blue behind the clouds. d (..., 3), sun = direction."""
    z = np.maximum(d[..., 2:], 0); c = np.maximum(d @ sun, 0)[..., None]; V = lambda *a: np.array(a, float); m = np.exp(-2.6 * z); b = V(.038, .115, .345) * (1 - m) + V(.135, .270, .520) * m; h = .88 * np.exp(-11 * z)
    return b * (1 - h) + V(.415, .505, .590) * h + V(1, .95, .86) * (.05 * c ** 4 + .20 * c ** 16 + 1.1 * c ** 64)


def sky(d, A, S, sun):
    """downs_sky() of ambient.wgsl."""
    e = np.degrees(np.arcsin(np.clip(d[..., 2], 0, 1))) / 90; r = np.clip(((1 - np.sqrt(e)) * H).astype(int), 0, H - 1); q = ((.5 - np.arctan2(d[..., 1], d[..., 0]) / (2 * np.pi)) * W).astype(int) % W; a = A[r, q][..., None] / 255.0; s = S[r, q][..., None] / 255.0; V = lambda *a: np.array(a, float)
    return clear(d, sun) * (1 - a) + (V(.34, .40, .49) * (1 - s) + V(.98, .96, .92) * s) * a


if __name__ == "__main__":
    from PIL import Image
    import time; t = time.time(); az, el = 130.0, 42.0; A, S = clouds(az, el); print(f"{time.time() - t:.1f} s, covered", (A > 40).mean().round(2), "low sky", (A[600:] > 40).mean().round(2)); a, e = np.radians(az), np.radians(el); sun = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); ims = []
    for face in (0, 60, 120, 240):
        X, Y = np.meshgrid(np.linspace(-.77, .77, 800), np.linspace(.50, -.06, 290)); f = np.radians(face); d = np.stack([np.sin(f) + X * np.cos(f), np.cos(f) - X * np.sin(f), Y], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True); im = sky(d, A, S, sun); im[Y < 0] = (.05, .16, .22); ims.append((np.clip(im / (im + .35) * 1.35, 0, 1) ** (1 / 2.0) * 255).astype(np.uint8))
    Image.fromarray(np.concatenate([np.concatenate(ims[:2], 1), np.concatenate(ims[2:], 1)])).save(sys.argv[1])
