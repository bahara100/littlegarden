"""Anis: Star idle V1, step 1: read the Gemini sheet back into its pixels.
The sheet (source-gemini-pixel-sd.webp, 1152x864) is a 256x192 dot picture blown up 4.5x, so cell
edges fall on whole and half pixels by turns. With cells starting at (0,0) 72% of the cells inside the
figures are flat, against 66% or less for any other phase. Each cell takes the per-channel median of its
inner 2x2 pixels (away from the edge smear). The background is the near-white colour connected to the
sheet border, so the white top, socks and shoes inside the outline stay. Writes sampled-{se,ne}.png
(cropped to each figure, soles on the last row) and sample.json."""
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
CELL = 4.5
FIGURES = {'se': (148, 545), 'ne': (625, 1009)}   # sheet x ranges of the front and back figures

def sample():
    src = np.array(Image.open(HERE / 'source-gemini-pixel-sd.webp').convert('RGB')).astype(int)
    ny, nx = int(src.shape[0] // CELL), int(src.shape[1] // CELL)
    med = np.zeros((ny, nx, 3), np.uint8)
    for j in range(ny):
        y0 = math.ceil(j * CELL) + 1
        for i in range(nx):
            x0 = math.ceil(i * CELL) + 1
            med[j, i] = np.median(src[y0:y0 + 2, x0:x0 + 2].reshape(4, 3), axis=0).round()
    light = (med.astype(int).min(2) > 225) & (np.ptp(med.astype(int), axis=2) < 25)
    lab, _ = ndimage.label(light)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    fig = ~bg
    lab2, _ = ndimage.label(fig)
    info = {'cell': CELL}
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
