"""Ludmilla: Winter Owner idle V1, step 3: which sheet cells belong to the head layer.
Head = everything above the chin line (hair, face, butterfly), plus the long hair hanging below it: the cells in a
hair colour joined to the hair above, and the dark maroon outline touching them. Kimono white, skin and the stocking
brown share some of those colours, so what the colour rule gets wrong is named in ADD/CUT (sheet cell boxes).
Light cells closed in by the hair are its highlights and join it too."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
NECK = 82                 # sheet row of the chin line (front); the same row on the back
HAIR = {'f8e7cc', 'e9c8b4', 'd7b19e', 'cba291', 'bb9181', 'b08172', 'c2b1b1'}
EDGE = {'77494f', '5d303e', '8e635e', '684e56', '533c48', '402635'}
HANG = {'se': 101, 'ne': 106}     # the hair ends above this sheet row
ADD = {'se': [(83, 82, 88, 82)], 'ne': []}        # x0, y0, x1, y1 (inclusive): the chin line
CUT = {'se': [(54, 90, 55, 91), (97, 99, 97, 99)], 'ne': [(159, 101, 159, 101)]}   # glove outline

def head(d):
    a = np.array(Image.open(HERE / f'quant-{d}.png').convert('RGBA'))
    xa, ya, _, _ = json.loads((HERE / 'sample.json').read_text(encoding='utf8'))[d]['cells']
    op = a[..., 3] > 0
    hexes = np.array(['%02x%02x%02x' % tuple(p) for p in a[..., :3].reshape(-1, 3)]).reshape(op.shape)
    row = np.arange(op.shape[0])[:, None] + ya
    box = lambda bs: sum((np.pad(np.ones((y1 - y0 + 1, x1 - x0 + 1), int), ((y0 - ya, op.shape[0] - (y1 - ya) - 1),
                          (x0 - xa, op.shape[1] - (x1 - xa) - 1))) for x0, y0, x1, y1 in bs), np.zeros(op.shape, int)) > 0
    seed = op & (row < NECK)
    cut = box(CUT[d])
    hair = op & np.isin(hexes, list(HAIR)) & (row >= NECK) & (row < HANG[d]) & ~cut
    lab, _ = ndimage.label(seed | hair, np.ones((3, 3)))
    m = np.isin(lab, np.unique(lab[seed])) & (seed | hair)
    edge = op & np.isin(hexes, list(EDGE)) & (row >= NECK) & (row < HANG[d]) & ~cut
    m |= edge & ndimage.binary_dilation(m, np.ones((3, 3)))
    m |= op & ndimage.binary_fill_holes(m)
    m |= op & box(ADD[d])
    return a, m, (xa, ya)
