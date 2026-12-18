"""Rapunzel: Sanctuary idle V1, step 3: fit the sheet figure (120 rows, about 1.3x our cast) to the 96px body
on the 128px canvas, the same way as Anis and Rapi V3: head and body are shrunk around the neck point with
the detail-keeping vote shrink of snow-white-idle-96-v1/source/shrink.py (only existing colours). The sheet
is only 1.3x our size, so this is the shrink for it (Neon's line-keeping shrink is for sheets about 3x or
bigger): tried side by side, the line-keeping shrink let the dark outlines on both sides of the thin staff
win almost every pixel of the shaft across the black bodysuit, while the vote keeps the shaft, the cape
edges and the face clean.
  - Neck: sheet row 78 on both views (the chin line on the front, the hood's lower edge on the back); soles on
    sheet row 130, the last row of both views.
  - Body (everything that is not head) is shrunk BODY_SCALE so neck to sole is 40 rows, like Rapi V3, Anis
    and Neon (neck row 74, soles on row 114).
  - Head (halo, hood, horns, face and everything above the neck, plus the long blonde hair hanging below it
    and connected to it, down to HANG rows under the neck) is shrunk HEAD_SCALE (argument, default the body
    scale). The hair is found by its exact palette colours; its dark brown outline joins it where it touches
    the hair. With one scale (the default) the whole figure is shrunk in one pass and only split into the two
    layers afterwards: the hair below the neck winds between cape, hands and staff, and two scales would
    leave seams there.
  - The staff's ring head reaches above the neck (front right, back left). Inside STAFF the pixels that are
    not hair stay in the body, so the whole staff keeps one scale and stays in the hands.
  - x: each view shrinks around NECK_X, then moves by the dx where its legs overlap the legs of the 96px
    base (head 0.85) best.
  - Gaps inside the silhouette that the bigger parts used to cover take the most common colour of their
    body neighbours (body layer). A gap that is mostly a hole of the sheet itself (the background seen
    through the halo, which sample.py cuts out) stays clear. Head and body layers are disjoint and add up to
    the idle.
Writes idle-{se,ne}.png, head-{se,ne}.png, body-{se,ne}.png and build.json."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ART = OUT.parent
sys.path.insert(0, str(ART / 'snow-white-idle-96-v1' / 'source'))
from shrink import shrink

def shrink_vote(src, scale, s_anchor, d_anchor):   # the detail-keeping vote, see the note above
    return shrink(src, scale, s_anchor, d_anchor, detail=True)

SOLE, NECK = 114, 74
SHEET_NECK, SHEET_SOLE = 78, 130
HANG = 36
NECK_X = {'se': 46.5, 'ne': 44.5}                 # front: middle of the chin line; back: same offset from the legs
BODY_SCALE = (SOLE - NECK) / (SHEET_SOLE - SHEET_NECK)
HEAD_SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else BODY_SCALE
STAFF = {'se': (62, 86, 46, 72), 'ne': (0, 14, 48, 68)}   # x0, x1, y0, y1 in the sampled crop
HAIR = {'f5d6a8', 'd5a983', 'e8c096', 'fdedc9', 'd1a473', 'b5865c', 'bb8b6c', 'c89252', 'f5ce8e', 'fce2a6'}
HAIR_EDGE = {'92614d', '7e5448', 'a7765e', '5e3634'}
BASE = {'se': (ART / 'garden-body-head85-v1' / 'idle-se.png', (16, 24)),
        'ne': (ART / 'garden-body-head85-v1' / 'idle-ne.png', (16, 26))}

def colour_mask(a, names):
    hexes = np.array(['%02x%02x%02x' % tuple(p) for p in a[..., :3].reshape(-1, 3)]).reshape(a.shape[:2])
    return (a[..., 3] > 0) & np.isin(hexes, list(names))

def base_legs(d):
    c = np.zeros((128, 128), bool)
    b = np.array(Image.open(BASE[d][0]).convert('RGBA'))[..., 3] > 0
    x, y = BASE[d][1]; c[y:y + b.shape[0], x:x + b.shape[1]] = b
    c[:100] = False
    return c

def fit(d):
    s = np.array(Image.open(HERE / f'quant-{d}.png').convert('RGBA'))
    y0 = json.load(open(HERE / 'sample.json'))[d]['cells'][1]
    neck_y = SHEET_NECK - y0                          # neck row inside the sampled crop
    op = s[..., 3] > 0
    rows = np.arange(s.shape[0])[:, None]
    hair = colour_mask(s, HAIR)
    edge = colour_mask(s, HAIR_EDGE) & ndimage.binary_dilation(hair)
    hair |= edge
    x0, x1, sy0, sy1 = STAFF[d]
    staff = np.zeros_like(op); staff[sy0:sy1, x0:x1] = True; staff &= op & ~hair
    seed = op & (rows < neck_y) & ~staff
    allow = seed | (hair & (rows >= neck_y) & (rows < neck_y + HANG))
    lab, _ = ndimage.label(allow)
    head = np.isin(lab, np.unique(lab[seed])) & allow
    hd = s.copy(); hd[~head] = 0
    bd = s.copy(); bd[head] = 0
    anchor = (NECK_X[d], neck_y)
    if abs(HEAD_SCALE - BODY_SCALE) < 1e-6:
        # One scale: shrink the whole figure in one pass (no seam where hair, cape and staff meet), then give
        # each new pixel to the layer its source centre belongs to.
        W = shrink_vote(s, BODY_SCALE, anchor, (64, NECK))
        yy, xx = np.mgrid[0:128, 0:128]
        sx = np.floor(anchor[0] + (xx + .5 - 64) / BODY_SCALE).astype(int)
        sy = np.floor(anchor[1] + (yy + .5 - NECK) / BODY_SCALE).astype(int)
        inside = (sx >= 0) & (sx < s.shape[1]) & (sy >= 0) & (sy < s.shape[0])
        is_head = np.zeros((128, 128), bool)
        is_head[inside] = head[sy[inside], sx[inside]]
        H = W.copy(); H[~is_head] = 0
        B = W.copy(); B[is_head] = 0
        return H, B, head, sheet_holes(op, anchor)
    H = shrink_vote(hd, HEAD_SCALE, anchor, (64, NECK))
    B = shrink_vote(bd, BODY_SCALE, anchor, (64, NECK))
    return H, B, head, sheet_holes(op, anchor)

def sheet_holes(op, anchor):
    """Canvas pixels whose source centre (body scale) falls in a hole of the sheet's own silhouette."""
    hole = ndimage.binary_fill_holes(op) & ~op
    yy, xx = np.mgrid[0:128, 0:128]
    sx = np.floor(anchor[0] + (xx + .5 - 64) / BODY_SCALE).astype(int)
    sy = np.floor(anchor[1] + (yy + .5 - NECK) / BODY_SCALE).astype(int)
    inside = (sx >= 0) & (sx < op.shape[1]) & (sy >= 0) & (sy < op.shape[0])
    out = np.zeros((128, 128), bool)
    out[inside] = hole[sy[inside], sx[inside]]
    return out

def place(a, dx):
    out = np.zeros_like(a)
    if dx >= 0: out[:, dx:] = a[:, :128 - dx]
    else: out[:, :dx] = a[:, -dx:]
    return out

def build():
    info = {'bodyScale': round(BODY_SCALE, 4), 'headScale': round(HEAD_SCALE, 4)}
    for d in ('se', 'ne'):
        H, B, head, clear = fit(d)
        legs = base_legs(d)
        dx = max(range(-12, 13), key=lambda dx: (place(B, dx)[..., 3][100:] > 0)[legs[100:]].sum()
                 - 0.5 * ((place(B, dx)[..., 3][100:] > 0) & ~legs[100:]).sum())
        H, B = place(H, dx), place(B, dx)
        clear = place(clear[..., None].astype(np.uint8), dx)[..., 0] > 0
        B[H[..., 3] > 0] = 0
        op = (H[..., 3] > 0) | (B[..., 3] > 0)
        holes = ndimage.binary_fill_holes(op) & ~op
        lab, n = ndimage.label(holes)
        kept_clear = 0
        for k in range(1, n + 1):
            m = lab == k
            if 2 * (m & clear).sum() > m.sum(): holes &= ~m; kept_clear += int(m.sum())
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
                    k = tuple(H[y - 1, x, :3]) if H[y - 1, x, 3] else (0x2c, 0x27, 0x2e)
                    B[y, x] = (*k, 255)
                break
            for y, x, k in done: B[y, x] = (*k, 255); todo.discard((y, x))
        idle = B.copy(); m = H[..., 3] > 0; idle[m] = H[m]
        Image.fromarray(idle).save(OUT / f'idle-{d}.png')
        Image.fromarray(H).save(OUT / f'head-{d}.png')
        Image.fromarray(B).save(OUT / f'body-{d}.png')
        ys, xs = np.nonzero(idle[..., 3])
        info[d] = {'dx': dx, 'top': int(ys.min()), 'sole': int(ys.max()), 'width': int(xs.max() - xs.min() + 1),
                   'headWidth': int(np.ptp(np.nonzero(H[..., 3])[1]) + 1), 'gapsFilled': int(holes.sum()), 'sheetHoleKept': kept_clear,
                   'headPixelsSource': int(head.sum())}
    (HERE / 'build.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__': build()
