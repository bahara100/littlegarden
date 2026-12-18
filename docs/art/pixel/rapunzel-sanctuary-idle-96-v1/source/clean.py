"""Rapunzel: Sanctuary idle V1, step 4: a clean outer outline, the rule of Rapi V3 R2 and Neon V1 (user on
Rapi: “외각선 깔끔하게 정리.”, then “수정전의 모양을 유지하면서 외각선을 보강했어야지”). Runs on the
head and body layers written by build.py, on the silhouette of both together:
  The silhouette is not changed.
  Outline: a pixel touching transparency (4-neighbours) becomes the outline colour of its material,
  unless it is already dark (rgb sum < 450, the line colours of this sheet are lighter than Neon's), and
  only where it sits next to an inner pixel (an opaque pixel not touching transparency), so hair strands
  and ribbon ends 1-2 px wide, their tips and the thin halo keep their colour.
  The outline colours are the ones the sheet itself draws around each material (the commonest dark edge
  colour next to each material in quant-{se,ne}.png): white hood and cape -> 645f70, blonde hair and the
  gold halo -> 92614d, skin and everything else -> 5f514d, light blue cape lining -> 616e94.
Why: the sheet's outer edge is 95% outline colour; after the 0.77 shrink it was 87% (front) and 92% (back),
with light hair, cape and hood pixels on the edge.
Only palette colours are used. Writes idle/head/body-{se,ne}.png back and clean.json."""
import colorsys
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
EDGE = {'white': '645f70', 'hair': '92614d', 'skin': '5f514d', 'blue': '616e94', 'other': '5f514d'}
DARK = 450
N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def material(c):
    r, g, b = (int(v) for v in c)
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255); h *= 360
    if r > 230 and g > 180 and b > 160 and h < 35 and s < .3: return 'skin'
    if 190 <= h <= 235 and s > .25: return 'blue'
    if s < .12 and v > .7: return 'white'
    if 18 <= h <= 50 and s >= .25 and v >= .6: return 'hair'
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
            if int(c.astype(int).sum()) < DARK: continue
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
