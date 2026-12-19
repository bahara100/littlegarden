"""Blanc: Baekmyo idle V1, step 5: close the outer outline where taking out rows and columns opened it. The silhouette
is not changed. Where a diagonal outline loses a step, a lighter pixel behind it touches the outside. If it is an inner
colour of the hair, the gold antlers and pins, the face or the fan's gold rim and sits next to an inner pixel, it takes
the outline colour the sheet draws around that part. The brush, the sleeves' gold trim, the frills and the arms have
light edges in the sheet itself and are left as drawn. The smile needs nothing: its sheet colours read at game size.
Writes idle/head/body-{se,ne}.png back and clean.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
HEAD = {'6c617b': ('faf9f6', 'eae9eb', 'd9d4dc', 'c7c1ce', 'b7afc0', 'aaa2b6', '9a90a7', '8f8197'),          # hair
        '845641': ('faeab2', 'f7df9e', 'f1c771', 'e9c889', 'd4b078', 'cc9f65', 'c19e6e', 'b89165', 'a6825b', '966b49'),   # antlers, pins
        '7b3d3e': ('fde9da', 'fcdac9', 'f9c9b9', 'edb4a5', 'e4a193')}                                        # jaw
FAN = {'6e4839': ('faeab2', 'f7df9e', 'f1c771', 'e9c889', 'd4b078', 'cc9f65', 'c19e6e', 'b89165', 'a6825b')}
FAN_BOX = {'se': (27, 63, 54, 84), 'ne': (84, 63, 105, 84)}   # canvas x0, y0, x1, y1

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def hx(p): return '%02x%02x%02x' % tuple(int(v) for v in p[:3])

def clean(d):
    H, B = [np.array(Image.open(OUT / f'{n}-{d}.png').convert('RGBA')) for n in ('head', 'body')]
    pal = set(json.loads((HERE / 'palette.json').read_text(encoding='utf8'))['colours'])
    inv = lambda t: {c: line for line, cs in t.items() for c in cs}
    hmap, fmap = inv(HEAD), inv(FAN)
    used = set(hmap) | set(HEAD) | set(fmap) | set(FAN); assert used <= pal, used - pal
    m = (H[..., 3] > 0) | (B[..., 3] > 0)
    lab, _ = ndimage.label(~m); outside = lab == lab[0, 0]
    beside = ndimage.binary_dilation(m & ~ndimage.binary_dilation(~m))
    x0, y0, x1, y1 = FAN_BOX[d]; done = []
    for y, x in np.argwhere(m & ndimage.binary_dilation(outside) & beside):
        if H[y, x, 3]: L, to = H, hmap
        elif x0 <= x <= x1 and y0 <= y <= y1: L, to = B, fmap
        else: continue
        c = hx(L[y, x])
        if c in to: L[y, x, :3] = rgb(to[c]); done.append([int(x), int(y), c, to[c]])
    idle = np.where(H[..., 3:] > 0, H, B)
    for n, im in (('idle', idle), ('head', H), ('body', B)): Image.fromarray(im).save(OUT / f'{n}-{d}.png')
    return done

if __name__ == '__main__':
    r = {d: clean(d) for d in ('se', 'ne')}
    (HERE / 'clean.json').write_text(json.dumps(r) + '\n', encoding='utf8', newline='\n')
    print({d: len(v) for d, v in r.items()})
