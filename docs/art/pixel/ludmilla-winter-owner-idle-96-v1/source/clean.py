"""Ludmilla: Winter Owner idle V1, step 5: close the outer outline where taking out rows and columns opened it, and
make the mouth readable at game size. The silhouette is not changed.
  Outline: where a diagonal outline loses a step, a light pixel behind it touches the outside. Such a pixel (it
  touches the outer background with an edge, is lighter than DARK and sits next to an inner pixel) takes the outline
  colour the sheet draws around its material: the hair 5d303e or 77494f, whichever the outline next to it uses,
  the lantern and its charm 97613e, the kimono 403651. Loops inside the hair are left as drawn.
  Mouth: the sheet's small “ω” smile survives in place (build.py locks its rows), but its colours are close to the
  skin. Same shape, one shade darker, as on Rapunzel V1.
Writes idle/head/body-{se,ne}.png back and clean.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
DARK = 400
N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))
HAIR_LINE = ('5d303e', '77494f')
GOLD = {'fefebe', 'eebb68', 'fceb96', 'bd9263', 'd7b186', 'f2dba7', 'f9d781'}
MOUTH = {(67, 70): 'b08172', (71, 70): 'b08172', (68, 71): 'cba291', (70, 71): 'cba291'}

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def hx(p): return '%02x%02x%02x' % tuple(int(v) for v in p[:3])

def clean(d):
    H, B = [np.array(Image.open(OUT / f'{n}-{d}.png').convert('RGBA')) for n in ('head', 'body')]
    m = (H[..., 3] > 0) | (B[..., 3] > 0); idle = np.where(H[..., 3:] > 0, H, B)
    lab, _ = ndimage.label(~m); outside = lab == lab[0, 0]
    inner = m & ~ndimage.binary_dilation(~m)
    done = []
    for y, x in np.argwhere(m & ndimage.binary_dilation(outside)):
        L = H if H[y, x, 3] else B; c = hx(L[y, x])
        if idle[y, x, :3].astype(int).sum() < DARK: continue
        if c not in GOLD and not any(inner[y + a, x + b] for a, b in N4): continue
        if L is H:
            near = [hx(idle[y + a, x + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            new = max(HAIR_LINE, key=lambda h: (near.count(h), h == '77494f'))
        else: new = '97613e' if c in GOLD else '403651'
        L[y, x, :3] = rgb(new); done.append([int(x), int(y), c, new])
    for (x, y), h in (MOUTH.items() if d == 'se' else ()):
        done.append([x, y, hx(H[y, x]), h]); H[y, x, :3] = rgb(h)
    idle = np.where(H[..., 3:] > 0, H, B)
    for n, im in (('idle', idle), ('head', H), ('body', B)): Image.fromarray(im).save(OUT / f'{n}-{d}.png')
    return done

if __name__ == '__main__':
    r = {d: clean(d) for d in ('se', 'ne')}
    (HERE / 'clean.json').write_text(json.dumps(r) + '\n', encoding='utf8', newline='\n')
    print({d: len(v) for d, v in r.items()}); print(r)
