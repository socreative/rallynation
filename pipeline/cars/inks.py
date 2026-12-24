"""What the liveries of pipeline/cars are painted with."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
colour = lambda h: lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255).astype(np.float32)
edge = lambda d, w=.0009: np.clip(d / w * .5 + .5, 0, 1)                        # 1 where d > 0, soft over 2 w metres


class Print:
    """Lettering and signs as a picture with one value, 1500 dots per metre. at(): how much of it covers a place, u to the right and v upwards from the middle, metres."""
    DOTS = 1500
    def __init__(self, w, h): self.im = Image.new("L", (round(w * self.DOTS), round(h * self.DOTS)), 0); self.d = ImageDraw.Draw(self.im); self.w, self.h = w, h
    def text(self, s, font, height, x=0.0, y=0.0, slant=0.0, wide=1.0, index=0, value=255, room=None):
        """Letters `height` metres high (capitals), middle at x, y."""
        f = ImageFont.truetype(font, 400, index=index); b = f.getbbox("H"); t = f.getbbox(s); m = Image.new("L", (t[2] - t[0] + 40, 700), 0); ImageDraw.Draw(m).text((20 - t[0], 100), s, 255, f); top, low = 100 + b[1], 100 + b[3]; k = height * self.DOTS / (low - top); w = m.width * k * wide
        if room and w > room * self.DOTS: wide *= room * self.DOTS / w; w = room * self.DOTS
        W = int(w + abs(slant) * height * self.DOTS * 2) + 4; H = int(700 * k) + 2; mid = (top + low) / 2 * k; g = m.transform((W, H), Image.AFFINE, (1 / (k * wide), slant / (k * wide), (-(W - w) / 2 - slant * mid) / (k * wide), 0, 1 / k, 0), Image.BICUBIC); at = (int(self.im.width / 2 + x * self.DOTS - W / 2), int(self.im.height / 2 - y * self.DOTS - mid)); self.im.paste(value, at, g); return self
    def rect(self, x0, y0, x1, y1, r=0, value=255): c = lambda x, y: (self.im.width / 2 + x * self.DOTS, self.im.height / 2 - y * self.DOTS); self.d.rounded_rectangle((*c(x0, y1), *c(x1, y0)), r * self.DOTS, value); return self
    def shape(self, points, r, x=0.0, y=0.0, value=255): self.d.polygon([(self.im.width / 2 + (x + a * r) * self.DOTS, self.im.height / 2 - (y + b * r) * self.DOTS) for a, b in points], value); return self
    def at(self, u, v):
        x, y = u * self.DOTS + self.im.width / 2, self.im.height / 2 - v * self.DOTS; ok = (x > 1) & (y > 1) & (x < self.im.width - 2) & (y < self.im.height - 2); o = np.zeros(len(u), np.float32)
        if ok.any(): i, j = np.floor(x[ok]).astype(int), np.floor(y[ok]).astype(int); f, e = x[ok] - i, y[ok] - j; q = np.asarray(self.im, np.float32) / 255; o[ok] = (q[j, i] * (1 - f) + q[j, i + 1] * f) * (1 - e) + (q[j + 1, i] * (1 - f) + q[j + 1, i + 1] * f) * e
        return o
