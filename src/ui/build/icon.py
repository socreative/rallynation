"""Draws the icon of the game, two letters of the typeface on a yellow sign, as SVG.
    python src/ui/build/icon.py plain|border|square > public/icons/icon.svg
plain = icon.svg and icon-32.png, border = with the line of a road sign (192 and 512), square = without round corners (180, the phone cuts them itself)."""
import sys
sys.dont_write_bytecode = True
from glyphs import CAP, KY, make
from outline import at

TEXT, WEIGHT, INK, YELLOW = 'RN', 150, '#0b0e0d', '#fbb81c'
kind = sys.argv[1] if len(sys.argv) > 1 else 'plain'
G = make(WEIGHT); num = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')


def ends(c): x = [at(s, u)[0] for s in c for u in (0, .25, .5, .75, 1)]; return min(x), max(x)


def draw(wide, tall):
    """The letters in the middle of a field of 64 x 64, as large as fits into wide x tall."""
    x, parts = 0, []
    for l in TEXT: parts += [(x, c) for c in G[l][1]]; x += G[l][0]
    lo = min(ends(c)[0] + o for o, c in parts); hi = max(ends(c)[1] + o for o, c in parts); k = min(wide / (hi - lo), tall / CAP); d = ''
    X = lambda o, p: num(32 + (p[0] + o - (lo + hi) / 2) * k); Y = lambda p: num(32 + (CAP / 2 - p[1] * KY) * k)
    for o, c in parts:
        d += f'M{X(o, at(c[0], 0))} {Y(at(c[0], 0))}'
        for s in c:
            e = at(s, 1)
            if s[0] == 'L': d += f'L{X(o, e)} {Y(e)}'
            else: d += f'A{num(s[2] * k)} {num(s[2] * KY * k)} 0 {int(abs(s[4] - s[3]) > 3.14160)} {int(s[4] < s[3])} {X(o, e)} {Y(e)}'
        d += 'Z'
    return d


line = f'<rect x="3.7" y="3.7" width="56.6" height="56.6" rx="8.6" fill="none" stroke="{INK}" stroke-width="1.4"/>' if kind == 'border' else ''
print(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="{0 if kind == "square" else 12.16}" fill="{YELLOW}"/>{line}<path d="{draw(*((45, 27) if kind != "plain" else (52, 32)))}" fill="{INK}"/></svg>')
