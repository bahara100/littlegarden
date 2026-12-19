"""Small isometric pixel kit for the Seolhwacheon screen mockup: 64x32 tiles, no smoothing, no new character art."""
import math
import numpy as np
from PIL import Image, ImageDraw

W, HGT, OX, OY, U = 5456, 2900, 2984, 400, 32
img = Image.new('RGB', (W, HGT), '#e6edf6')


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) else tuple(c)


def P(x, z, h=0):
    return round((x - z) * U + OX), round((x + z) * U / 2 + OY - h)


def rnd(a, b=0, s=0):
    """Repeatable 0..1 noise for whole-number cells."""
    v = np.sin(np.asarray(a) * 127.1 + np.asarray(b) * 311.7 + s * 74.7) * 43758.5453
    return v - np.floor(v)


def paint(points, fn):
    """Fill a polygon; fn(px, py) gives an (n, 3) colour array, or is a plain colour."""
    points = [(round(x), round(y)) for x, y in points]; xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, y0, x1, y1 = max(min(xs), 0), max(min(ys), 0), min(max(xs) + 1, W), min(max(ys) + 1, HGT)
    if x1 <= x0 or y1 <= y0:
        return
    m = Image.new('L', (x1 - x0, y1 - y0)); ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in points], fill=255)
    if not callable(fn):
        img.paste(rgb(fn), (x0, y0, x1, y1), m); return
    mask = np.asarray(m) > 0; py, px = np.nonzero(mask)
    a = np.asarray(img.crop((x0, y0, x1, y1))).copy(); a[py, px] = fn(px + x0, py + y0)
    img.paste(Image.fromarray(a), (x0, y0))


def pick(colours, idx):
    return np.array([rgb(c) for c in colours], np.uint8)[np.clip(np.asarray(idx).astype(int), 0, len(colours) - 1)]


def ground(x0, z0, x1, z1, fn, h=0):
    """Horizontal rectangle; fn(x, z) in tiles."""
    def f(px, py):
        a, b = (px + .5 - OX) / U, (py + .5 + h - OY) / (U / 2)
        return fn((a + b) / 2, (b - a) / 2)
    paint([P(x0, z0, h), P(x1, z0, h), P(x1, z1, h), P(x0, z1, h)], f if callable(fn) else fn)


def faceZ(x0, x1, z, h0, h1, fn):
    """Wall facing the lower left; fn(x, h)."""
    def f(px, py):
        x = z + (px + .5 - OX) / U
        return fn(x, (x + z) * U / 2 + OY - py - .5)
    paint([P(x0, z, h1), P(x1, z, h1), P(x1, z, h0), P(x0, z, h0)], f if callable(fn) else fn)


def faceX(z0, z1, x, h0, h1, fn):
    """Wall facing the lower right; fn(z, h)."""
    def f(px, py):
        z = x - (px + .5 - OX) / U
        return fn(z, (x + z) * U / 2 + OY - py - .5)
    paint([P(x, z0, h1), P(x, z1, h1), P(x, z1, h0), P(x, z0, h0)], f if callable(fn) else fn)


def line(a, b, c, w=1):
    ImageDraw.Draw(img).line([a, b], fill=rgb(c), width=w)


def box(x0, z0, x1, z1, h0, h1, top, left, right, edge='#2f2430', lite=None):
    faceZ(x0, x1, z1, h0, h1, left); faceX(z0, z1, x1, h0, h1, right); ground(x0, z0, x1, z1, top, h1)
    if edge:
        a, b, c, d = P(x0, z0, h1), P(x1, z0, h1), P(x1, z1, h1), P(x0, z1, h1)
        line(a, b, edge); line(a, d, edge)
        line(P(x0, z1, h1), P(x0, z1, h0), edge); line(P(x1, z0, h1), P(x1, z0, h0), edge)
        line(P(x0, z1, h0), P(x1, z1, h0), edge); line(P(x1, z1, h0), P(x1, z0, h0), edge)
        if lite:
            line(d, c, lite); line(c, b, lite); line(P(x1, z1, h1 - 1), P(x1, z1, h0 + 1), lite)


def blob(cx, cy, w, h, colours, seed=0, snow=0., edge='#3a3f55'):
    """Rounded, lit lump (rock, bush, snow heap); colours run light to dark."""
    x0, y0 = cx - w // 2 - 1, cy - h
    yy, xx = np.mgrid[0:h + 2, 0:w + 3]
    nx, ny = (xx - w / 2 - 1) / (w / 2), (yy - h * .55) / (h * .55)
    ny = np.where(ny > 0, ny * 1.22, ny)
    ang = np.arctan2(ny, nx); wob = 1 + .07 * np.sin(ang * 3 + seed) + .05 * np.sin(ang * 7 + seed * 2.3)
    r = np.hypot(np.abs(nx) ** 1.15, np.abs(ny)) / wob
    inside = r <= 1
    lit = nx * .55 + ny * .75 + (rnd(xx // 3, yy // 3, seed) - .5) * .5
    col = pick(colours, np.clip((lit + .95) / 1.9 * len(colours), 0, len(colours) - 1))
    if snow:
        cap = ny + .35 * np.sin(nx * 5 + seed) * .4 < -1 + snow * 2
        col[cap] = rgb('#f4f8fd'); col[cap & (ny + .35 * np.sin(nx * 5 + seed) * .4 > -1 + snow * 2 - .28)] = rgb('#c9d6ea')
    inner = inside & np.roll(inside, 1, 0) & np.roll(inside, -1, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1)
    col[inside & ~inner] = rgb(edge)
    put(col, inside, x0, y0)


def put(col, mask, x0, y0):
    h, w = mask.shape; sx, sy = max(0, -x0), max(0, -y0); ex, ey = min(w, W - x0), min(h, HGT - y0)
    if ex <= sx or ey <= sy:
        return
    m = Image.fromarray((mask[sy:ey, sx:ex] * 255).astype(np.uint8)); img.paste(Image.fromarray(col[sy:ey, sx:ex].astype(np.uint8)), (x0 + sx, y0 + sy), m)


def pine(cx, by, size=1., seed=0, snow=.4):
    """Snowy pine: stacked skirts, drawn row by row."""
    hh, ww = int(150 * size), int(92 * size); tiers = 5
    yy, xx = np.mgrid[0:hh, 0:ww]; t = yy / hh * tiers * 1.06; tier = np.floor(t); f = t - tier
    half = (4 + (tier + f * 1.15) * ww * .093) * np.where(tier < tiers, 1, 0)
    jag = (rnd(yy // 2, tier, seed) - .5) * 5 + 2.5 * np.sin(xx * .7 + tier * 2 + seed) * f
    dx = xx - ww / 2; m = (np.abs(dx) < half + jag) & (tier < tiers)
    shade = dx / (half + 4) * .9 + f * 1.1 + (rnd(xx // 2, yy // 2, seed) - .5) * .7
    col = pick(['#6f9a8b', '#4c7a72', '#345d5e', '#24434c'], np.clip(shade * 2 + 1, 0, 3))
    cap = f + (rnd(xx // 3, tier, seed + 3) - .5) * .35 + dx / (half + 4) * .22 < snow
    col[cap] = rgb('#ffffff'); col[cap & (f + (rnd(xx // 3, tier, seed + 3) - .5) * .35 + dx / (half + 4) * .22 > snow - .16)] = rgb('#bccbe3')
    col[cap & (dx > half * .2)] = rgb('#cbd8ec')
    e = m & ~(np.roll(m, 1, 1) & np.roll(m, -1, 1) & np.roll(m, -1, 0)); col[e & ~cap] = rgb('#1d3440'); col[e & cap] = rgb('#6f86b0')
    d = ImageDraw.Draw(img); d.rectangle([cx - 4, by - int(14 * size), cx + 4, by], fill='#5a4038'); d.rectangle([cx - 4, by - int(14 * size), cx - 3, by], fill='#7a594a')
    put(col, m, cx - ww // 2, by - hh - int(2 * size) + int(6 * size))


def bare(cx, by, size=1., seed=0, bloom=None):
    """Leafless tree with snow on the upper side of every branch."""
    d = ImageDraw.Draw(img); buds = []
    def grow(x, y, a, n, w, k):
        x2, y2 = x + math.cos(a) * n, y - math.sin(a) * n
        d.line([x, y, x2, y2], fill='#4b3a44', width=max(1, round(w)))
        if abs(math.cos(a)) > .35:
            d.line([x, y - w / 2 - 1, x2, y2 - w / 2 - 1], fill='#f2f6fd', width=max(1, round(w * .5)))
        if n < 11 * size:
            buds.append((x2, y2)); return
        for i in range(2 + (rnd(seed, k) > .55)):
            grow(x2, y2, a + (i - .6) * .62 + (float(rnd(seed, k * 3 + i)) - .5) * .5, n * (.66 + .14 * float(rnd(seed, k + i, 5))), w * .66, k * 3 + i + 1)
    grow(cx, by, 1.57 + (float(rnd(seed)) - .5) * .2, 38 * size, 8 * size, 1)
    for x, y in buds:
        x, y = int(x), int(y); c = bloom or '#f7faff'; d.rectangle([x - 2, y - 2, x + 1, y + 1], fill=c); d.point((x - 1, y - 2), fill='#ffffff')


def bamboo(cx, by, size=1., seed=0):
    d = ImageDraw.Draw(img)
    for i in range(7):
        x = cx + int((i - 3) * 8 * size + (float(rnd(seed, i)) - .5) * 6); n = int((86 + 50 * float(rnd(seed, i, 2))) * size); lean = (float(rnd(seed, i, 3)) - .5) * 16; y0 = by - int(6 * float(rnd(seed, i, 4)))
        for s in range(0, n, 2):
            q = x + int(lean * (s / n) ** 2); d.rectangle([q, y0 - s - 1, q + 3, y0 - s], fill='#2f5a4a' if s % 18 < 2 else '#6fa77b'); d.point((q, y0 - s), fill='#9fd0a0')
        for k in range(5):
            a, b = x + int(lean) + int((float(rnd(seed, i, k + 5)) - .5) * 34 * size), y0 - n + int(float(rnd(seed, i, k + 9)) * 40 * size); d.polygon([(a - 9, b + 4), (a, b - 1), (a + 9, b + 5), (a, b + 3)], fill=['#4d8767', '#3a6f59', '#f4f8fd'][k % 3])


def sprite(path_or_im, x, z, h=0, flip=False, crop=None, foot=115, at=None):
    im = path_or_im if isinstance(path_or_im, Image.Image) else Image.open(path_or_im).convert('RGBA')
    if im.width > im.height:
        im = im.crop((0, 0, im.height, im.height))
    if crop:
        im = im.crop((0, 0, im.width, crop))
    if flip:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    sx, sy = at or P(x, z, h); img.paste(im, (sx - im.width // 2, sy - foot), im)


def stand_in_body(path, style='short', tone=0):
    """Placeholder person for a character that has no art yet: grey-blue, closed eyes, only a simple hair shape."""
    edge, hair, lit, face, cloth, leg = [('#3f4668', '#646d95', '#7c85ac', '#c3c9de', '#8d96b9', '#aab1cb'), ('#4a4365', '#75698f', '#8f82a8', '#cdc5d9', '#9d93b5', '#b5aec8'), ('#3a5060', '#5f7f8f', '#7799a7', '#c2d2d9', '#8aa5b1', '#a8bcc5'), ('#262c4a', '#39406a', '#4d5584', '#7079a6', '#434b78', '#5a6390')][tone]
    b = np.asarray(Image.open(path).convert('RGBA')); h, w = b.shape[:2]; on = b[..., 3] > 0; yy, xx = np.mgrid[0:h, 0:w]; back = '-ne' in path or '-nw' in path
    add_, cx = np.zeros_like(on), 48
    if style == 'bun':
        add_ = np.hypot(xx - cx + 2, yy - 8) < 7.5
    elif style == 'tail':
        add_ = np.hypot((xx - cx + 21) / 6, (yy - 38) / 14) < 1
    elif style == 'long':
        add_ = (np.abs(xx - cx + 1) < 23 - np.maximum(yy - 50, 0) * .25) & (yy > 30) & (yy < 63)
    elif style == 'bob':
        add_ = (np.hypot((xx - cx) / 24, (yy - 34) / 20) < 1) & (yy < 50)
    head = on & (yy < 51); sh = on & ~head; f = head & (np.hypot((xx - cx - 3) / 16, (yy - 37) / 13) < 1) & (yy > 28 + .3 * np.abs(xx - 45)); f &= not back
    a = np.zeros((h, w, 4), np.uint8); full = on | add_; a[full, 3] = 255; a[full, :3] = rgb(hair); a[head & (np.hypot(xx - cx + 8, yy - 20) < 9), :3] = rgb(lit)
    a[sh, :3] = rgb(cloth); a[sh & (yy > 71), :3] = rgb(leg); a[sh & (yy > 83), :3] = rgb(hair)
    if style == 'long' and back:
        a[add_, :3] = rgb(hair)
    a[f, :3] = rgb(face); eye = f & (((yy == 41) & np.isin(xx, (45, 46, 47, 57, 58, 59))) | ((yy == 40) & np.isin(xx, (44, 48, 56, 60)))); a[eye, :3] = rgb(edge); core = full & np.roll(full, 1, 0) & np.roll(full, -1, 0) & np.roll(full, 1, 1) & np.roll(full, -1, 1); a[full & ~core, :3] = rgb(edge)
    return Image.fromarray(a)
