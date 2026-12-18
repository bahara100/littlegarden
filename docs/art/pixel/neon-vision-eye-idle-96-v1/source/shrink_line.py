"""Neon: Vision Eye idle V1: a line-keeping shrink (user on the first build: “캐릭터의 디테일과 외각선, 명암 등
많이 날라가버렸네. 참고 이미지 줬던거 다시 참고해봐.”).
The sheet figure is about 3.3x our size, so the plain vote shrink (snow-white-idle-96-v1/source/shrink.py)
keeps only the biggest colour of each footprint: 1-cell outlines, glasses, hair strands, gold trim and
glow lines rarely win. This shrink first finds the thin marks in the source, on Lab lightness L
(transparent counts as L 100):
  dark lines  = cells at least DARK_T darker than the grey closing of L over SIZE x SIZE cells (black
                top-hat: outlines, glasses frame, pleat and seam lines; wide dark areas such as the coat
                or hat are not lines);
  light lines = cells at least LIGHT_T lighter than the grey opening (white top-hat: hair shine,
                gold trim and glow lines on the black coat, blue stars, highlights).
Each new pixel looks at its source footprint like shrink.py (same anchors, same 55% clear rule). If dark
line cells cover at least DARK_MIN of the footprint it takes the commonest dark line colour, else if
light line cells cover at least LIGHT_MIN it takes the commonest light line colour, else the detail vote
of shrink.py. Only existing colours are used."""
import numpy as np
from scipy import ndimage

SIZE, DARK_T, LIGHT_T = 5, 12.0, 14.0
DARK_MIN, LIGHT_MIN = 0.2, 0.26
BASE = 'mean'

def nearest_present(votes):
    """The footprint colour closest (Lab) to the footprint's mean colour: keeps broad shading such as the
    darker underside of streaky hair, where the plain vote always picks the commonest light streak."""
    cols = np.array(list(votes.keys()), float); w = np.array(list(votes.values()))
    lab = to_lab(cols); mean = (lab * w[:, None]).sum(0) / w.sum()
    return tuple(int(v) for v in cols[np.linalg.norm(lab - mean, axis=1).argmin()])

def to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
    xyz = c @ M.T / np.array([.95047, 1, 1.08883])
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def lightness(rgb):
    c = rgb / 255.0
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    y = c @ np.array([.2126, .7152, .0722])
    return np.where(y > .008856, 116 * np.cbrt(y) - 16, 903.3 * y)

def detail_weight(c):
    s = sum(c)
    if s < 200: return 1.6
    if c[0] > 180 and c[1] > 120 and c[2] < 110: return 2.5
    if s > 690: return 1.4
    return 1.0

def marks(src):
    op = src[..., 3] > 0
    L = lightness(src[..., :3].astype(float)); L[~op] = 100
    dark = (ndimage.grey_closing(L, size=(SIZE, SIZE)) - L >= DARK_T) & op
    light = (L - ndimage.grey_opening(L, size=(SIZE, SIZE)) >= LIGHT_T) & op
    return dark, light

def shrink_line(src, scale, s_anchor, d_anchor, counts=None):
    h, w = src.shape[:2]
    dark, light = marks(src)
    out = np.zeros((128, 128, 4), np.uint8)
    k = 1 / scale
    used = {'dark': 0, 'light': 0, 'vote': 0}
    for y in range(128):
        for x in range(128):
            sx0 = s_anchor[0] + (x - d_anchor[0]) * k
            sy0 = s_anchor[1] + (y - d_anchor[1]) * k
            votes, vd, vl = {}, {}, {}
            clear = wd = wl = 0.0
            for yy in range(int(np.floor(sy0)), int(np.ceil(sy0 + k))):
                for xx in range(int(np.floor(sx0)), int(np.ceil(sx0 + k))):
                    ov = max(0, min(xx + 1, sx0 + k) - max(xx, sx0)) * max(0, min(yy + 1, sy0 + k) - max(yy, sy0))
                    if ov <= 0: continue
                    if not (0 <= xx < w and 0 <= yy < h) or src[yy, xx, 3] == 0:
                        clear += ov; continue
                    c = tuple(int(v) for v in src[yy, xx, :3])
                    votes[c] = votes.get(c, 0) + ov * detail_weight(c)
                    if dark[yy, xx]: vd[c] = vd.get(c, 0) + ov; wd += ov
                    elif light[yy, xx]: vl[c] = vl.get(c, 0) + ov; wl += ov
            if not votes or clear > 0.55 * k * k: continue
            if wd >= DARK_MIN * k * k: c = max(vd, key=vd.get); used['dark'] += 1
            elif wl >= LIGHT_MIN * k * k: c = max(vl, key=vl.get); used['light'] += 1
            elif BASE == 'mean': c = nearest_present(votes); used['vote'] += 1
            else: c = max(votes, key=votes.get); used['vote'] += 1
            out[y, x] = (*c, 255)
    if counts is not None:
        for key, n in used.items(): counts[key] = counts.get(key, 0) + n
    return out
