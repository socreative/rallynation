"""The line of the road of Skye: a list of lengths and radii that adds up to 1604 m. It shares nothing with Trollvei but the length (start boards, splits and finish stand at the same distances).   python shape.py [map.png]"""
import numpy as np
DS = .25; L = 1604.0; S = np.arange(0, L + DS / 2, DS)
#         length, radius (+ right, - left, 0 straight)
SEG = [(80, 0), (95, 150), (45, 0), (120, -170), (105, 0), (70, 85), (55, 0), (96, -35), (60, 0), (112, 92), (105, 0), (90, -210), (60, 0), (58, 56), (28, 0), (66, -52), (80, 0), (105, 150), (45, 0), (70, -95), (60, 0)]
SEG[-1] = (L - sum(a for a, _ in SEG[:-1]), 0)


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
        import os; sys.path.insert(0, os.path.join(os.environ["FILM_DIR"], "assets")); sys.dont_write_bytecode = True; import route as R
        f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24); a = np.concatenate([np.stack([x, y], 1), np.stack([R.X, R.Y], 1)]); lo, hi = a.min(0), a.max(0); k = 1240 / (hi - lo).max(); W, H = ((hi - lo) * k + 260).astype(int); im = Image.new("RGB", (W, H), (246, 241, 230)); d = ImageDraw.Draw(im); at = lambda x, y: (100 + (x - lo[0]) * k, H - 110 - (y - lo[1]) * k)
        for X, Y, c, w in ((R.X, R.Y, (195, 195, 190), 6), (x, y, (190, 85, 25), 10)):
            for a, b in zip(X[::4], Y[::4]): p = at(a, b); d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
        for s in range(200, 1604, 200): p = at(np.interp(s, S, x), np.interp(s, S, y)); d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=(40, 40, 40)); d.text((p[0] + 14, p[1] - 12), str(s), fill=(40, 40, 40), font=f)
        d.text((30, 24), "Skye (orange), Trollvei (grey)", fill=(40, 40, 40), font=f); p = at(0, 0); d.text((p[0] - 20, p[1] + 14), "start", fill=(40, 40, 40), font=f); p = at(x[-1], y[-1]); d.text((p[0] - 30, p[1] + 14), "Skye finish", fill=(190, 85, 25), font=f); im.save(sys.argv[1])
