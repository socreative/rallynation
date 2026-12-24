"""Step 7 of the second car: helmet and suit of the first driver in its blue; the name of the first car goes from the helmet (light letters with red all round).

    python3 pipeline/car2/driver.py out_folder [r,g,b]         reads public/assets/car/driver_base.avif"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
CAR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../public/assets/car"); BLUE = tuple(int(v) for v in sys.argv[2].split(",")) if len(sys.argv) > 2 else (22, 120, 225); d = np.asarray(Image.open(f"{CAR}/driver_base.avif").convert("RGB")).astype(np.float32); N = len(d)
red = (d[..., 0] > 1.7 * d[..., 1]) & (d[..., 0] > 1.6 * d[..., 2]) & (d[..., 0] > 60); q = red[::4, ::4]; full = ndimage.binary_closing(np.pad(q, 12), iterations=9)[12:-12, 12:-12]; room = np.repeat(np.repeat(full, 4, 0), 4, 1); full = ndimage.binary_dilation(room & (d.min(-1) > 80) & ~red, iterations=12) & room
small = lambda a: ndimage.zoom(ndimage.gaussian_filter(a[::8, ::8].astype(np.float32), 5), 8, order=1)[:N, :N]; around = small(d[..., 0] * (red & ~full)) / np.maximum(small(red & ~full), 1e-3); share = np.clip((d[..., 0] / (np.maximum(d[..., 1], d[..., 2]) + 1) - 1.15) / .8, 0, 1)[..., None]; share[full] = 1; tone = np.where(full, np.clip(around, 90, 215), d[..., 0])[..., None] / 170
Image.fromarray(np.clip(d * (1 - share) + np.float32(BLUE) * tone * share, 0, 255).round().astype(np.uint8)).save(f"{sys.argv[1]}/driver_base.avif", quality=66, speed=6)
