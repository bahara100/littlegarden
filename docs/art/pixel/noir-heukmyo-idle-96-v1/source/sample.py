"""Noir: Heukmyo idle V1, step 1: read the pixel sheet back into its cells.
The sheet (source-pixel-sd.webp, 2000x1125, front SE on the left, back NE on the right) is a 256x144 dot picture
blown up 7.8125x, cells starting at (0,0). Each cell takes the per-channel median of the pixels lying wholly inside
it (away from the edge smear).
The background is the near-white colour connected to the sheet border. It also shows through closed gaps (between
the locks and the collar, between hair strands, between fan and sleeve, between sleeves and waist). The white sleeve,
the collar, the fan ribs and the eyes are just as white, so those gaps are named one by one in GAPS (a cell inside each) and made transparent.
STRAY: single cells half mixed with the white background at an outline or inside a hair gap, also transparent.
Writes sampled-{se,ne}.png (cropped to each figure, soles on the last row) and sample.json."""
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
CELL = 7.8125
FIGURES = {'se': (30, 114), 'ne': (141, 226)}   # sheet cell columns of the front and back figures
MIN_PIECE = 6
GAPS = {'se': [(105, 58), (94, 71), (56, 82), (69, 89), (66, 95), (65, 97), (89, 92), (90, 94), (91, 97)],
        'ne': [(180, 22), (202, 57), (201, 58), (190, 74), (195, 82), (166, 94), (188, 92), (189, 94), (190, 97)]}   # a cell inside each enclosed patch
STRAY = {'se': [(104, 79), (97, 83), (69, 92), (67, 115), (101, 71), (101, 72), (101, 73)], 'ne': []}   # cells half mixed with the white background

def read():
    src = np.array(Image.open(HERE / 'source-pixel-sd.webp').convert('RGB')).astype(int)
    ny, nx = int(round(src.shape[0] / CELL)), int(round(src.shape[1] / CELL))
    med = np.zeros((ny, nx, 3), np.uint8)
    for j in range(ny):
        y0, y1 = math.ceil(j * CELL + 1), min(src.shape[0], math.floor((j + 1) * CELL - 1))
        for i in range(nx):
            x0, x1 = math.ceil(i * CELL + 1), min(src.shape[1], math.floor((i + 1) * CELL - 1))
            med[j, i] = np.median(src[y0:y1, x0:x1].reshape(-1, 3), axis=0).round()
    return med

def sample():
    med = read(); ny, nx = med.shape[:2]
    v = med.astype(int)
    light = (v.min(2) > 225) & (np.ptp(v, axis=2) < 25)
    lab, _ = ndimage.label(light)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    gaps = {}
    for d, cells in GAPS.items():
        for x, y in cells:
            assert light[y, x] and not bg[y, x], (d, x, y)
            m = lab == lab[y, x]; assert m.sum() < 110, (d, x, y, int(m.sum()))
            bg |= m; gaps[f'{d} {x},{y}'] = int(m.sum())
    for cells in STRAY.values():
        for x, y in cells: bg[y, x] = True
    fig = ~bg
    lab2, n2 = ndimage.label(fig, np.ones((3, 3)))
    info = {'cell': CELL, 'grid': [nx, ny], 'gaps': gaps}
    for d, (a, b) in FIGURES.items():
        part = np.zeros_like(fig); part[:, a:b] = fig[:, a:b]
        sizes = ndimage.sum(part, lab2, range(n2 + 1))
        keep = [k for k in range(1, n2 + 1) if sizes[k] >= MIN_PIECE]
        m = part & np.isin(lab2, keep)
        ys, xs = np.nonzero(m)
        y0, y1, xa, xb = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        out = np.zeros((y1 - y0, xb - xa, 4), np.uint8)
        out[..., :3] = med[y0:y1, xa:xb]; out[..., 3] = m[y0:y1, xa:xb] * 255; out[~m[y0:y1, xa:xb]] = 0
        Image.fromarray(out).save(HERE / f'sampled-{d}.png')
        info[d] = {'cells': [int(xa), int(y0), int(xb), int(y1)], 'size': [int(xb - xa), int(y1 - y0)],
                   'pieces': [int(sizes[k]) for k in keep], 'droppedSpecks': int((part & ~m)[y0:y1, xa:xb].sum())}
    (HERE / 'sample.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__': sample()
