"""96px bases with a 0.85x head (user, 2026-12-18: “베이스모델의 머리 크기도 다 줄이자”; 0.95x first, then “더 줄여도 될꺼같은데” and picked 0.85x
and “bases only”: characters already made stay as they are).
For every approved 96px base frame (idle, walk, chair sit, fishing; front SE and back NE):
  - neck row: the narrowest opaque row between head and shoulders, counted only inside the head's
    columns (so the fishing rod does not count). Everything above it is the head.
  - the head is shrunk to SCALE around the top-centre of the neck with the detail-keeping vote shrink
    used for Snow White (../../snow-white-idle-96-v1/source/shrink.py; only existing colours). The neck,
    body, arms, legs and rod are untouched pixel for pixel.
  - the head outline is left as the shrink gives it (no extra edge rule): the bases' own outline style
    differs (the fishing heads have pale edges), so build.json reports the light silhouette-edge pixels
    of the head before and after instead of repainting them.
The approved originals are not changed; this folder is a new base set. Writes the motion PNGs, head/body
layer PNGs and build.json."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ART = OUT.parent
sys.path.insert(0, str(ART / 'snow-white-idle-96-v1' / 'source'))
from shrink import shrink

SCALE = .85
DARK = 200
SOURCES = {  # name: (approved file, frame size)
    'idle-se': ('garden-body-base-v2/base-idle-se.png', 96),
    'idle-ne': ('garden-friends-base-walk-v2/base-idle-ne.png', 96),
    'walk-se': ('garden-body-walk-se-v20/walk.png', 96),
    'walk-ne': ('garden-body-walk-ne-v8/walk.png', 96),
    'sit-se': ('garden-body-sit-friends-v1/sit-se.png', 96),
    'sit-ne': ('garden-body-sit-ne-v1/sit-ne.png', 96),
    'fishing-se': ('garden-body-fishing-v3/pose-se.png', 128),
    'fishing-ne': ('garden-body-fishing-v3/pose-ne.png', 128),
}

def neck(a):
    ys = np.nonzero(a.any(1))[0]; top = ys.min()
    cols = np.nonzero(a[top + 20])[0]; x0, x1 = cols.min(), cols.max()   # head columns, mid-skull
    best = min((a[y, x0:x1 + 1].sum(), y) for y in range(top + 30, top + 62))
    y = best[1]; xs = np.nonzero(a[y, x0:x1 + 1])[0] + x0
    return int(y), (xs.min() + xs.max() + 1) / 2

def light_edge(img, rows):
    op = img[..., 3] > 0; h, w = op.shape; n = 0
    for y, x in zip(*np.nonzero(op[:rows])):
        if img[y, x, :3].astype(int).sum() < DARK: continue
        if any(not (0 <= y + a < h and 0 <= x + b < w) or not op[y + a, x + b] for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0))): n += 1
    return n

def close_edge(head):
    op = head[..., 3] > 0; n = 0; h, w = op.shape
    snap = head.copy()
    for y, x in zip(*np.nonzero(op)):
        c = snap[y, x, :3].astype(int)
        if c.sum() < DARK: continue
        if all(0 <= y + a < h and 0 <= x + b < w and op[y + a, x + b] for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0))): continue
        votes = {}
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if (a or b) and 0 <= y + a < h and 0 <= x + b < w and op[y + a, x + b] and snap[y + a, x + b, :3].astype(int).sum() < DARK:
                    k = tuple(snap[y + a, x + b, :3]); votes[k] = votes.get(k, 0) + 1
        if votes: head[y, x, :3] = max(votes, key=votes.get); n += 1
    return n

def build():
    info = {}
    for name, (src, size) in SOURCES.items():
        sheet = np.array(Image.open(ART / src).convert('RGBA'))
        n = sheet.shape[1] // size
        outs, heads, bodies, frames = [], [], [], []
        for f in range(n):
            fr = sheet[:, f * size:(f + 1) * size]
            a = fr[..., 3] > 0
            ny, nx = neck(a)
            head = fr.copy(); head[ny:] = 0
            body = fr.copy(); body[:ny] = 0
            pad = np.zeros((128, 128, 4), np.uint8); off = (128 - size) // 2
            pad[off:off + size, off:off + size] = head
            small = shrink(pad, SCALE, (nx + off, ny + off), (nx + off, ny + off), detail=True)[off:off + size, off:off + size]
            small[ny:] = 0
            out = body.copy(); m = small[..., 3] > 0; out[m] = small[m]
            outs.append(out); heads.append(small); bodies.append(body)
            hw = lambda h: int(max((h[y, :, 3] > 0).sum() for y in range(ny)))
            frames.append({'neckRow': ny, 'neckX': nx, 'headWidth': [hw(head), hw(small)],
                           'headHeight': [int(ny - np.nonzero(a.any(1))[0].min()), int(ny - np.nonzero(m.any(1))[0].min())],
                           'lightHeadEdge': [light_edge(fr, ny), light_edge(out_ := np.where(small[..., 3:] > 0, small, body), ny)]})
        cat = lambda xs: np.concatenate(xs, 1)
        Image.fromarray(cat(outs)).save(OUT / f'{name}.png')
        Image.fromarray(cat(heads)).save(HERE / f'layer-{name}-head.png')
        Image.fromarray(cat(bodies)).save(HERE / f'layer-{name}-body.png')
        info[name] = {'source': src, 'frames': frames}
    (HERE / 'build.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8')
    for k, v in info.items(): print(k, [(f['neckRow'], f['headWidth'], f['headHeight'], f['lightHeadEdge']) for f in v['frames']])

if __name__ == '__main__': build()
