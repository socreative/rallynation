"""The line of a road of Skye: a list of lengths and radii that adds up to its length. All numbers of a road are in one file of roads/.   SKYE_ROAD=roads/skye.py python shape.py [map.png]"""
import importlib.util, os
import numpy as np
_s = importlib.util.spec_from_file_location("skye_numbers", os.path.abspath(os.environ["SKYE_ROAD"])); ROAD = importlib.util.module_from_spec(_s); _s.loader.exec_module(ROAD)
DS = .25; L = ROAD.L; S = np.arange(0, L + DS / 2, DS); SEG = list(ROAD.SEG); SEG[-1] = (L - sum(a for a, _ in SEG[:-1]), 0)


def smooth(y, metres):
    n = max(3, int(metres / DS) | 1); w = np.hanning(n + 2)[1:-1]; w /= w.sum(); return np.convolve(np.pad(y, n // 2, mode="edge"), w, mode="valid")


def curvature():
    k = np.zeros_like(S); a = 0.0
    for ln, r in SEG:
        if r: k[(S >= a) & (S < a + ln)] = 1 / r
        a += ln
    t = np.clip(np.minimum(S, L - S) / 60, 0, 1); return smooth(k, 34.0) + t * (.0008 * np.sin(S * .041 + 2.2) + .0007 * np.sin(S * .077 + .6))         # no hand-driven road is an exact arc; straight at both ends, where the world is mirrored


def line(k):
    h = np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2 * DS)]); m = (h[1:] + h[:-1]) / 2; return h, np.concatenate([[0], np.cumsum(np.sin(m) * DS)]), np.concatenate([[0], np.cumsum(np.cos(m) * DS)])


def report(h, x, y):
    q = np.stack([x, y], 1)[::20]; s = S[::20]; d = np.hypot(*(q[:, None] - q[None]).transpose(2, 0, 1)); d[np.abs(s[:, None] - s[None]) < 330] = 1e9; e = (x - x[-1]) * np.sin(h[-1]) + (y - y[-1]) * np.cos(h[-1]); i, j = np.unravel_index(d.argmin(), d.shape)
    far = lambda v, m: float(v[m].max()); print("last straight", SEG[-1][0], "end", x[-1].round(1), y[-1].round(1), "heading", np.degrees(h[-1]).round(1), "| nearest to itself", d.min().round(), "m at", s[i], s[j], "| over the start plane by", far(-y, S > 60).__round__(1), "over the finish plane by", far(e, S < L - 60).__round__(1), "| tightest", (1 / np.abs(curvature()).max()).round(1), "| box", np.ptp(x).round(), np.ptp(y).round())


if __name__ == "__main__":
    import sys; h, x, y = line(curvature()); report(h, x, y)
    if len(sys.argv) > 1:
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24); a = np.stack([x, y], 1); lo, hi = a.min(0), a.max(0); k = 1240 / (hi - lo).max(); W, H = ((hi - lo) * k + 260).astype(int); im = Image.new("RGB", (W, H), (246, 241, 230)); d = ImageDraw.Draw(im); at = lambda x, y: (100 + (x - lo[0]) * k, H - 110 - (y - lo[1]) * k)
        for a, b in zip(x[::4], y[::4]): p = at(a, b); d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=(190, 85, 25))
        for s in range(200, int(L), 200): p = at(np.interp(s, S, x), np.interp(s, S, y)); d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=(40, 40, 40)); d.text((p[0] + 14, p[1] - 12), str(s), fill=(40, 40, 40), font=f)
        p = at(0, 0); d.text((p[0] - 20, p[1] + 14), "start", fill=(40, 40, 40), font=f); p = at(x[-1], y[-1]); d.text((p[0] - 30, p[1] + 14), "finish", fill=(190, 85, 25), font=f); im.save(sys.argv[1])
