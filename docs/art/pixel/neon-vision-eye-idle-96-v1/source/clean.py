"""Neon: Vision Eye idle V1, step 5: a clean outer outline, the Rapi V3 R2 rule (user on Rapi: “외각선 깔끔하게
정리.”, then “수정전의 모양을 유지하면서 외각선을 보강했어야지”). Runs on the head and body layers
written by build.py, on the silhouette of both together:
  The silhouette is not changed.
  Outline: a pixel touching transparency (4-neighbours) becomes the outline colour of its material,
  unless it is already dark (rgb sum < 330), and only where it sits next to an inner pixel (an opaque
  pixel not touching transparency), so hair strands 1-2 px wide and their tips keep their colour.
  The outline colours are the ones the sheet itself draws around each material (the commonest edge
  colour next to each material in quant-{se,ne}.png): lilac hair -> 5e4964, skin -> 6c4144,
  blue ribbon and stars -> 2e4372, gold trim and glow -> 47361e, everything else (white shirt, socks
  and cuffs, grey) -> 656269. The black hat, coat, skirt and shoes are already dark and stay.
Only palette colours are used. Writes idle/head/body-{se,ne}.png back and clean.json."""
import colorsys
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
EDGE = {'hair': '5e4964', 'skin': '6c4144', 'blue': '2e4372', 'gold': '47361e', 'other': '656269'}
N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def material(c):
    r, g, b = (int(v) for v in c)
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255); h *= 360
    if r > 220 and g > 170 and b > 150 and r - b < 70 and h < 40: return 'skin'
    if 275 <= h <= 300 and s >= .065 and v >= .28: return 'hair'
    if 195 <= h <= 240 and s > .3: return 'blue'
    if 15 <= h <= 62 and s > .3: return 'gold'
    return 'other'

def clean(d):
    H = np.array(Image.open(OUT / f'head-{d}.png').convert('RGBA'))
    B = np.array(Image.open(OUT / f'body-{d}.png').convert('RGBA'))
    m = (H[..., 3] > 0) | (B[..., 3] > 0)
    pad = np.pad(m, 1)
    inner = m & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    count = {k: 0 for k in EDGE}
    for y in range(128):
        for x in range(128):
            if not m[y, x] or inner[y, x]: continue
            if not any(0 <= y + a < 128 and 0 <= x + b < 128 and inner[y + a, x + b] for a, b in N4): continue
            L = H if H[y, x, 3] else B
            c = L[y, x, :3]
            if int(c.astype(int).sum()) < 330: continue
            k = material(c)
            L[y, x, :3] = rgb(EDGE[k]); count[k] += 1
    idle = B.copy(); k = H[..., 3] > 0; idle[k] = H[k]; B[k] = 0
    for name, a in (('idle', idle), ('head', H), ('body', B)):
        Image.fromarray(a).save(OUT / f'{name}-{d}.png')
    return count

if __name__ == '__main__':
    res = {d: clean(d) for d in ('se', 'ne')}
    (HERE / 'clean.json').write_text(json.dumps(res, indent=1) + '\n', encoding='utf8', newline='\n')
    print(res)
