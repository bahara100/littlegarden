"""Neon: Vision Eye idle V1, step 1: read the pixel sheet back into its cells.
The sheet (source-pixel-sd.webp, 1152x864, front SE on the left, back NE on the right) is a 400x300 dot
picture blown up 2.88x (the edge spacing peaks at 2.88 px on both axes). With cells starting at (0,0)
71% of the cells inside the figures are flat, as good as any other phase. A cell is 2 or 3 pixels wide,
so it takes the per-channel median of the pixels lying wholly inside it (away from the edge smear).
The background is the near-white colour connected to the sheet border, so the white shirt, socks and
cuffs inside the outline stay. Writes sampled-{se,ne}.png (cropped to each figure, soles on the last
row) and sample.json."""
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
CELL = 2.88
FIGURES = {'se': (60, 500), 'ne': (650, 1090)}   # sheet x ranges of the front and back figures

def sample():
    src = np.array(Image.open(HERE / 'source-pixel-sd.webp').convert('RGB')).astype(int)
    ny, nx = int(round(src.shape[0] / CELL)), int(round(src.shape[1] / CELL))
    med = np.zeros((ny, nx, 3), np.uint8)
    for j in range(ny):
        y0, y1 = math.ceil(j * CELL), min(src.shape[0], math.floor((j + 1) * CELL))
        if y1 <= y0: y1 = y0 + 1
        for i in range(nx):
            x0, x1 = math.ceil(i * CELL), min(src.shape[1], math.floor((i + 1) * CELL))
            if x1 <= x0: x1 = x0 + 1
            med[j, i] = np.median(src[y0:y1, x0:x1].reshape(-1, 3), axis=0).round()
    light = (med.astype(int).min(2) > 225) & (np.ptp(med.astype(int), axis=2) < 25)
    lab, _ = ndimage.label(light)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    fig = ~bg
    lab2, _ = ndimage.label(fig)
    info = {'cell': CELL, 'grid': [nx, ny]}
    for d, (x0, x1) in FIGURES.items():
        a, b = int(x0 // CELL), int(x1 // CELL) + 1
        part = np.zeros_like(fig); part[:, a:b] = fig[:, a:b]
        sizes = ndimage.sum(part, lab2, range(lab2.max() + 1)); keep = int(np.argmax(sizes))
        m = part & (lab2 == keep)
        ys, xs = np.nonzero(m)
        y0, y1, xa, xb = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        out = np.zeros((y1 - y0, xb - xa, 4), np.uint8)
        out[..., :3] = med[y0:y1, xa:xb]; out[..., 3] = m[y0:y1, xa:xb] * 255
        Image.fromarray(out).save(HERE / f'sampled-{d}.png')
        info[d] = {'cells': [int(xa), int(y0), int(xb), int(y1)], 'size': [int(xb - xa), int(y1 - y0)],
                   'droppedSpecks': int((part & ~m)[y0:y1, xa:xb].sum())}
    (HERE / 'sample.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__': sample()
