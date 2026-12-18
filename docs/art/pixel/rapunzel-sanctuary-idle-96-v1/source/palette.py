"""Rapunzel: Sanctuary idle V1, step 2: a shared palette for both views (the sampled cells carry the webp
noise, about 5,900 colours on the front). Colours are merged greedily in Lab space, most frequent first:
a colour joins the nearest palette entry within LAB_T, otherwise starts a new entry; entries are the
count-weighted mean of their members (rounded to sRGB). LAB_T 9.6 gives 62 colours (64 at most per
character): blue eyes, blush, gold halo, grey-gold horns, blue cape lining and the white veil steps
stay apart from the blonde hair and the black bodysuit. Writes palette.json and quant-{se,ne}.png.
The palette was chosen, and shown to the user, while the sheet's white background inside the halo still
counted as figure (sample.py now cuts it out). That white still counts here, for choosing the colours only
(sample.json haloHoleColours), so the palette stays the same 62 colours: the greedy merge is sensitive to
small changes of its input (ties in the frequency order), and without those cells 9.6 changes every entry a
little and merges the saturated blush f6ab9b and the darker mouth colour into duller neighbours."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms

HERE = Path(__file__).resolve().parent
SRC = {'se': 'sampled-se.png', 'ne': 'sampled-ne.png'}
LAB_T = float(sys.argv[1]) if len(sys.argv) > 1 else 9.6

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
    hole = json.load(open(HERE / 'sample.json', encoding='utf8')).get('haloHoleColours', [])
    if hole:
        px = np.concatenate([px] + [np.repeat([[int(h[i:i + 2], 16) for i in (0, 2, 4)]], n, axis=0).astype(px.dtype)
                                    for h, n in hole])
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
