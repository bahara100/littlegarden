"""Mica: Snow Buddy idle V1, step 3: which sheet cells belong to the head layer.
Head = everything above the chin line (hair, face, headband and its gold pin), plus the long hair hanging below it:
the cells in a hair colour joined to the hair above, and the dark outline touching them. The bucket, the gloves and
the raised finger share some of those colours or reach above the chin; they are named in CUT (sheet cell boxes)."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
NECK = 82                 # sheet row of the chin line (front); the same row on the back
HAIR = {'654c48', '614546', '624236', '543935', '52383c', '442c32', '553030', '906d65', '7f625a'}
EDGE = {'251a28', '2b222b', '39222c', '3f202c'}
HANG = {'se': 106, 'ne': 108}     # the hair ends above this sheet row
ADD = {'se': [], 'ne': []}        # x0, y0, x1, y1 (inclusive)
CUT = {'se': [(101, 79, 107, 86), (50, 94, 62, 102)], 'ne': [(187, 102, 190, 104), (151, 102, 154, 103), (151, 104, 163, 107)]}   # the raised finger, the bucket; the sash, the bucket

def head(d):
    a = np.array(Image.open(HERE / f'quant-{d}.png').convert('RGBA'))
    xa, ya, _, _ = json.loads((HERE / 'sample.json').read_text(encoding='utf8'))[d]['cells']
    op = a[..., 3] > 0
    hexes = np.array(['%02x%02x%02x' % tuple(p) for p in a[..., :3].reshape(-1, 3)]).reshape(op.shape)
    row = np.arange(op.shape[0])[:, None] + ya
    box = lambda bs: sum((np.pad(np.ones((y1 - y0 + 1, x1 - x0 + 1), int), ((y0 - ya, op.shape[0] - (y1 - ya) - 1),
                          (x0 - xa, op.shape[1] - (x1 - xa) - 1))) for x0, y0, x1, y1 in bs), np.zeros(op.shape, int)) > 0
    cut = box(CUT[d])
    seed = op & (row < NECK) & ~cut
    hair = op & np.isin(hexes, list(HAIR)) & (row >= NECK) & (row < HANG[d]) & ~cut
    lab, _ = ndimage.label(seed | hair, np.ones((3, 3)))
    m = np.isin(lab, np.unique(lab[seed])) & (seed | hair)
    edge = op & np.isin(hexes, list(EDGE)) & (row >= NECK) & (row < HANG[d]) & ~cut
    m |= edge & ndimage.binary_dilation(m, np.ones((3, 3)))
    m |= op & box(ADD[d])
    return a, m, (xa, ya)
