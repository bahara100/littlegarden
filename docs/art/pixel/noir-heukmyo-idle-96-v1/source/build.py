"""Noir: Heukmyo idle V1, step 4: fit the sheet figure (118 rows with the bun, about 1.35x our cast) to the 96px body
on the 128px canvas: neck to sole 40 rows like the other characters (neck row 74, soles on row 114).
Same method as Ludmilla, Mica and Blanc: whole rows and columns are taken out, so no pixels are mixed and every pixel
left is a pixel of the sheet, in order.
  - Rows are the same for both views, so head, shoulders, belt and hem stay level between front and back (ROWS, picked
    by eye out of several tries): 12 above the chin line, 16 below it. 113+114 and 119+120 go as pairs so that the
    checked sleeve pattern and the boot laces keep alternating. Rows 52-54 (the sad eyebrows the user asked for)
    and 91-95 (gold bow) all stay.
  - Columns are chosen per view, GAP apart, the ones that look most like a neighbour. KEEP boxes (eyes, mouth, pins)
    count KEEP_W times; LOCK_COLS (eyes with their white catchlight, mouth corners, hairpin chain, skirt tassels,
    outer outlines) always stay and TAKE_COLS always go.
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
ROWS = [14, 18, 23, 30, 34, 38, 41, 45, 49, 56, 61, 68, 78, 82, 85, 88, 90, 96, 98, 101, 104, 109, 113, 114, 119, 120, 123, 126]   # sheet rows taken out
COLS, GAP = 18, (3, 7)     # columns taken out per view
LOCK_COLS = {'se': (34, 42, 70, 71, 74, 75, 76, 77, 78, 79, 81, 85, 90, 93, 94, 95, 107, 108, 109), 'ne': (145, 146, 168, 169, 170, 176, 177, 178, 189, 211, 212)}   # never taken out
TAKE_COLS = {'se': (73, 106), 'ne': ()}   # always taken out
KEEP_W = 5
KEEP = {'se': [(68, 57, 79, 64), (90, 57, 96, 64), (80, 68, 86, 71), (39, 24, 46, 51)], 'ne': []}   # sheet cells x0, y0, x1, y1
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
        for c in TAKE_COLS[d]: ccost[c - layers.head(d)[2][0]] = -1e6
        cols = choose(ccost, COLS, 1, a.shape[1] - 2)
        xa = json.loads((HERE / 'sample.json').read_text(encoding='utf8'))[d]['cells'][0]
        cut = lambda m: np.delete(np.delete(m, rows, 0), cols, 1)
        s, hd = cut(a), cut(head)
        top = SOLE + 1 - len(s)
        assert top + neck - above == NECK, (top, neck)
        b = np.zeros((128, 128), bool); im = np.array(Image.open(ART / BASE[d][0]).convert('RGBA'))[..., 3] > 0
        x, y = BASE[d][1]; b[y:y + im.shape[0], x:x + im.shape[1]] = im
        legs = b[104:SOLE + 1]; mine = (s[104 - top:, :, 3] > 0) & ~hd[104 - top:]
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
