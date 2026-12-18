"""Rapi: Red Hood idle V3, step 1: read the Gemini sheet back into its pixels.
The sheet (source-gemini-pixel-sd.webp, 1024x1024) is drawn on a 4 px grid starting at (0,0): 94% of
the 4x4 cells inside the figures are flat, against 76% or less for any other cell size or phase.
Each cell takes the per-channel median of its inner 2x2 (away from compression smear at cell edges).
The background is the near-white colour connected to the sheet border, so the white shirt and collar
inside the outline stay. Writes sampled-{se,ne}.png (cropped to each figure, soles on the last row)
and sample.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
CELL = 4
FIGURES = {'se': (83, 441), 'ne': (567, 929)}   # sheet x ranges of the front and back figures

def sample():
    src = np.array(Image.open(HERE / 'source-gemini-pixel-sd.webp').convert('RGB')).astype(int)
    n = src.shape[0] // CELL
    cells = src[:n * CELL, :n * CELL].reshape(n, CELL, n, CELL, 3).transpose(0, 2, 1, 3, 4)
    med = np.median(cells[:, :, 1:3, 1:3].reshape(n, n, 4, 3), axis=2).round().astype(np.uint8)
    light = (med.astype(int).min(2) > 225) & (np.ptp(med.astype(int), axis=2) < 25)
    lab, _ = ndimage.label(light)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    fig = ~bg
    lab2, _ = ndimage.label(fig)
    info = {'cell': CELL}
    for d, (x0, x1) in FIGURES.items():
        a, b = x0 // CELL, x1 // CELL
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
    (HERE / 'sample.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8')
    print(info)

if __name__ == '__main__': sample()
