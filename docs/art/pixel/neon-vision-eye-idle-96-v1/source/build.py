"""Neon: Vision Eye idle V1, step 4: fit the sheet figure (264 rows, about 2.8x our cast) to the 96px body
on the 128px canvas, the same way as Anis, Rapi V3 and Snow White at 96: head and body are shrunk separately
around the neck point with the line-keeping shrink of shrink_line.py (only existing colours).
  - Neck: sheet row 151 on both views (chin line on the front); soles on sheet rows 282-283 (counted
    from 282 so the shoe bottoms win the vote on canvas row 114).
  - Body (everything that is not head) is shrunk BODY_SCALE so neck to sole is 40 rows, like Rapi V3
    (neck row 74, soles on row 114).
  - Head (hat, face and everything above the neck plus the lilac hair hanging below it, connected to the
    head, down to HANG rows under the neck; on the front the choker, collar and shirt columns are never
    hair) is shrunk HEAD_SCALE (argument).
  - x: both views shrink around their neck centre (NECK_X), then move by the dx where the front legs
    overlap the 96px base legs best, so the two necks share a column.
  - Gaps inside the silhouette that the bigger hair used to cover take the most common colour of their
    body neighbours (body layer). Head and body layers are disjoint and add up to the idle.
Writes idle-{se,ne}.png, head-{se,ne}.png, body-{se,ne}.png and build.json."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from shrink_line import shrink_line

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ART = OUT.parent
SOLE, NECK = 114, 74
SHEET_NECK, SHEET_SOLE = 151, 282                 # the two sole rows 282-283 land on canvas row 114
HANG = 18
NECK_X = {'se': 82, 'ne': 61}                      # neck centre column in the sampled crops (choker pendant / coat seam)
BODY_SCALE = (SOLE - NECK) / (SHEET_SOLE - SHEET_NECK)
HEAD_SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
CHEST = {'se': (60, 112), 'ne': None}   # sampled-x columns that are choker / collar / shirt on the front
BASE = {'se': (ART / 'garden-body-head85-v1' / 'idle-se.png', (16, 24)),
        'ne': (ART / 'garden-body-head85-v1' / 'idle-ne.png', (16, 26))}

def hairish(rgb):
    """Lilac hair and its dark purple outline: hue 275..300 with a little colour (saturation >= .065), not the
    near-grey black coat (saturation <= .09 at hue 270..278) or the white shirt (saturation .03)."""
    c = rgb[..., :3].astype(float) / 255
    mx, mn = c.max(2), c.min(2); d = np.where(mx - mn == 0, 1, mx - mn)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx == 0, 0, (mx - mn) / np.where(mx == 0, 1, mx))
    return (h >= 275) & (h <= 300) & (s >= 0.065) & (mx >= 0.28) & (mx - mn > 0)

def base_legs(d):
    c = np.zeros((128, 128), bool)
    b = np.array(Image.open(BASE[d][0]).convert('RGBA'))[..., 3] > 0
    x, y = BASE[d][1]; c[y:y + b.shape[0], x:x + b.shape[1]] = b
    c[:96] = False
    return c

def fit(d, nx):
    s = np.array(Image.open(HERE / f'quant-{d}.png').convert('RGBA'))
    info = json.load(open(HERE / 'sample.json'))[d]
    y0 = info['cells'][1]
    neck_y = SHEET_NECK - y0                          # neck row inside the sampled crop
    op = s[..., 3] > 0
    rows = np.arange(s.shape[0])[:, None]
    hair = op & hairish(s)
    if CHEST[d]: hair[:, CHEST[d][0]:CHEST[d][1]] = False
    seed = op & (rows < neck_y)
    allow = seed | (hair & (rows >= neck_y) & (rows < neck_y + HANG))
    lab, _ = ndimage.label(allow)
    head = np.isin(lab, np.unique(lab[seed])) & allow
    hd = s.copy(); hd[~head] = 0
    bd = s.copy(); bd[head] = 0
    anchor = (nx, neck_y)
    H = shrink_line(hd, HEAD_SCALE, anchor, (64, NECK))
    B = shrink_line(bd, BODY_SCALE, anchor, (64, NECK))
    return H, B, head

def place(a, dx):
    out = np.zeros_like(a)
    if dx >= 0: out[:, dx:] = a[:, :128 - dx]
    else: out[:, :dx] = a[:, -dx:]
    return out

def build():
    info = {'bodyScale': round(BODY_SCALE, 4), 'headScale': round(HEAD_SCALE, 4)}
    for d in ('se', 'ne'):
        H, B, head = fit(d, NECK_X[d] + 0.5)
        legs = base_legs('se' if d == 'se' else 'ne')
        if d == 'se':
            best = max(range(-12, 13), key=lambda dx: (place(B, dx)[..., 3][96:] > 0)[legs[96:]].sum()
                       - 0.5 * ((place(B, dx)[..., 3][96:] > 0) & ~legs[96:]).sum())
            info['dx'] = best
        dx = info['dx'] if d == 'ne' else best
        H, B = place(H, dx), place(B, dx)
        B[H[..., 3] > 0] = 0
        op = (H[..., 3] > 0) | (B[..., 3] > 0)
        holes = ndimage.binary_fill_holes(op) & ~op
        todo = set(zip(*np.nonzero(holes)))
        while todo:
            done = []
            for y, x in todo:
                votes = {}
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        if (a or b) and B[y + a, x + b, 3]:
                            k = tuple(B[y + a, x + b, :3]); votes[k] = votes.get(k, 0) + (2 if a == 0 or b == 0 else 1)
                if votes: done.append((y, x, max(votes, key=votes.get)))
            if not done:
                for y, x in todo:
                    k = tuple(H[y - 1, x, :3]) if H[y - 1, x, 3] else (0x2a, 0x27, 0x2e)
                    B[y, x] = (*k, 255)
                break
            for y, x, k in done: B[y, x] = (*k, 255); todo.discard((y, x))
        idle = B.copy(); m = H[..., 3] > 0; idle[m] = H[m]
        Image.fromarray(idle).save(OUT / f'idle-{d}.png')
        Image.fromarray(H).save(OUT / f'head-{d}.png')
        Image.fromarray(B).save(OUT / f'body-{d}.png')
        ys, xs = np.nonzero(idle[..., 3])
        info[d] = {'top': int(ys.min()), 'sole': int(ys.max()), 'width': int(xs.max() - xs.min() + 1),
                   'headWidth': int(np.ptp(np.nonzero(H[..., 3])[1]) + 1), 'gapsFilled': int(holes.sum()),
                   'headPixelsSource': int(head.sum())}
    (HERE / 'build.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__': build()
