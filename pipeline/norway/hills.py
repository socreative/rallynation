"""The country around the long road in Norway as the game draws it: the same files as on Skye (pipeline/skye/hills.py does the mesh), with a wood on the lower slopes, bare rock, snow on the peaks and white water in the gullies.

    FILM_DIR=<BUILD_DIR>/film BUILD_DIR=... STAGE_OUT=... RELIEF=... python hills.py [ground] [mesh] [pictures]

hills_shape.avif: x, y of the normal; blue = 0 grass, 1 bare rock. hills_light.avif: the sun behind the mountains; how much wood stands there (the shader makes crowns of it); open sky."""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); _s = importlib.util.spec_from_file_location("skye_hills", os.path.join(HERE, "..", "skye", "hills.py")); H = importlib.util.module_from_spec(_s); sys.modules[_s.name] = H; _s.loader.exec_module(H)
import numpy as np
from scipy.ndimage import gaussian_filter
RE, E, R, SEA, LO, sst, fbm, log = H.RE, H.E, H.R, H.SEA, H.LO, H.sst, H.fbm, H.log; N = R._N; CROWN = 7.0; H.FINE = .0060, .60


def plain(P, D):
    """The land without mirrors: that of env_build.outer() a hundred metres from the road."""
    z = np.zeros(len(P)); k = D < 140; z[k] = E.lerp(E.base, P[k]); return RE.coast(P, z, D)
H.plain = plain


def crowns(h, D):
    """Metres by which the mesh lies higher where a wood stands: behind the last trees that are really drawn."""
    n = h.shape[0]; o = np.zeros_like(h); x = LO[0] + np.arange(n) * H.CELL; y = LO[1] + np.arange(n) * H.CELL
    for i in range(0, n, 256):
        k = (h[i:i + 256] < 190) & (h[i:i + 256] > SEA + .5) & (D[i:i + 256] > 112); X, Y = np.meshgrid(x[i:i + 256], y, indexing="ij"); P = np.stack([X[k], Y[k]], 1); w = RE.wood(P, h[i:i + 256][k]); q = np.zeros(k.shape, np.float32); q[k] = CROWN * w * sst(112, 134, D[i:i + 256][k]) * (.80 + .40 * fbm(P[:, 0] / 26, P[:, 1] / 26, 92, 2)); o[i:i + 256] = q
    return o


def pictures(h, D):
    n = 2048; c = RE.SIZE / n; x = LO[0] + (np.arange(n) + .5) * c; y = LO[1] + (np.arange(n) + .5) * c; X, Y = np.meshgrid(x, y, indexing="ij"); P = np.stack([X.ravel(), Y.ravel()], 1); half = lambda a: (a[:-1:2, :-1:2] + a[1::2, :-1:2] + a[:-1:2, 1::2] + a[1::2, 1::2]) / 4; h0 = half(h); Dn = D[1::2, 1::2]; land = RE.shore(P, Dn.ravel()).reshape(n, n)
    f = lambda k, s, o=4: fbm(X / k, Y / k, s, o); a, b, m = f(420, 51), f(130, 52), f(38, 53, 3); gx, gy = np.gradient(gaussian_filter(h0, .7), c); steep = np.degrees(np.arctan(np.hypot(gx, gy))); flow = np.load(RE.FILE)["flow"]; flow = gaussian_filter(np.repeat(np.repeat(flow, 2, 0), 2, 1), .8)
    tree = np.concatenate([RE.wood(p, z) for p, z in zip(np.array_split(P, 8), np.array_split(h0.ravel(), 8))]).reshape(n, n) * sst(1, 9, land)
    # gneiss: walls and slabs, in bands along the slope, more of it the higher
    hi = h0 + 120 * b + 80 * a; rock = np.clip(sst(37, 50, steep + 9 * m + 6 * b) + .75 * sst(520, 900, hi) * sst(20, 38, steep + 10 * m) + .5 * sst(180, 420, hi) * sst(.05, .4, b + .8 * m), 0, 1); tree = tree * (1 - sst(.55, .85, rock)); rock = rock * (1 - .75 * tree)
    slab = np.abs(f(52, 54, 4)) * 1.6 + np.abs(f(18, 55, 3)) * .9; H2 = h0 - rock * slab * 9 + tree * 5 * np.abs(f(16, 57, 2)); gx, gy = np.gradient(H2, c); l = 1 / np.sqrt(gx * gx + gy * gy + 1); H.avif("hills_shape.avif", np.stack([-gx * l * .5 + .5, -gy * l * .5 + .5, rock], -1), 82); log("rock", rock.mean().round(3), "wood", tree.mean().round(3))
    C = lambda *v: np.array(v)[None, None]; mix = lambda p, r, k: p + (r - p) * np.clip(k, 0, 1)[..., None]; one = np.ones((n, n, 1))
    # the fell in October: rust and straw, olive where it is wet, grey lichen high up
    g = mix(C(.235, .140, .044) * one, C(.200, .078, .026), sst(-.20, .28, a + .6 * b + .35 * m)); g = mix(g, C(.120, .105, .036), .7 * sst(.10, .42, f(260, 58) + .4 * m) + .4 * sst(4.4, 6.6, flow)); g = mix(g, C(.130, .118, .078), .75 * sst(260, 560, hi)); g *= (1 + .22 * m)[..., None]
    # the wood from above: gold and rust birches, dark spruces between them, more of those low down
    gold = mix(C(.300, .190, .032) * one, C(.230, .100, .022), sst(-.1, .4, f(150, 60) + .5 * f(24, 61, 2))); dark = C(.030, .044, .018); spruce = sst(-.05, .30, f(95, 62) + .55 * f(22, 63, 2) + .34 * sst(95, 25, h0) - .06); t = mix(gold, dark, .92 * spruce) * (1 + .30 * f(15, 64, 2))[..., None]; g = mix(g, t, tree)
    r = mix(C(.150, .143, .136) * one, C(.092, .092, .096), sst(-.2, .35, b + .5 * m)); r *= (1 + .5 * f(60, 65, 4) - .30 * (slab - .5))[..., None]; streak = sst(4.0, 6.5, flow) * sst(30, 45, steep); r = mix(r, C(.040, .040, .042), .55 * streak); col = mix(g, r, rock)
    # water that falls down the walls after the rain, thin and white
    fall = sst(5.0, 6.6, np.load(RE.FILE)["flow"].repeat(2, 0).repeat(2, 1)) * sst(33, 46, steep) * sst(15, 60, h0) * (Dn > 200); col = mix(col, C(.62, .66, .68), .80 * fall)
    # snow: on everything high that is not too steep, further down in the gullies and on the northern sides
    north = -gy * l; snow = sst(N.SNOW - 90, N.SNOW + 150, h0 + 130 * b + 70 * m + 170 * np.clip(-north, -.5, 1) * -1 + 25 * (flow - 3)) * sst(58, 40, steep + 8 * m); col = mix(col, C(.74, .78, .84), .97 * snow); log("snow", snow.mean().round(3), "falls", fall.mean().round(5))
    col = np.clip(col, .004, 1); H.avif("hills_color.avif", np.where(col < .0031308, 12.92 * col, 1.055 * col ** (1 / 2.4) - .055), 76)
    h1 = np.maximum((H2[::2, ::2] + H2[1::2, ::2] + H2[::2, 1::2] + H2[1::2, 1::2]) / 4, SEA).astype(np.float32); az, el = N.SUN; q = np.radians(az); o = H.shadow(h1, 2 * c, np.sin(q), np.cos(q), np.tan(np.radians(el)), 6000.0); lit = 1 - sst(-.014, .014, o); far = Dn[::2, ::2] < 40; log("highest edge before the sun along the road", np.degrees(np.arctan(o[far].max() + np.tan(np.radians(el)))).round(1), "degrees, the sun stands at", el)
    half2 = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4; cloud = 1 - .62 * sst(.14, .36, half2(f(1700, 62, 4))) * sst(700, 1500, half2(Dn)); ao = np.ones_like(h1)
    for k in (2, 5, 12, 28): ao *= 1 - .50 * np.clip((gaussian_filter(h1, k) - h1) / (k * 2 * c) * 2.0, 0, .8)
    H.avif("hills_light.avif", np.stack([lit * cloud, half2(tree), ao], -1), 82)


if __name__ == "__main__":
    F = os.path.join(H.BUILD, "hills_ground.npz"); steps = sys.argv[1:] or ["ground", "mesh", "pictures"]
    if "ground" in steps: h, D, inside = H.ground(); log("heights", h.min().round(1), h.max().round(1)); np.savez(F, h=h, D=D, inside=inside)
    else: q = np.load(F); h, D, inside = q["h"], q["D"], q["inside"]
    if "mesh" in steps: H.mesh(h + crowns(h, D), D, inside)
    if "pictures" in steps: pictures(h, D)
