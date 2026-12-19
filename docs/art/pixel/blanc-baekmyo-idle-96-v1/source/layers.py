"""Blanc: Baekmyo idle V1, step 3: which sheet cells belong to the head layer.
Head = everything above the chin line (hair, buns, antlers, hairpins, ribbons, face), plus the chin line itself and the
tips of the long side locks that hang below it. The fan, the brush and the hand holding it reach above the chin, and
the white frills share the hair's colours, so these are split with boxes (sheet cells x0, y0, x1, y1, inclusive):
  CUT  - cells that are not hair coloured inside these boxes stay in the body (fan, brush, hand, collar)
  ADD  - cells of the named colours (hair or skin) inside these boxes below the chin line join the head."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
NECK = 75                 # sheet row of the chin line on both views: rows above it are head
HAIR = {'faf9f6', 'eae9eb', 'd9d4dc', 'c7c1ce', 'b7afc0', 'aaa2b6', '9a90a7', '8f8197', '735d6f', '7f748e', '6c617b', '5f536c',
        '51465f'}         # the hair and its outline
SKIN = {'fde9da', 'fcdac9', 'f9c9b9', 'edb4a5', 'e4a193', 'cc9993', 'c78078', 'd87674', 'ef8f89', 'b56364', '904b4a', '8b5255', '7b3d3e',
        '673839', '4e2630'}
CUT = {'se': [(18, 63, 45, 74), (46, 64, 54, 74), (90, 70, 112, 74)],
       'ne': [(209, 63, 237, 74), (143, 70, 166, 74), (177, 74, 186, 74)]}
ADD = {'se': [(HAIR, 50, 75, 57, 76), (HAIR, 52, 77, 58, 77), (HAIR, 55, 78, 59, 79), (HAIR, 85, 75, 96, 79), (SKIN, 70, 75, 80, 75)],
       'ne': [(HAIR, 163, 75, 169, 78), (HAIR, 200, 75, 207, 79), (SKIN, 187, 75, 197, 76)]}

def head(d):
    a = np.array(Image.open(HERE / f'quant-{d}.png').convert('RGBA'))
    xa, ya, _, _ = json.loads((HERE / 'sample.json').read_text(encoding='utf8'))[d]['cells']
    op = a[..., 3] > 0
    hexes = np.array(['%02x%02x%02x' % tuple(p) for p in a[..., :3].reshape(-1, 3)]).reshape(op.shape)
    row, col = np.mgrid[:op.shape[0], :op.shape[1]]; row += ya; col += xa
    box = lambda x0, y0, x1, y1: (col >= x0) & (col <= x1) & (row >= y0) & (row <= y1)
    m = op & (row < NECK)
    for b in CUT[d]: m &= ~(box(*b) & ~np.isin(hexes, list(HAIR)))
    for names, *b in ADD[d]: m |= op & box(*b) & np.isin(hexes, list(names))
    return a, m, (xa, ya)
