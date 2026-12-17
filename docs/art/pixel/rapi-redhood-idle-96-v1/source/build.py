"""Rapi: Red Hood idle on the 96px body, step 3: place on the 128px canvas and split head / body.
  - Canvas: 128x128 with the 96px base body where Scarlet and Snow White have it ((16,24) front,
    (16,26) back), soles on row 114. The drawing's x (35) is where its legs overlap the base legs best
    (front legs below row 95: 98% overlap).
  - Head layer: every pixel above NECK_ROW (beret, hair, face) plus the hair hanging below it: hair-red
    palette colours connected to the head. On the front the chest (x 60..77: collar, tie, lapels) is
    never hair. The body layer is the rest; the two layers are disjoint and add up to the idle.
  - Head size (user: “머리 크기가 홍련이나 스노우화이트에 비하면 커”): the whole head layer, hanging hair
    included, is shrunk to HEAD_SCALE around the chin point HEAD_ANCHOR with the detail-keeping vote
    shrink used for Snow White (snow-white-idle-96-v1/source/shrink.py; only existing colours). Hair
    width goes from 53 to 48 px, Snow White's is 47. Gaps inside the silhouette that the bigger hair
    used to cover take the most common colour of their body neighbours (body layer).
Writes idle-{se,ne}.png, head-{se,ne}.png, body-{se,ne}.png and build.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'snow-white-idle-96-v1' / 'source'))
from shrink import shrink

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
X, SOLE, NECK_ROW = 35, 114, 74
HEAD_SCALE, HEAD_ANCHOR = .9, (66, 74)
HAIR = {'ca423f', '912631', 'a62c34', '6a1b23', '55171e', '3e191f', '7d2127', '952428', '882936', 'b63334', 'e76d5e'}
CHEST = {'se': (60, 78), 'ne': None}
BASE_NECK = {'se': (67, 76), 'ne': (65, 76)}   # base idle neck point on this canvas (for motions)

def hair_colours(pal):
    """HAIR names colours of the first 45-colour palette (palette-45.json). With the 61-colour palette
    (user: “최대 64색으로”) a colour is hair when its nearest 45-palette colour (Lab) is hair."""
    from palette import to_lab
    old = json.load(open(HERE / 'palette-45.json'))['colours']
    if set(pal) == set(old): return HAIR
    f = lambda cs: to_lab(np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in cs], float))
    near = np.linalg.norm(f(pal)[:, None] - f(old)[None], axis=2).argmin(1)
    return {c for c, i in zip(pal, near) if old[i] in HAIR}

def build():
    pal = json.load(open(HERE / 'palette.json'))['colours']
    hair_hex = hair_colours(pal)
    info = {}
    for d in ('se', 'ne'):
        q = np.array(Image.open(HERE / f'quant-{d}.png'))
        h, w = q.shape[:2]
        c = np.zeros((128, 128, 4), np.uint8); c[SOLE + 1 - h:SOLE + 1, X:X + w] = q
        op = c[..., 3] > 0
        hex_ = np.array([['%02x%02x%02x' % tuple(p[:3]) for p in row] for row in c])
        hair = op & np.isin(hex_, list(hair_hex))
        if CHEST[d]: hair[:, CHEST[d][0]:CHEST[d][1]] = False
        rows = np.arange(128)[:, None]
        seed = op & (rows < NECK_ROW)
        allow = seed | (hair & (rows >= NECK_ROW))
        lab, _ = ndimage.label(allow)
        head = np.isin(lab, np.unique(lab[seed])) & allow
        hd = c.copy(); hd[~head] = 0
        bd = c.copy(); bd[head] = 0
        hd = shrink(hd, HEAD_SCALE, HEAD_ANCHOR, HEAD_ANCHOR, detail=True)
        op = (hd[..., 3] > 0) | (bd[..., 3] > 0)
        holes = ndimage.binary_fill_holes(op) & ~op & head
        todo = set(zip(*np.nonzero(holes)))
        while todo:
            done = []
            for y, x in todo:
                votes = {}
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        if (a or b) and bd[y + a, x + b, 3]:
                            k = tuple(bd[y + a, x + b, :3]); votes[k] = votes.get(k, 0) + (2 if a == 0 or b == 0 else 1)
                if votes: done.append((y, x, max(votes, key=votes.get)))
            assert done, 'unfillable gap'
            for y, x, k in done: bd[y, x] = (*k, 255); todo.discard((y, x))
        head = hd[..., 3] > 0; bd[head] = 0
        c = bd.copy(); c[head] = hd[head]
        Image.fromarray(c).save(OUT / f'idle-{d}.png')
        Image.fromarray(hd).save(OUT / f'head-{d}.png')
        Image.fromarray(bd).save(OUT / f'body-{d}.png')
        ys = np.nonzero(op.any(1))[0]
        info[d] = {'x': X, 'top': int(ys.min()), 'sole': int(ys.max()), 'headPixels': int(head.sum()),
                   'hangingHairPixels': int(head[NECK_ROW:].sum()), 'headScale': HEAD_SCALE, 'headAnchor': HEAD_ANCHOR, 'gapsFilled': int(holes.sum()), 'neckRow': NECK_ROW, 'baseNeck': BASE_NECK[d]}
    (HERE / 'build.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8')
    print(info)

if __name__ == '__main__': build()
