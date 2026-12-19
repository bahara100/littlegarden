"""Ludmilla: Winter Owner idle V1, step 2: a shared palette for both views (the sampled cells carry the webp
noise, several thousand colours). First the greedy Lab merge of Rapunzel V1 at a fine threshold (LAB_T 7: most
frequent colour first; a colour joins the nearest entry within LAB_T, otherwise starts a new one; entries are the
count-weighted mean). That alone needs LAB_T 11 to get down to 64 colours, which flattens the kimono's purple steps,
so from there the two entries with the smallest distance x (smaller count)^0.25 are merged until LIMIT are left:
near-duplicates and noise colours go first, small accents far from everything else (eyes, butterfly) stay. EXTRA
adds the cheek pink, so there are 64 colours.
Every cell then takes the nearest entry. Writes palette.json and quant-{se,ne}.png."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
LAB_T = 7.0
LIMIT = 63
EXTRA = ['f9cab7']     # the sheet's soft cheek pink: on its own it was merged into the hair shade e9c8b4 and the cheeks went dull

def to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
    xyz = c @ M.T / np.array([.95047, 1, 1.08883])
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def build(t=LAB_T, limit=LIMIT, save=True):
    imgs = {d: np.array(Image.open(HERE / f'sampled-{d}.png').convert('RGBA')) for d in ('se', 'ne')}
    px = np.concatenate([im[im[..., 3] > 0][:, :3] for im in imgs.values()])
    cols, counts = np.unique(px, axis=0, return_counts=True)
    order = np.argsort(-counts, kind='stable'); cols, counts = cols[order].astype(float), counts[order]
    labs = to_lab(cols)
    ent_lab, ent_rgb, ent_n = [], [], []
    for c, l, n in zip(cols, labs, counts):
        if ent_lab:
            d = np.linalg.norm(np.array(ent_lab) - l, axis=1); i = int(d.argmin())
            if d[i] < t:
                w = ent_n[i]; ent_rgb[i] = (ent_rgb[i] * w + c * n) / (w + n); ent_n[i] = w + n
                ent_lab[i] = to_lab(ent_rgb[i][None])[0]; continue
        ent_lab.append(l); ent_rgb.append(c.copy()); ent_n.append(n)
    R, L, N = [np.array(v, float) for v in (ent_rgb, ent_lab, ent_n)]
    while len(R) > limit:
        d = np.linalg.norm(L[:, None] - L[None], axis=2) * np.minimum(N[:, None], N[None]) ** .25
        d[np.diag_indices(len(R))] = 1e9
        i, j = divmod(int(d.argmin()), len(R))
        R[i] = (R[i] * N[i] + R[j] * N[j]) / (N[i] + N[j]); N[i] += N[j]; L[i] = to_lab(R[i][None])[0]
        R, L, N = [np.delete(v, j, 0) for v in (R, L, N)]
    pal = np.concatenate([R.round(), [[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in EXTRA]]).astype(np.uint8); pal_lab = to_lab(pal.astype(float))
    out = {}; used = np.zeros(len(pal), int)
    for d, im in imgs.items():
        q = im.copy(); m = im[..., 3] > 0
        idx = np.linalg.norm(to_lab(im[m][:, :3].astype(float))[:, None] - pal_lab[None], axis=2).argmin(1)
        q[m, :3] = pal[idx]; out[d] = q; used += np.bincount(idx, minlength=len(pal))
        if save: Image.fromarray(q).save(HERE / f'quant-{d}.png')
    pal, used = pal[used > 0], used[used > 0]
    if save:
        (HERE / 'palette.json').write_text(json.dumps({'labThreshold': t, 'limit': limit, 'colours': ['%02x%02x%02x' % tuple(c) for c in pal],
                                                       'cells': [int(u) for u in used]}, indent=1) + '\n', encoding='utf8', newline='\n')
    return pal, out

if __name__ == '__main__':
    pal, _ = build(); print(len(pal), 'colours')
