"""128px idle base V1: the 96px idle bases enlarged the same way as the approved 128px walk base V2
(garden-body-walk-128-v2): nearest-neighbour, front 96->115px, rear body 96->98px with the rear head
96->115px so both heads match, then the doubled 1px lines are thinned. No pixel is redrawn.
Placement: the neck lands on the Snow White idle neck column used by the walk base
(frames.json targets: SE x65, NE x66) and the lowest sole on row 114."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ART = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / 'garden-body-walk-128-v2' / 'source'))
import scale as walk
from scale import index_map, thin, HEAD_SIZE  # same enlargement and thinning as the walk base

# The front idle base V2 has its own 19-colour palette; its outline colours join the walk's line set.
walk.LINE |= {0x39223b, 0x50334c}

SOURCES = {  # size, source file, neck row (first row of the neck under the head outline), head cut row
    'se': (115, ART / 'garden-body-base-v2' / 'base-idle-se.png', 52, None),
    'ne': (98, ART / 'garden-friends-base-walk-v2' / 'base-idle-ne.png', 50, 47),
}
NECK_X = {'se': 65, 'ne': 66}
LOWEST = 114

def skin(a):
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    return (a[..., 3] > 0) & (r >= 240) & (g >= 160) & (b >= 120)

def neck_centre(src, row):
    xs = np.nonzero(skin(src[row:row + 1, 38:62])[0])[0] + 38
    return (xs.min() + xs.max() + 1) / 2

def build():
    report = {}
    for d, (size, file, neck_row, cut) in SOURCES.items():
        src = np.array(Image.open(file).convert('RGBA'))
        rows = cols = index_map(96, size)
        big = src[rows][:, cols]
        thinned = thin(src, big, rows, cols)
        lowest_src = int(np.nonzero(src[..., 3].any(1))[0].max())
        oy = LOWEST - int(np.nonzero(rows == lowest_src)[0].max())
        cx = neck_centre(src, neck_row)
        ox = int(round(NECK_X[d] + 0.5 - cx * size / 96))
        canvas = np.zeros((128, 128, 4), np.uint8)
        raw = np.zeros_like(canvas)
        canvas[oy:oy + size, ox:ox + size] = thinned
        raw[oy:oy + size, ox:ox + size] = big
        info = {'size': size, 'offset': [ox, oy], 'neckCentre96': cx}
        if cut is not None:
            # Rear head: cut above the neck, enlarge to the front's scale, keep its bottom row and the neck column.
            head = src.copy(); head[cut + 1:] = 0
            assert ndi.label(head[..., 3] > 0, np.ones((3, 3)))[1] == 1, 'head above the cut must be one piece'
            hr = index_map(96, HEAD_SIZE)
            bigh = thin(head, head[hr][:, hr], hr, hr)
            hy = oy + int(np.nonzero(rows == cut)[0].max()) - int(np.nonzero(hr == cut)[0].max())
            hx = int(round(ox + cx * size / 96 - cx * HEAD_SIZE / 96))
            small = np.zeros((128, 128), bool)
            small[oy:oy + size][rows <= cut] = True
            small[:, :ox] = False; small[:, ox + size:] = False
            canvas[small] = 0
            for y, x in np.argwhere(bigh[..., 3] > 0):
                assert 0 <= hy + y < 128 and 0 <= hx + x < 128, 'rear head leaves the canvas'
                canvas[hy + y, hx + x] = bigh[y, x]
            info['head'] = {'cut': cut, 'size': HEAD_SIZE, 'offset': [hx, hy]}
        else:
            assert (canvas[..., 3] == raw[..., 3]).all()  # thinning keeps the silhouette
        assert np.nonzero(canvas[..., 3].any(1))[0].max() == LOWEST
        (OUT / 'raw-scaled').mkdir(exist_ok=True)
        Image.fromarray(raw).save(OUT / 'raw-scaled' / f'{d}.png')
        Image.fromarray(canvas).save(OUT / f'base-{d}.png')
        info['changedFromRaw'] = int((canvas != raw).any(axis=2).sum())
        report[d] = info
    (OUT / 'source' / 'placement.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(report)

if __name__ == '__main__':
    build()
