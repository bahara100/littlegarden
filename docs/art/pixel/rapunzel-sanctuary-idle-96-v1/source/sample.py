"""Rapunzel: Sanctuary idle V1, step 1: read the pixel sheet back into its cells.
The sheet (source-pixel-sd.webp, 1344x756, front SE on the left, back NE on the right) is a 256x144 dot
picture blown up 5.25x (the edge spacing peaks at 5.25 px on both axes). With cells starting at (0,0)
95.5% of the cells inside the figures are flat. A cell is 5 or 6 pixels wide, so it takes the per-channel
median of the pixels lying wholly inside it (away from the edge smear).
The background is the near-white colour connected to the sheet border, so the white veil and cape inside
the outline stay. The sheet's background also shows through the halo, above the hood (user: “앞을 볼때 정지
자세에서 머리의 노란링 가운데는 흰색인거같은데 투명인거야 흰색인거야?”; the Gemini 4-view on black shows
black there): that white is cut off from the border by the ring, so it is found on its own, as a closed
patch of near-white of at least HOLE_MIN cells, background-white itself (every channel of its mean 250 or
more, the hood and cape are greyer) and touching more halo gold than anything else around it. It is one
patch per view (152 cells front, 147 back). The small cream highlights inside the gold ring stay.
Unlike Neon, a figure keeps every piece of at least MIN_PIECE cells, not only the biggest one, in case the
halo floats above the hood (here it touches the hood, so each view is one piece). Writes sampled-{se,ne}.png
(cropped to each figure, soles on the last row) and sample.json."""
import colorsys
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
CELL = 5.25
FIGURES = {'se': (150, 660), 'ne': (690, 1200)}   # sheet x ranges of the front and back figures
MIN_PIECE = 6
HOLE_MIN = 20

def halo_gold(c):
    r, g, b = (int(v) for v in c)
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    return 20 / 360 <= h <= 55 / 360 and s > .2 and v > .55

def halo_holes(med, light, bg):
    lab, n = ndimage.label(light & ~bg)
    holes = np.zeros_like(bg)
    for k in range(1, n + 1):
        m = lab == k
        if m.sum() < HOLE_MIN or med[m].astype(int).mean(0).min() < 250: continue
        ring = ndimage.binary_dilation(m) & ~m
        gold = sum(halo_gold(med[y, x]) for y, x in zip(*np.nonzero(ring)))
        if 2 * gold > ring.sum(): holes |= m
    return holes

def sample():
    src = np.array(Image.open(HERE / 'source-pixel-sd.webp').convert('RGB')).astype(int)
    ny, nx = int(round(src.shape[0] / CELL)), int(round(src.shape[1] / CELL))
    med = np.zeros((ny, nx, 3), np.uint8)
    for j in range(ny):
        y0, y1 = math.ceil(j * CELL + .5), min(src.shape[0], math.floor((j + 1) * CELL - .5))
        if y1 <= y0: y1 = y0 + 1
        for i in range(nx):
            x0, x1 = math.ceil(i * CELL + .5), min(src.shape[1], math.floor((i + 1) * CELL - .5))
            if x1 <= x0: x1 = x0 + 1
            med[j, i] = np.median(src[y0:y1, x0:x1].reshape(-1, 3), axis=0).round()
    light = (med.astype(int).min(2) > 225) & (np.ptp(med.astype(int), axis=2) < 25)
    lab, _ = ndimage.label(light)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    holes = halo_holes(med, light, bg)
    bg |= holes
    fig = ~bg
    lab2, n2 = ndimage.label(fig)
    info = {'cell': CELL, 'grid': [nx, ny]}
    for d, (x0, x1) in FIGURES.items():
        a, b = int(x0 // CELL), int(x1 // CELL) + 1
        part = np.zeros_like(fig); part[:, a:b] = fig[:, a:b]
        sizes = ndimage.sum(part, lab2, range(n2 + 1))
        keep = [k for k in range(1, n2 + 1) if sizes[k] >= MIN_PIECE]
        m = part & np.isin(lab2, keep)
        ys, xs = np.nonzero(m)
        y0, y1, xa, xb = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        out = np.zeros((y1 - y0, xb - xa, 4), np.uint8)
        out[..., :3] = med[y0:y1, xa:xb]; out[..., 3] = m[y0:y1, xa:xb] * 255
        Image.fromarray(out).save(HERE / f'sampled-{d}.png')
        info[d] = {'cells': [int(xa), int(y0), int(xb), int(y1)], 'size': [int(xb - xa), int(y1 - y0)],
                   'pieces': [int(sizes[k]) for k in keep], 'droppedSpecks': int((part & ~m)[y0:y1, xa:xb].sum()),
                   'haloHole': int(holes[:, a:b].sum())}
    # the hole's colours, for palette.py (see there)
    hc, hn = np.unique(med[holes].reshape(-1, 3), axis=0, return_counts=True)
    info['haloHoleColours'] = [['%02x%02x%02x' % tuple(c), int(n)] for c, n in zip(hc, hn)]
    (HERE / 'sample.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__': sample()
