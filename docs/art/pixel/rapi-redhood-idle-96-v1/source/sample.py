"""Rapi: Red Hood idle on the 96px body, step 1: read the Gemini pixel image back onto its own pixel grid.
source-gemini-pixel.webp (user's Gemini output, made with the 96px base shown to it) is a 4-direction
sheet drawn with ~5.48 screen pixels per art pixel. Each art cell takes the median colour of its inner
block; a cell is opaque when more than half of its block is opaque. Only SE and NE are read: in the sheet
SW and NW are mirrors of them, as in the game. The sheet's SE has the Gemini watermark (a grey sparkle)
over its right boot; SW is the same drawing mirrored without it, so that box is taken from the mirrored SW
(it lines up with SE cell for cell). Writes sampled-{se,ne}.png and sample.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
K = 5.48
FIGURE_X = {'se': 1078, 'ne': 374, 'sw': 737}   # left edge of each figure in the sheet
WATERMARK = (32, 84, 42, 95)   # x0, y0, x1, y1 on the cropped SE: right boot under the sparkle
TOP = 82

def grid(im, x0, y0, w=60, h=100):
    out = np.zeros((h, w, 4), np.uint8); noise = []
    for j in range(h):
        for i in range(w):
            ya, yb = int(round(y0 + j * K)), int(round(y0 + (j + 1) * K))
            xa, xb = int(round(x0 + i * K)), int(round(x0 + (i + 1) * K))
            if yb > im.shape[0] or xb > im.shape[1] or ya < 0 or xa < 0: continue
            blk = im[ya + 1:yb - 1, xa + 1:xb - 1]
            if blk.size == 0 or (blk[..., 3] > 128).mean() <= .5: continue
            c = np.median(blk[..., :3].reshape(-1, 3), 0)
            out[j, i] = (*c.round().astype(np.uint8), 255); noise.append(np.abs(blk[..., :3] - c).mean())
    return out, float(np.mean(noise))

def build():
    im = np.array(Image.open(HERE / 'source-gemini-pixel.webp').convert('RGBA')).astype(float)
    info = {}
    for d, fx in FIGURE_X.items():
        best = None
        for ox in range(6):
            for oy in range(6):
                _, e = grid(im, fx - 2 * K + ox, TOP - 2 * K + oy, h=30)
                if best is None or e < best[0]: best = (e, ox, oy)
        out, e = grid(im, fx - 2 * K + best[1], TOP - 2 * K + best[2])
        a = out[..., 3] > 0; ys = np.nonzero(a.any(1))[0]; xs = np.nonzero(a.any(0))[0]
        out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        if d == 'sw':
            x0, y0, x1, y1 = WATERMARK
            se = np.array(Image.open(HERE / 'sampled-se.png'))
            mirrored = out[:, ::-1]
            changed = int((se[y0:y1, x0:x1] != mirrored[y0:y1, x0:x1]).any(2).sum())
            se[y0:y1, x0:x1] = mirrored[y0:y1, x0:x1]
            Image.fromarray(se).save(HERE / 'sampled-se.png')
            info['se']['watermarkBox'] = list(WATERMARK); info['se']['watermarkCellsFromMirroredSW'] = changed
            continue
        Image.fromarray(out).save(HERE / f'sampled-{d}.png')
        colours = len({tuple(p) for p in out.reshape(-1, 4) if p[3]})
        info[d] = {'cell': K, 'gridOffset': best[1:], 'blockNoise': round(e, 2), 'size': [out.shape[1], out.shape[0]], 'colours': colours}
    (HERE / 'sample.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8')
    print(info)

if __name__ == '__main__': build()
