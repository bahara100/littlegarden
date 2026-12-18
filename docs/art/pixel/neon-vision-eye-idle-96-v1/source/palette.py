"""Neon: Vision Eye idle V1, step 3: a shared palette. Colours are merged greedily in Lab space, most frequent first:
a colour joins the nearest palette entry within LAB_T, otherwise starts a new entry; entries are the
count-weighted mean of their members (rounded to sRGB). Rare but distinct colours (green eyes, red
glasses, blue ribbon and stars, gold trim, glow yellow) stay because they are far from the big black,
lilac and white areas. Writes palette.json and
quant-{se,ne}.png."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms

HERE = Path(__file__).resolve().parent
SRC = {'se': 'fixed-se.png', 'ne': 'sampled-ne.png'}
LAB_T = float(sys.argv[1]) if len(sys.argv) > 1 else 9.0

def to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
    xyz = c @ M.T / np.array([.95047, 1, 1.08883])
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def build(save=True):
    imgs = {d: np.array(Image.open(HERE / SRC[d]).convert('RGBA')) for d in ('se', 'ne')}
    px = np.concatenate([im[im[..., 3] > 0][:, :3] for im in imgs.values()])
    cols, counts = np.unique(px, axis=0, return_counts=True)
    order = np.argsort(-counts); cols, counts = cols[order].astype(float), counts[order]
    labs = to_lab(cols)
    ent_lab, ent_rgb, ent_n, assign = [], [], [], {}
    for c, l, n in zip(cols, labs, counts):
        if ent_lab:
            d = np.linalg.norm(np.array(ent_lab) - l, axis=1); i = int(d.argmin())
            if d[i] < LAB_T:
                w = ent_n[i]; ent_rgb[i] = (ent_rgb[i] * w + c * n) / (w + n); ent_n[i] = w + n
                ent_lab[i] = to_lab(ent_rgb[i][None])[0]; assign[tuple(c.astype(int))] = i; continue
        ent_lab.append(l); ent_rgb.append(c.copy()); ent_n.append(n); assign[tuple(c.astype(int))] = len(ent_rgb) - 1
    pal = np.array(ent_rgb).round().astype(np.uint8)
    pal_lab = to_lab(pal.astype(float))
    out = {}
    for d, im in imgs.items():
        q = im.copy(); m = im[..., 3] > 0
        lab = to_lab(im[m][:, :3].astype(float))
        idx = np.linalg.norm(lab[:, None] - pal_lab[None], axis=2).argmin(1)   # nearest final entry
        q[m, :3] = pal[idx]; out[d] = q
        if save: Image.fromarray(q).save(HERE / f'quant-{d}.png')
    if save:
        (HERE / 'palette.json').write_text(json.dumps({'labThreshold': LAB_T, 'colours': ['%02x%02x%02x' % tuple(c) for c in pal]}, indent=1) + '\n', encoding='utf8', newline='\n')
    return pal, out

if __name__ == '__main__':
    pal, _ = build(); print(len(pal), 'colours at Lab threshold', LAB_T)
