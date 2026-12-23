"""Music of the loading page and the menu: public/assets/music/menu.ogg from the recording that Suno made ("Rainy Onboard", MP3, 157 s; not in the repository).

    python3 -I pipeline/audio/music.py "Rainy Onboard.mp3"          needs ffmpeg with libopus, numpy

The recording: an introduction without drums, then sections of 16, 16, 24 and 16 bars, each of which begins with the same step of the drums, and an end. The game plays the introduction once and goes round from FROM to TO (LOOP in src/audio/music.ts):
72 bars, from the first of these steps to the last. The tempo creeps from 133.4 to 135.1 beats a minute on the way, so the places were found on the grid of the drums in each section and not by counting. In front of TO the sound that leads to FROM
is faded in, behind it the sound goes on as after FROM: a decoder that puts some milliseconds of silence in front does no harm."""
import os, subprocess, sys
import numpy as np

SR, FROM, TO, FADE, MORE = 48000, 14.071, 142.905, .012, .6
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../public/assets/music/menu.ogg"); os.makedirs(os.path.dirname(out), exist_ok=True)
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-map", "0:a:0", "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"], check=True, capture_output=True).stdout, "<f4").reshape(-1, 2).astype(float)
a, b, n, m = round(FROM * SR), round(TO * SR), round(FADE * SR), round(MORE * SR); u = np.linspace(0, np.pi / 2, n)[:, None]
y = np.concatenate([x[:b - n], x[b - n:b] * np.cos(u) + x[a - n:a] * np.sin(u), x[a:a + m]]); y[-n:] *= np.cos(u)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libopus", "-b:a", "128k", "-application", "audio", out], input=y.astype("<f4").tobytes(), check=True)
print(f"{len(y) / SR:.3f} s, round of {TO - FROM:.3f} s, {os.path.getsize(out) / 1e6:.2f} MB")
