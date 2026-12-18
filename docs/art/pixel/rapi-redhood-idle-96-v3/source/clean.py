"""Rapi: Red Hood idle V3, step 4: a clean outer outline (user: “외각선 깔끔하게 정리.”). Runs on the
head and body layers written by build.py, on the silhouette of both together:
  The silhouette is not changed (R2, user: “왼쪽의 머리카락 부분이 수정전의 모양을 유지하면서 외각선을
  보강했어야지 … 일자로 뚝 떨어져서 머리카락이 어색해졌잖아”: R1 removed 1px hair tips as spikes and
  darkened whole thin strands).
  Outline: a pixel touching transparency (4-neighbours) becomes a palette outline colour by material,
  unless it is already dark, and only where it sits next to an inner pixel (an opaque pixel not
  touching transparency), so hair strands 1-2 px wide and their tips keep their colour:
  hair -> dark wine 5a202b, skin -> brown 73312c, everything else (beret, jacket, boots) -> 241e22.
Only palette colours are used. Writes idle/head/body-{se,ne}.png back and clean.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
HAIR_EDGE, SKIN_EDGE, DARK_EDGE = '5a202b', '73312c', '241e22'
N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def is_hair(c):
    r, g, b = (int(v) for v in c)
    return r > 70 and r - g >= 40 and r - b >= 25 and not (r > 200 and g > 140)
def is_skin(c):
    r, g, b = (int(v) for v in c)
    return r > 200 and g > 140 and r - b > 25

def clean(d):
    H = np.array(Image.open(OUT / f'head-{d}.png').convert('RGBA'))
    B = np.array(Image.open(OUT / f'body-{d}.png').convert('RGBA'))
    op = lambda: (H[..., 3] > 0) | (B[..., 3] > 0)
    def nb(m, y, x): return sum(m[y + a, x + b] for a, b in N4)
    n1 = 0
    m = op(); n2 = 0
    pad = np.pad(m, 1)
    inner = m & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    for y in range(128):
        for x in range(128):
            if not m[y, x]: continue
            if all(0 <= y + a < 128 and 0 <= x + b < 128 and m[y + a, x + b] for a, b in N4): continue
            if not any(0 <= y + a < 128 and 0 <= x + b < 128 and inner[y + a, x + b] for a, b in N4): continue
            L = H if H[y, x, 3] else B
            c = L[y, x, :3]
            if int(c.astype(int).sum()) < 150: continue
            L[y, x, :3] = rgb(HAIR_EDGE if is_hair(c) else SKIN_EDGE if is_skin(c) else DARK_EDGE); n2 += 1
    idle = B.copy(); k = H[..., 3] > 0; idle[k] = H[k]; B[k] = 0
    for name, a in (('idle', idle), ('head', H), ('body', B)):
        Image.fromarray(a).save(OUT / f'{name}-{d}.png')
    return {'outline': n2}

if __name__ == '__main__':
    res = {d: clean(d) for d in ('se', 'ne')}
    (HERE / 'clean.json').write_text(json.dumps(res, indent=1) + '\n', encoding='utf8')
    print(res)
