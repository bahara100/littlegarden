"""Ludmilla: Winter Owner idle V1, step 4: fit the sheet figure (99 rows, about 1.2x our cast) to the 96px body on
the 128px canvas: neck to sole 40 rows like Rapi V3, Anis, Neon and Rapunzel (neck row 74, soles on row 114).
The sheet is so close to our size that only every sixth row and column has to go, so this does not mix pixels at
all: it takes whole rows and columns out, the ones that look most like a neighbour, spaced GAP apart. Every pixel
left is a pixel of the sheet, in order. Next to the vote shrink of Rapunzel V1 the outlines stay one pixel and
unbroken, both eyes keep their white catchlight, the lantern keeps its shape and the kimono its dot pattern.
  - Rows are the same for both views, so head, shoulders, lantern and hem stay level between front and back: eight
    above the chin line and eight below it (ROWS). The head rows are the automatic choice (the cost function below
    on both views, with the rows of the eyes' catchlights, their bright red, the mouth and the belt kept). Below
    the chin that choice squeezed the lantern, so those rows were picked by eye out of four tries: these keep the
    lantern's stripes and both its charms, the sleeve bows and the shoe soles.
  - Columns are chosen per view, GAP apart. KEEP boxes (eyes, mouth, lantern charms) count KEEP_W times, so the 1-pixel marks in
    them stay, and LOCK_COLS (the belt's gold, the mouth) are never taken out.
  - x: each view moves by the dx where its legs overlap the legs of the 96px base (head 0.85) best.
  - Head and body layers come from layers.py, cut the same way; they are disjoint and add up to the idle.
Writes idle-{se,ne}.png, head-{se,ne}.png, body-{se,ne}.png and build.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import layers
from palette import to_lab

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ART = OUT.parent
NECK, SOLE = 74, 114
ROWS = [36, 40, 45, 50, 56, 61, 65, 75, 85, 89, 93, 97, 103, 109, 113, 121]   # sheet rows taken out
COLS, GAP = 12, (4, 10)                                                      # columns taken out per view
LOCK_COLS = {'se': (78, 79, 80, 81, 83, 84), 'ne': ()}
KEEP_W = 5
KEEP = {'se': [(66, 66, 77, 75), (87, 66, 96, 75), (78, 77, 85, 81), (47, 117, 53, 128)], 'ne': [(203, 117, 209, 128)]}   # sheet cells x0, y0, x1, y1
BASE = {'se': ('garden-body-head85-v1/idle-se.png', (16, 24)), 'ne': ('garden-body-head85-v1/idle-ne.png', (16, 26))}

def lab(a):
    l = to_lab(a[..., :3].astype(float)); l[a[..., 3] == 0] = (-60, 0, 0); return l

def costs(a, w):
    """Cost of taking out each row of a: how much it differs from the more similar of its two neighbours."""
    L = lab(a); d = np.minimum(np.linalg.norm(np.diff(L, axis=0), axis=2), 40)
    c = np.full(len(a), 1e9)
    for i in range(1, len(a) - 1):
        c[i] = min((d[i - 1] * w[i]).sum(), (d[i] * w[i]).sum())
    return c

def choose(cost, n, first, last):
    """n indexes in first..last, GAP apart (and no further than GAP from either end), with the smallest total cost."""
    lo, hi = GAP
    best = {(1, i): (cost[i], None) for i in range(first, min(first + hi, last + 1))}
    for k in range(2, n + 1):
        for i in range(first, last + 1):
            c = [(best[k - 1, i - g][0] + cost[i], i - g) for g in range(lo, hi + 1) if (k - 1, i - g) in best]
            if c: best[k, i] = min(c)
    i = min((i for i in range(last - hi + 1, last + 1) if (n, i) in best), key=lambda i: best[n, i][0])
    out = []
    for k in range(n, 0, -1): out.append(i); i = best[k, i][1]
    return sorted(out)

def build():
    info = {}; figs = {}
    for d in ('se', 'ne'):
        a, head, (xa, ya) = layers.head(d)
        w = np.ones(a.shape[:2])
        for x0, y0, x1, y1 in KEEP[d]: w[y0 - ya:y1 - ya + 1, x0 - xa:x1 - xa + 1] = KEEP_W
        figs[d] = (a, head, w, ya)
    assert figs['se'][3] == figs['ne'][3] and len(figs['se'][0]) == len(figs['ne'][0])
    ya = figs['se'][3]; neck = layers.NECK - ya
    rows = [r - ya for r in ROWS]; above = sum(r < neck for r in rows)
    info['rows'] = ROWS
    for d, (a, head, w, _) in figs.items():
        ccost = costs(a.transpose(1, 0, 2), w.T)
        for c in LOCK_COLS[d]: ccost[c - layers.head(d)[2][0]] = 1e9
        cols = choose(ccost, COLS, 1, a.shape[1] - 2)
        cut = lambda m: np.delete(np.delete(m, rows, 0), cols, 1)
        s, hd = cut(a), cut(head)
        top = SOLE + 1 - len(s)
        assert top + neck - above == NECK, (top, neck)
        b = np.zeros((128, 128), bool); im = np.array(Image.open(ART / BASE[d][0]).convert('RGBA'))[..., 3] > 0
        x, y = BASE[d][1]; b[y:y + im.shape[0], x:x + im.shape[1]] = im
        legs = b[104:SOLE + 1]; mine = (s[104 - top:, :, 3] > 0) & ~hd[104 - top:]
        # the lantern charm hangs beside the legs: leave it out of the overlap
        mine = mine.copy()
        xa = json.loads((HERE / 'sample.json').read_text(encoding='utf8'))[d]['cells'][0]
        keepcol = np.delete(np.arange(a.shape[1]), cols) + xa
        mine[:, (keepcol >= 200) if d == 'ne' else (keepcol <= 54)] = False
        def score(x0):
            p = np.zeros_like(legs); p[:, x0:x0 + s.shape[1]] = mine
            return (p & legs).sum() - .5 * (p & ~legs).sum()
        x0 = max(range(0, 129 - s.shape[1]), key=score)
        idle = np.zeros((128, 128, 4), np.uint8); hm = np.zeros((128, 128), bool)
        idle[top:SOLE + 1, x0:x0 + s.shape[1]] = s; hm[top:SOLE + 1, x0:x0 + s.shape[1]] = hd
        H, B = idle.copy(), idle.copy(); H[~hm] = 0; B[hm] = 0
        for n, im in (('idle', idle), ('head', H), ('body', B)): Image.fromarray(im).save(OUT / f'{n}-{d}.png')
        ys, xs = np.nonzero(idle[..., 3])
        info[d] = {'columns': [int(c) + xa for c in cols], 'x0': int(x0), 'top': int(ys.min()), 'sole': int(ys.max()),
                   'left': int(xs.min()), 'right': int(xs.max()), 'colours': len(np.unique(idle[idle[..., 3] > 0], axis=0))}
    (HERE / 'build.json').write_text(json.dumps(info, indent=1, default=int) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__': build()
