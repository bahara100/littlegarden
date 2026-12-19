"""Detailed pixel drawing for the inn. Every surface is painted flat, one texel a pixel, as a map of light levels on an
8-step colour ramp, and then laid on the 2:1 ground or a wall without smoothing. Outlines use the characters' own line colour."""
import math
import numpy as np
from PIL import Image
import iso
from iso import P, rgb

LINE = '#211c2b'                                                                          # outline of the approved characters


def ramp(*c):
    return np.array([rgb(x) for x in c], np.uint8)


# dark -> light; shadows lean to violet, lights to warm yellow (stone and snow: to cold blue)
HINOKI = ramp('#3a1f33', '#5f3438', '#8a5140', '#b0724b', '#cf955d', '#e6b673', '#f5d493', '#fdeebf')
FLOOR = ramp('#3b2330', '#573638', '#6f483d', '#845843', '#966a4d', '#a87b59', '#bb906b', '#d2ae88')
DARK = ramp('#211722', '#33202b', '#472b30', '#5d3a36', '#754b3d', '#8f624b', '#ad805f', '#cfa681')
STONE = ramp('#23263a', '#363d55', '#4b556e', '#616d87', '#7a879f', '#95a2b7', '#b5c1d0', '#d9e3ec')
PLASTER = ramp('#8d7480', '#ad9390', '#c8ae9c', '#dac4aa', '#e6d4b8', '#efe1c7', '#f6edd8', '#fdf8ea')
PAPER = ramp('#a3684b', '#cf9257', '#edb965', '#f9d27f', '#fee3a0', '#fff0c0', '#fff8dc', '#ffffff')
WATER = ramp('#0e4460', '#155f7a', '#1c7c92', '#2c9aa6', '#4bb5b6', '#7fd0c8', '#bdebdf', '#f6fffb')
BAMBOO = ramp('#2c3328', '#4a5233', '#6b7140', '#8f924f', '#b3b163', '#d2cb80', '#ebe3a8', '#fbf7d2')
SNOW = ramp('#5f76a3', '#8199c2', '#a3b7d8', '#c0d0e8', '#d9e4f3', '#eaf1fa', '#f6f9fe', '#ffffff')
COPPER = ramp('#3a1c2c', '#66302f', '#944a37', '#bd6a42', '#dc8f54', '#f2b673', '#fcdca2', '#fff6da')
CLOTH = ramp('#7d7f9d', '#a3a7c0', '#c3c8da', '#dbe0ec', '#ebeff6', '#f6f8fc', '#ffffff', '#ffffff')
IRON = ramp('#14131d', '#22222f', '#333546', '#484c60', '#62687e', '#868da2', '#b4bac8', '#e8ecf2')
YUZU = ramp('#6b3a1e', '#a8601f', '#d88a24', '#f2b02f', '#fccb45', '#ffe06e', '#fff0a6', '#fffbe0')
LEAF = ramp('#16302b', '#1f4a38', '#2f6a45', '#478a50', '#6aa85d', '#95c474', '#c3de98', '#eaf6cc')


def dice(*seed):
    return np.random.default_rng([int(s) + 1000 for s in seed])


def wave(n, step, r, loop=False):
    """Smooth random line of n values in -1..1, one new value every `step` pixels."""
    k = max(2, round(n / step)); p = r.uniform(-1, 1, k + 1)
    if loop:
        p[-1] = p[0]
    t = np.linspace(0, k, n, endpoint=False); i = np.floor(t).astype(int); f = t - i; f = f * f * (3 - 2 * f)
    return p[i] * (1 - f) + p[i + 1] * f


# ---------- flat pictures made of light levels ----------
def board(w, n, seed, base=4., grain=1., bevel=True, knots=.35):
    """One board, w pixels along the grain and n across: curved year rings, broken into strokes, now and then a knot."""
    r = dice(seed, w, n); u, v = np.arange(w)[None], np.arange(n)[:, None]; L = np.full((n, w), base + r.uniform(-.35, .35))
    cu, cv, st = r.uniform(-.1, 1.1) * w, r.choice([r.uniform(-.9, -.1), r.uniform(1.1, 1.9), r.uniform(.2, .8)]) * n, r.uniform(9, 17)
    d = np.hypot((u - cu) / st, v - cv + wave(w, 26, r)[None] * 1.1); g = d / r.uniform(2.6, 3.6) % 1
    cutoff = np.stack([wave(w, 11, r) for _ in range(5)])[np.floor(d / 3).astype(int) % 5, np.broadcast_to(u, d.shape)]
    L -= (g < .3) * (cutoff > -.35) * grain; L += (g > .78) * (cutoff > .3) * grain * .8
    if n > 6 and w > 24 and r.random() < knots:
        ku, kv = r.integers(8, w - 8), r.integers(3, max(4, n - 3)); q = np.hypot((u - ku) / 1.9, v - kv)
        L[q < 3.1] = base + .6; L[q < 2.3] = base - 1; L[q < 1.2] = base - 2.2
    if bevel:
        L[0] = base + 1.4; L[-1] = base - 2.4
        if n > 5:
            L[-2] = np.minimum(L[-2], base - .7)
    return L


def slats(w, n, seed, width, base=4., dark=.5, grain=1.):
    """Boards standing side by side (staves of a tub, a wall): round light across every one, grain from top to bottom."""
    r = dice(seed, w, n, 7); L = np.zeros((n, w)); x = -int(r.integers(0, max(1, width // 2)))
    while x < w:
        b = int(round(width * r.uniform(.8, 1.2))); B = board(n + 12, b, int(r.integers(1e6)), base + r.uniform(-dark, dark), grain, False, .12).T[:n]; t = np.arange(b) / max(1, b - 1)
        B = B + np.where(t < .12, .4, np.where(t < .34, 1., np.where(t > .82, -.8, 0)))[None]; B[:, -1] = base - 2.8
        a, c = max(0, x), min(w, x + b)
        L[:, a:c] = B[:, a - x:c - x]; x += b
    return L


def floor_boards(w, n, seed, across=12, length=96, base=4., loop=True):
    """Floor of long boards with staggered joints and nails; repeats without a seam."""
    L = np.zeros((n, w))
    for j in range(math.ceil(n / across)):
        r = dice(seed, j, 3); x = int(r.integers(0, length)); start = x
        while x < start + w:
            b = min(int(length * r.uniform(.75, 1.3)), start + w - x); b = b if start + w - x - b > 40 else start + w - x
            B = board(b, across, seed * 977 + j * 31 + x, base + r.uniform(-.7, .7), .75, True, .1); B[:, 0] = np.minimum(B[:, 0], base - 2.4); B[1:-1, 1] += .9
            for nx in (4, b - 5):
                for ny in (3, across - 4):
                    B[ny, nx] = base - 2.2; B[ny - 1, nx] += .8
            a = np.arange(x, x + b) % w; rows = slice(j * across, min(n, (j + 1) * across)); L[rows, a[0]:a[0] + 1] = L[rows, a[0]:a[0] + 1]
            L[np.ix_(np.arange(n)[rows], a)] = B[:min(across, n - j * across)]; x += b
    return L


def flagstone(w, n, seed, base=4., round_=3, gap=.3):
    """One worn stone: soft corners, lit upper-left edge, dark lower-right edge, pits and a hair crack. NaN outside."""
    r = dice(seed, w, n, 5); v, u = np.mgrid[0:n, 0:w]; e1, e2 = wave(w, 9, r), wave(n, 9, r); e3, e4 = wave(w, 9, r), wave(n, 9, r)
    top, left, bot, right = v - gap - np.abs(e1)[None] * .7, u - gap - np.abs(e2)[:, None] * .7, n - 1 - v - gap - np.abs(e3)[None] * .7, w - 1 - u - gap - np.abs(e4)[:, None] * .7
    edge = np.minimum(np.minimum(top, bot), np.minimum(left, right)); cx, cy = np.minimum(left, right), np.minimum(top, bot); corner = (cx < round_) & (cy < round_) & (np.hypot(round_ - cx, round_ - cy) > round_ + .2)
    L = np.full((n, w), base + r.uniform(-.6, .6)); big = np.add.outer(wave(n, 12, r), wave(w, 14, r)); L += np.where(big > .7, .7, np.where(big < -.8, -.7, 0))
    lit = np.minimum(top, left); low = np.minimum(bot, right); L = np.where(lit < 1, base + 2.1, np.where(lit < 2, L + .8, L)); L = np.where(low < 1, base - 1.8, np.where(low < 2, L - .8, L))
    for _ in range(max(1, w * n // 190)):                                                  # pits: a dark pixel with a light one under it
        a, b = int(r.integers(4, max(5, w - 4))), int(r.integers(4, max(5, n - 4)))
        if edge[b, min(a + 1, w - 1)] > 3:
            L[b, a:a + int(r.integers(1, 3))] -= 1.3; L[b + 1, a] += .9
    if r.random() < .3 and w > 14 and n > 14:
        x, y = int(r.integers(5, w - 6)), 3
        for _ in range(int(r.integers(6, 13))):
            if 0 < x < w - 2 and y < n - 3:
                L[y, x] = base - 1.7; L[y, x + 1] = np.maximum(L[y, x + 1], base + .9)
            x += int(r.integers(-1, 2)); y += 1
    L[(edge < 0) | corner] = np.nan
    return L


def paved(w, n, stones, seed, base=4., joint=1.2):
    """Stones (x, y, w, h) set in dark joints."""
    L = np.full((n, w), joint); r = dice(seed, 9); L[r.random((n, w)) > .9] = joint + .9
    for i, (x, y, a, b) in enumerate(stones):
        S = flagstone(a, b, seed * 50 + i, base); part = L[y:y + b, x:x + a]; S = S[:part.shape[0], :part.shape[1]]; part[~np.isnan(S)] = S[~np.isnan(S)]
    return L


def pool(w, n, seed, deep=2.6, net=1., shelf=0):
    """Clear water seen from above, w along x and n along z: light net over the bottom, glints, darker towards the middle."""
    r = dice(seed, w, n, 11); v, u = np.mgrid[0:n, 0:w]; sx, sy = u - v, (u + v) / 2.
    wob = 3 * np.sin(sy * .21 + seed) + 2 * np.sin(sx * .083 + 1.3 * seed); gx, gy = (sx + wob) / 27., (sy + 1.6 * np.sin(sx * .12 + seed)) / 10.5
    cx, cy = np.floor(gx), np.floor(gy); best, sec = np.full(sx.shape, 9.), np.full(sx.shape, 9.)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            a, b = cx + i, cy + j; d = np.hypot(gx - a - .15 - .7 * iso.rnd(a, b, seed), gy - b - .15 - .7 * iso.rnd(a, b, seed + 5)); near = d < best; sec = np.where(near, best, np.minimum(sec, d)); best = np.where(near, d, best)
    mid = np.minimum(np.minimum(u, w - 1 - u) / (w * .5), np.minimum(v, n - 1 - v) / (n * .5)); edge = np.minimum(np.minimum(u, w - 1 - u), np.minimum(v, n - 1 - v))
    L = deep + 1.1 * (1 - np.clip(mid * 1.5, 0, 1)) + .35 * np.sin(sx * .03 + sy * .05 + seed); L += (best > .52) * .3
    line = sec - best; patch = np.sin(sx * .052 + seed * 2) + np.sin(sy * .13 + sx * .02 + seed)
    L += np.where(line < .055, 1.5 * net, np.where(line < .13, .8 * net, 0)) * np.where(patch > -.5, 1, .45)
    if shelf:                                                                              # the sitting bench under the surface, along the far sides
        s = np.minimum(u, v) + 1.4 * np.sin((u + v) * .16); on = s < shelf; L += on * .9; L[(s >= shelf) & (s < shelf + 1.6)] -= 1.2; L[(s >= shelf - 1.5) & on] += .8
    row = np.floor(sy / 5); k = np.floor((sx + iso.rnd(row, 3, seed) * 60) / 34); e = (sx + iso.rnd(row, 3, seed) * 60) / 34 - k; c = iso.rnd(k, row, seed + 2)
    glint = (np.abs(e - .5) < .1 + .2 * iso.rnd(k, row, seed + 4)) & (np.floor(sy) % 5 == 2) & (edge > 5); L = np.where(glint & (c > .88), 7, np.where(glint & (c > .72), np.maximum(L, 5.6), L))
    return L


# ---------- a see-through layer that becomes one picture ----------
class Layer:
    """Drawn far to near; stamp() puts it on the sheet. Everything is placed in map tiles like the rest of the kit."""
    def __init__(self, x, z, left=260, up=220, right=260, down=220):
        ox, oy = P(x, z); self.x0, self.y0 = ox - left, oy - up; self.rgb = np.zeros((up + down, left + right, 3), np.uint8); self.on = np.zeros((up + down, left + right), bool)
        self.py, self.px = np.mgrid[0:up + down, 0:left + right]; self.py += self.y0; self.px += self.x0

    def part(self):
        Q = Layer.__new__(Layer); Q.__dict__.update(self.__dict__); Q.rgb, Q.on = np.zeros_like(self.rgb), np.zeros_like(self.on); return Q

    def paste(self, im, x, y):
        """An RGBA picture with its upper left corner at a screen point."""
        a = np.asarray(im); ys, xs = np.nonzero(a[..., 3]); self.rgb[ys + y - self.y0, xs + x - self.x0] = a[ys, xs, :3]; self.on[ys + y - self.y0, xs + x - self.x0] = True

    def _lay(self, T, col, row, colours, where=None):
        n, w = T.shape; ok = (col >= 0) & (col < w) & (row >= 0) & (row < n); c, r = col[ok], row[ok]; v = T[r, c]; good = ~np.isnan(v); ys, xs = np.nonzero(ok); ys, xs = ys[good], xs[good]
        self.rgb[ys, xs] = colours[np.clip(np.round(v[good]).astype(int), 0, len(colours) - 1)]; self.on[ys, xs] = True

    def ground(self, T, x0, z0, h, colours):
        """Columns of T run along +x, rows along +z."""
        ox, oy = P(x0, z0, h); a, b = self.px - ox, self.py - oy; self._lay(T, np.floor(b + a / 2 + .75).astype(int), np.floor(b - a / 2 + .25).astype(int), colours)

    def front(self, T, x0, z, h1, colours):
        """Wall facing the lower left, seen from the front; its top row lies at height h1."""
        ox, oy = P(x0, z, h1); a, b = self.px - ox, self.py - oy; self._lay(T, a, b - np.floor((a + 1) / 2).astype(int), colours)

    def side(self, T, x, z1, h1, colours):
        """Wall facing the lower right; column 0 of T is its near corner (the left end on the screen)."""
        ox, oy = P(x, z1, h1); a, b = self.px - ox, self.py - oy; self._lay(T, a, b + np.floor((a + 1) / 2).astype(int), colours)

    def flat(self, L, sx, sy, colours):
        """A small picture facing the viewer; its lower middle is at the screen point."""
        n, w = L.shape; self._lay(L, self.px - (sx - w // 2), self.py - (sy - n + 1), colours)

    def lathe(self, sx, sy, height, radius, colours, base=4., seed=0, bands=(), staves=0, squash=.5):
        """Something turned round its axis: radius(t) for t = 0 (foot) .. 1 (top); light from the upper left."""
        r = dice(seed, height); offs = r.uniform(-.5, .5, 64); most = max(radius(k / 20) for k in range(21)) + 2; a0, b0 = int(sx - self.x0 - most), int(sy - self.y0 - height - most); near = (slice(max(0, b0), int(sy - self.y0 + most) + 1), slice(max(0, a0), int(sx - self.x0 + most) + 1)); px, py, rgb_, on_ = self.px[near], self.py[near], self.rgb[near], self.on[near]
        for k in range(height * 2 + 1):
            t = k / (height * 2); R = radius(t); slope = radius(min(1, t + .04)) - radius(max(0, t - .04)); cy = sy - t * height
            a, b = (px + .5 - sx) / max(R, .6), (py + .5 - cy) / max(R * squash, .5); ok = a * a + b * b <= 1
            q = a[ok]; L = base + np.where(q < -.86, -.4, np.where(q < -.62, .7, np.where(q < -.3, 1.8, np.where(q < .1, .6, np.where(q < .45, -.3, np.where(q < .75, -1.2, np.where(q < .9, -1.9, -1.2))))))) - np.clip(slope * .6, -1, 1.2)
            if staves:
                ang = np.arccos(np.clip(q, -1, 1)) / np.pi * staves; f = ang % 1; L += offs[np.floor(ang).astype(int) % 64]; L = np.where((f < .14) & (np.abs(q) < .95), base - 2.2, L)
            for lo, hi, c, lv in bands:
                if lo <= t <= hi:
                    rgb_[ok] = c[np.clip(np.round(L - base + lv + (1 if t > hi - .03 else 0) - (1.4 if t < lo + .03 else 0)).astype(int), 0, 7)]; break
            else:
                rgb_[ok] = colours[np.clip(np.round(L).astype(int), 0, 7)]
            on_ |= ok

    def disc(self, sx, sy, R, level, colours, squash=.5, fn=None):
        a, b = (self.px + .5 - sx) / max(R, .5), (self.py + .5 - sy) / max(R * squash, .5); ok = a * a + b * b <= 1; L = np.full(a[ok].shape, float(level)) if fn is None else fn(a[ok], b[ok]); self.rgb[ok] = colours[np.clip(np.round(L).astype(int), 0, 7)]; self.on |= ok

    def dot(self, sx, sy, c, w=1, n=1):
        x, y = int(sx - self.x0), int(sy - self.y0); self.rgb[y:y + n, x:x + w] = rgb(c); self.on[y:y + n, x:x + w] = True

    def stroke(self, a, b, c, w=1):
        """One-pixel line in 2:1 steps when it runs along the map."""
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
        for i in range(n + 1):
            self.dot(a[0] + round((b[0] - a[0]) * i / n), a[1] + (math.floor if b[1] > a[1] else math.ceil)((b[1] - a[1]) * i / n), c, w)

    def outline(self, c=LINE, outside=False, low=None):
        """Dark line round everything drawn so far, inside the shape (or one pixel outside it)."""
        on = self.on; core = on & np.roll(on, 1, 0) & np.roll(on, -1, 0) & np.roll(on, 1, 1) & np.roll(on, -1, 1)
        if outside:
            ring = (np.roll(on, 1, 0) | np.roll(on, -1, 0) | np.roll(on, 1, 1) | np.roll(on, -1, 1)) & ~on; self.on = on | ring
        else:
            ring = on & ~core
        self.rgb[ring] = rgb(c); return self

    def over(self, other):
        ys, xs = np.nonzero(other.on); y, x = ys + other.y0 - self.y0, xs + other.x0 - self.x0; ok = (y >= 0) & (x >= 0) & (y < self.on.shape[0]) & (x < self.on.shape[1]); self.rgb[y[ok], x[ok]] = other.rgb[ys[ok], xs[ok]]; self.on[y[ok], x[ok]] = True; return self

    def stamp(self):
        iso.put(self.rgb, self.on, self.x0, self.y0)


def line_on(L, u0, v0, u1, v1, level):
    n = max(abs(u1 - u0), abs(v1 - v0), 1)
    for i in range(n + 1):
        y, x = round(v0 + (v1 - v0) * i / n), round(u0 + (u1 - u0) * i / n)
        if 0 <= y < L.shape[0] and 0 <= x < L.shape[1]:
            L[y, x] = level


# ---------- the hinoki tub ----------
def braid(w, seed=0):
    """Plaited bamboo hoop, four pixels high, with its shadow below."""
    u = np.arange(w)[None]; v = np.arange(4)[:, None]; k = (u + v * 2 + seed) % 8
    L = np.where(k < 1, 1.2, np.where(k < 3, 4.4, np.where(k < 5, 5.8, np.where(k < 7, 4.8, 3.2)))) + np.array([.6, .2, -.6, -1.9])[:, None]; return L


def tub_face(w, h, seed, base, shade):
    """Side of the tub under its rim: round staves, two hoops, wet and dark at the foot."""
    L = slats(w, h, seed, 13, base, .45); L[0] = base - 3.4; L[1] = base - 2.4; L[2] -= 1; L[-1] = 0; L[-2] = base - 2.6; L[-3] -= 1.1
    r = dice(seed, 3); tide = 4 + np.abs(wave(w, 17, r)) * 3.2; v = np.arange(h)[:, None]; L[v > h - tide[None]] -= .8
    return L


def rim(w, n, t, seed, base=5.):
    """Frame of four thick boards with mitred corners, seen from above: w x n, t wide. NaN in the middle."""
    L = np.full((n, w), np.nan); v, u = np.mgrid[0:n, 0:w]; d = np.stack([v, w - 1 - u, n - 1 - v, u]); near = d.min(0); who = d.argmin(0); ok = near < t
    far, right, front, left = board(w, t, seed, base, .9, False, .5), board(n, t, seed + 1, base - .4, .9, False, .5), board(w, t, seed + 2, base + .1, .9, False, .5), board(n, t, seed + 3, base - .2, .9, False, .5)
    for k, B, along in ((0, far, u), (1, right, v), (2, front, u), (3, left, v)):
        m = ok & (who == k); L[m] = B[near[m], along[m]]
    L = np.where(ok & (near == 1), np.where((who == 0) | (who == 3), base + 1.6, base + .9), L); L = np.where(ok & (near == 0), np.where((who == 1) | (who == 2), base + 2.2, base + .4), L)
    L = np.where(ok & (near == t - 1), base - 3.2, L); L = np.where(ok & (near == t - 2), np.where((who == 1) | (who == 2), base + 1.7, base - .7), L)
    s = np.sort(d, 0); mitre = ok & (s[1] - s[0] < 1) & (near > 0); L[mitre] = base - 2.6
    mitre2 = ok & (s[1] - s[0] == 1) & (near > 1) & (near < t - 2); L[mitre2] = np.maximum(L[mitre2], base + .9)
    for a, b in ((t // 2, t + 5), (w - 1 - t // 2, t + 5), (t // 2, n - 6 - t), (w - 1 - t // 2, n - 6 - t), (t + 5, t // 2), (w - 6 - t, t // 2), (t + 5, n - 1 - t // 2), (w - 6 - t, n - 1 - t // 2)):
        L[b - 1:b + 2, a - 1:a + 2] = base - 1.6; L[b, a] = base - .4; L[b + 1, a - 1:a + 2] = base + 1.4         # wooden pegs
    return L


def towel(L, x, z, h, along='z'):
    """Folded white towels with a blue stripe, lying on a rim or a shelf."""
    Q = L.part(); w, n = (12, 19) if along == 'z' else (19, 12); blue = ramp('#2f4f8a', '#3f68a8', '#4f82c4', '#6ea2dc', '#8fbcec', '#b6d6f7', '#d8ebfd', '#ffffff')
    for k in range(3):
        y = h + k * 3 + 3; T = np.full((n, w), 5.6); T[0], T[:, 0] = 6.6, 6.6; F = np.full((3, w), 4.2); F[0] = 5.4; F[2] = 1.6; S = np.full((3, n), 3.); S[0] = 4.; S[2] = 1.; at = x - w / 64, z - n / 64
        Q.ground(T, *at, y, CLOTH); Q.front(F, at[0], z + n / 64, y, CLOTH); Q.side(S, x + w / 64, z + n / 64, y, CLOTH); B, C, D = np.full((n, w), np.nan), np.full((3, w), np.nan), np.full((3, n), np.nan)
        if along == 'z':
            B[n - 6:n - 4] = 3.; D[:, 4:6] = 1.6
        else:
            B[:, w - 6:w - 4] = 3.; C[:, w - 6:w - 4] = 2.4
        Q.ground(B, *at, y, blue); Q.front(C, at[0], z + n / 64, y, blue); Q.side(D, x + w / 64, z + n / 64, y, blue)
    Q.outline('#4a4f78', outside=True); L.over(Q)


def pail(L, sx, sy, r=10, n=13, fill=None, handle=True):
    """Small bath bucket of staves with a copper hoop."""
    Q = L.part()
    Q.lathe(sx, sy, n, lambda t: r * (.86 + .14 * t), HINOKI, 4.3, int(sx), ((.18, .36, COPPER, 4.6),), 11)
    Q.disc(sx, sy - n, r, 6.4, HINOKI); Q.disc(sx, sy - n + .6, r - 2, 1.4, HINOKI)
    if fill is not None:
        Q.disc(sx, sy - n + 1.6, r - 3, 4, fill, fn=lambda a, b: np.where((b < -.2) & (a < .2), 5.6, np.where(b > .5, 3., 4.)))
    else:
        Q.disc(sx + 1, sy - n + 1.8, r - 4, 2.6, HINOKI)
    Q.outline(outside=True); L.over(Q)


def yuzu(L, sx, sy, seed=0, r=4.2):
    """A yuzu floating in the bath, with its ring on the water."""
    for k in range(-7, 8):
        if abs(k) > 3:
            L.dot(sx + k, sy + (1 if abs(k) < 6 else 0), '#bdebdf')
    Q = L.part(); a, b = (Q.px + .5 - sx) / r, (Q.py + .5 - (sy - 2.5)) / (r * .9); ok = (a * a + b * b <= 1) & (Q.py <= sy)
    lv = 4 - a * 1.3 - b * 1.5; lv = np.where((iso.rnd(Q.px, Q.py, seed) > .86), lv - .9, lv); Q.rgb[ok] = YUZU[np.clip(np.round(lv[ok]).astype(int), 1, 7)]; Q.on |= ok; Q.outline('#7a4a1e', outside=True); Q.on &= Q.py <= sy; L.over(Q)
    L.dot(sx - 1, sy - 7, '#2f6a45', 2); L.dot(sx + 1, sy - 8, '#6aa85d', 2)


def tub(x0, z0, x1, z1, h=26, wet=True, props=()):
    """Four-seat bath of hinoki. The body covers the rectangle, its rim stands at height h, the water 7 below."""
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2); w, n, t = round((x1 - x0) * 32), round((z1 - z0) * 32), 13; e = 2 / 32; seed = w * 3 + n
    F, S = tub_face(w - 4, h - 5, seed, 3.6, 0), tub_face(n - 4, h - 5, seed + 1, 2.5, 1)
    L.front(F, x0 + e, z1 - e, h - 5, HINOKI); L.side(S, x1 - e, z1 - e, h - 5, HINOKI)
    for y in (h - 10, 7):                                                                  # hoops stand out by a pixel
        L.front(braid(w - 4, 0), x0 + e, z1 - e + 1 / 32, y, BAMBOO); L.side(braid(n - 4, 3) - 1, x1 - e + 1 / 32, z1 - e, y, BAMBOO)
    a, b, c, d = x0 + t / 32, z0 + t / 32, x1 - t / 32, z1 - t / 32; iw, idp = w - 2 * t, n - 2 * t
    if wet:
        L.front(slats(iw, 8, seed + 5, 13, 2.4), a, b, h, HINOKI); L.side(slats(idp, 8, seed + 6, 13, 1.6), a, d, h, HINOKI)
        W_ = pool(iw, idp, 3, 2.5, 1., 17); v, u = np.mgrid[0:idp, 0:iw]
        far = np.minimum(u, v); W_ = np.where(far < 1, 6.3, np.where(far < 5 + 1.6 * np.sin((u + v) * .3), W_ - 1.3, W_)); L.ground(W_, a, b, h - 7, WATER)
    else:
        L.front(slats(iw, 23, seed + 5, 13, 2.6), a, b, h, HINOKI); L.side(slats(idp, 23, seed + 6, 13, 1.8), a, d, h, HINOKI); B = floor_boards(iw, idp, 5, 11, 200, 2.8); f = np.minimum(*np.mgrid[0:idp, 0:iw]); B = np.where(f < 4, B - 1.4, B); L.ground(B, a, b, 4, HINOKI)
    R = rim(w, n, t, seed); L.ground(R, x0, z0, h, HINOKI)
    L.front(np.stack([np.full(w, 5.8), *board(w, 3, seed + 9, 4.1, .8, False), np.full(w, 2.2)]), x0, z1, h, HINOKI); L.side(np.stack([np.full(n, 4.6), *board(n, 3, seed + 8, 3., .8, False), np.full(n, 1.4)]), x1, z1, h, HINOKI)
    L.outline()
    p, q = P(x1, z1, h), P(x1, z1, 0)
    for y in range(p[1] + 1, q[1] - 4):                                                    # the near corner catches the light
        L.dot(p[0], y, '#f5d493' if y < p[1] + 5 else '#e6b673')
    if wet:
        for k, (u, v) in enumerate(((.46, .3), (.54, .72), (.2, .5))):
            s = P(a + (c - a) * u, b + (d - b) * v, h - 7); yuzu(L, s[0], s[1], k)
    for kind, u, v in props:
        if kind.startswith('towel'):
            towel(L, u, v, h, kind[-1])
        elif kind == 'pail':
            s = P(u, v, h); pail(L, s[0], s[1] + 4, fill=WATER if wet else None)
    L.stamp()


def duckboard(x0, z0, x1, z1, h=9):
    """Slatted step in front of a bath."""
    L = Layer(x0, z0); w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); along = w >= n; a, b = (w, n) if along else (n, w); T = np.full((b, a), 0.)
    m = 3 if b >= 16 else 1; s = b // m
    for i in range(m):
        B = board(a, s - (m > 1), 70 + i, 5.1, .9); B[-1] = 2.4 if m > 1 else 6.2; T[i * s:i * s + len(B)] = B
    T = T if along else T.T
    L.front(np.stack([np.full(w, 5.), *board(w, 3, 80, 3.9, .8, False), *board(w, 3, 82, 3.4, .8, False), *[np.where((np.arange(w) % max(8, w - 6) < 6), 2.6, 0.)] * (h - 7)]), x0, z1, h, HINOKI); L.side(np.stack([np.full(n, 4.), *board(n, 3, 81, 2.9, .8, False), *board(n, 3, 83, 2.4, .8, False), *[np.where((np.arange(n) % max(8, n - 6) < 6), 1.8, 0.)] * (h - 7)]), x1, z1, h, HINOKI)
    L.ground(T, x0, z0, h, HINOKI); L.outline(); L.stamp()


# ---------- floors, stone, channels ----------
LAYOUTS = (((0, 0, 32, 32),), ((0, 0, 20, 32), (20, 0, 12, 18), (20, 18, 12, 14)), ((0, 0, 32, 17), (0, 17, 15, 15), (15, 17, 17, 15)), ((0, 0, 14, 14), (14, 0, 18, 14), (0, 14, 32, 18)), ((0, 0, 32, 32),), ((0, 0, 17, 20), (17, 0, 15, 32), (0, 20, 17, 12)), ((0, 0, 13, 32), (13, 0, 19, 32)), ((0, 0, 32, 13), (0, 13, 19, 19), (19, 13, 13, 19)))


def slate_tile(i):
    return paved(32, 32, LAYOUTS[i % len(LAYOUTS)], 20 + i, 3.7)


def curb(mask, g, seed):
    """Stone border of a channel tile with the water course left open (NaN)."""
    L = np.full((32, 32), 1.); c = 32 - g; joins = (mask & 8, mask & 1, mask & 4, mask & 2)  # -x, +x, -z, +z
    def put(x, y, w, n, k):
        S = flagstone(w, n, seed + k, 4.4, 1, 0.); L[y:y + n, x:x + w] = np.where(np.isnan(S), 1., S)
    for k, (x, y) in enumerate(((0, 0), (c, 0), (0, c), (c, c))):
        put(x, y, g, g, k)
    mid = c - g
    for k, (on, x, y, w, n) in enumerate(((joins[0], 0, g, g, mid), (joins[1], c, g, g, mid), (joins[2], g, 0, mid, g), (joins[3], g, c, mid, g))):
        if on:
            L[y:y + n, x:x + w] = np.nan
        else:
            put(x, y, w, n, 10 + k)
    L[g:c, g:c] = np.nan
    return L


def channel(x, z, mask, wet, h=6, g=6):
    L = Layer(x + .5, z + .5, 60, 60, 60, 60); C = curb(mask, g, mask * 7 + 3); hole = np.isnan(C)
    face = np.stack([np.full(32, 4.6), *[np.where(np.arange(32) % 11 == 0, 1., 3.2)] * (h - 2), np.full(32, 1.)]); f1, f2 = face.copy(), face - 1; m = slice(g, 32 - g)
    if mask & 2:
        f1[:2, m] = np.nan
    if mask & 1:
        f2[:2, m] = np.nan
    L.front(f1, x, z + 1, h, STONE); L.side(f2, x + 1, z + 1, h, STONE)
    if wet:
        W_ = pool(64, 64, 5, 3.1, .9)[16:48, 16:48]; v, u = np.mgrid[0:32, 0:32]; up, left = ~np.roll(hole, 1, 0), ~np.roll(hole, 1, 1); up[0] = False if mask & 4 else True; left[:, 0] = False if mask & 8 else True
        up2, left2 = np.roll(up, 1, 0), np.roll(left, 1, 1); W_ = np.where(up | left, 1., np.where(up2 | left2, 1.8, W_))
        flow = ((u - v) * .5 + 3 * iso.rnd(np.floor((u + v) / 6), 1)) % 9 < 1.2; W_ = np.where(flow & ~(up | left | up2 | left2) & (iso.rnd(np.floor((u + v) / 5), np.floor((u - v) / 9), 3) > .55), 5.4, W_)
        W_[~hole] = np.nan; L.ground(W_, x, z, h - 2, WATER); rimdark = np.full((32, 32), np.nan)
    else:
        B = paved(32, 32, ((0, 0, 16, 16), (16, 0, 16, 16), (0, 16, 16, 16), (16, 16, 16, 16)), 61, 2.6, .8); B[~hole] = np.nan; L.ground(B, x, z, h - 2, STONE)
    L.ground(C, x, z, h, STONE); edge = np.full((32, 32), np.nan)                           # dark line where the curb meets the course
    for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
        near = np.roll(hole, sh, ax)
        if ax == 0:
            near[0 if sh == 1 else -1] = False
        else:
            near[:, 0 if sh == 1 else -1] = False
        edge[near & ~hole] = .4
    L.ground(edge, x, z, h, STONE); L.stamp()


# ---------- walls ----------
def post(n, w, seed, base=3.4):
    L = board(n + 20, w, seed, base, .8, False, .2).T[:n]; L[:, 0] = base + 1.8; L[:, 1] += .9; L[:, -1] = base - 2.8; L[:, -2] -= 1.2; return L


def beam(w, n, seed, base=3.4, loop=False):
    L = board(w, n, seed, base, .8, False, .2); L[0] = base + 1.9; L[1] += .6; L[-1] = base - 2.8; L[-2] -= .9; return L


def shoji(w, n, seed, branch=False):
    """Paper window with a lattice; on some the shadow of a plum branch falls on the paper."""
    v, u = np.mgrid[0:n, 0:w]; L = 5.6 - 1.6 * np.clip(np.hypot((u - w * .5) / (w * .62), (v - n * .55) / (n * .72)) - .35, 0, 1.2); r = dice(seed, 4); L = L + (r.random((n, w)) > .965) * .6; L[0:2] -= 1.6; L[:, 0:2] -= 1.1; B = np.zeros((n, w), bool)
    if branch:
        def grow(x, y, a, m, k):
            for i in range(m):
                x += math.cos(a); y += math.sin(a); a += r.uniform(-.16, .16)
                if 1 <= y < n - 1 and 1 <= x < w - 1:
                    B[int(y), int(x)] = True
                    if k == 0:
                        B[int(y) + 1, int(x)] = True
                if k < 2 and i > 4 and i % 9 == 4:
                    grow(x, y, a + r.choice([-.8, .8]), m // 2, k + 1)
                elif k and i % 6 == 3:
                    q = B[max(0, int(y) - 1):int(y) + 2, max(0, int(x) - 1):int(x) + 2]; q[:] = True
        grow(2, n - 10, -.55, 46, 0); L[B] -= 1.3
    lat = np.zeros((n, w), bool); step = 12
    for x in range(step, w - 3, step):
        lat[:, x] = True
    for y in range(11, n - 3, 11):
        lat[y] = True
    return L, lat


def house_wall(w, n, seed, dim=0.):
    """Twelve tiles of inner wall: four bays with posts, a lattice window in every other one, boards at the foot."""
    img = np.zeros((n, w, 3), np.uint8); paint = lambda L, c, x, y: img.__setitem__((slice(y, y + L.shape[0]), slice(x, x + L.shape[1])), c[np.clip(np.round(L - dim).astype(int), 0, 7)])
    r = dice(seed, 21); v, u = np.mgrid[0:n, 0:w]; trowel = np.sin(u * .13 + 2 * np.sin(v * .09)) + np.sin(v * .31 + u * .05); L = np.where(trowel > 1.25, 5.3, np.where(trowel < -1.35, 3.9, 4.6)) + (r.random((n, w)) > .985) * -1.; paint(L, PLASTER, 0, 0)
    foot, top = 30, 9; bay = w // 4
    paint(slats(w, foot, seed + 2, 12, 3.3, .4, .9), DARK, 0, n - foot); paint(beam(w, 6, seed + 3, 4.1), DARK, 0, n - foot - 5); paint(beam(w, 5, seed + 4, 3.), DARK, 0, n - 5)
    for k in range(4):
        x = k * bay
        paint(np.array([[2.6], [3.2], [3.9]]) * np.ones((3, bay)), PLASTER, x, top)                # shade under the beam
        if k % 2:
            a, b, ww, hh = x + 15, 31, bay - 28, 46; paint(np.full((hh + 8, ww + 8), 2.), DARK, a - 4, b - 4); paint(beam(ww + 12, 5, seed + 30 + k, 4.2), DARK, a - 6, b - 6); paint(beam(ww + 12, 6, seed + 40 + k, 4.4), DARK, a - 6, b + hh + 1)
            paint(post(hh + 2, 4, seed + 50 + k, 3.8), DARK, a - 4, b - 1); paint(post(hh + 2, 4, seed + 60 + k, 3.4), DARK, a + ww, b - 1)
            S, lat = shoji(ww, hh, seed + k, k == 1); paint(S + dim * .5, PAPER, a, b); ys, xs = np.nonzero(lat); img[ys + b, xs + a] = DARK[3]; ok = xs + 1 < ww; shade = img[ys[ok] + b, xs[ok] + a + 1]; img[ys[ok] + b, xs[ok] + a + 1] = np.where(lat[ys[ok], xs[ok] + 1][:, None], shade, PAPER[3])
            mid = ww // 2; paint(post(hh, 4, seed + 70 + k, 4.), DARK, a + mid - 2, b); paint(np.full((7, ww + 2), 4.2) - np.arange(7)[:, None] * .35, PLASTER, a - 1, b + hh + 7) if n - foot - 5 > b + hh + 14 else None
        paint(post(n, 8, seed + 10 + k, 3.6), DARK, x, 0)
        for y in (top + 2, n - foot - 3):
            img[y:y + 2, x + 3:x + 5] = DARK[6]; img[y + 2, x + 3:x + 5] = DARK[1]          # peg heads
    paint(post(n, 6, seed + 15, 3.4), DARK, w - 6, 0); paint(beam(w, top, seed + 5, 4.), DARK, 0, 0)
    return img


def lay_rgb(L, img, where, *at):
    """Puts a ready-coloured flat picture on a wall: where is L.front or L.side."""
    flat = img.reshape(-1, 3); colours, idx = np.unique(flat, axis=0, return_inverse=True); n, w = img.shape[:2]; keep = L._lay
    def lay(T, col, row, _c, where=None):
        ok = (col >= 0) & (col < w) & (row >= 0) & (row < n); L.rgb[ok] = img[row[ok], col[ok]]; L.on |= ok
    L._lay = lay; where(np.zeros((n, w)), *at, None); L._lay = keep


def cliff_face(w, n, seed):
    """Rough rock in lit blocks with dark cracks, icicles and snow on its ledges."""
    img = np.zeros((n, w, 3), np.uint8); v, u = np.mgrid[0:n, 0:w]; sx, sy = 24., 17.; gx, gy = u / sx + .28 * np.sin(v * .13 + seed), v / sy + .2 * np.sin(u * .09); cols = w // int(sx); cx, cy = np.floor(gx), np.floor(gy)
    best, sec, ax, ay, tone = np.full(u.shape, 9.), np.full(u.shape, 9.), np.zeros(u.shape), np.zeros(u.shape), np.zeros(u.shape)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            a, b = cx + i, cy + j; m = a % cols; qx, qy = a + .1 + .8 * iso.rnd(m, b, seed + 1), b + .1 + .8 * iso.rnd(m, b, seed + 2); d = np.hypot(gx - qx, (gy - qy) * 1.1); near = d < best
            sec = np.where(near, best, np.minimum(sec, d)); ax, ay, tone = np.where(near, gx - qx, ax), np.where(near, gy - qy, ay), np.where(near, iso.rnd(m, b, seed + 3), tone); best = np.where(near, d, best)
    facet = -ax * 1.5 - ay * 2.3 + .5 * np.sign(np.sin(ax * 7 + tone * 9) + np.sin(ay * 6 + tone * 5)); L = 3.2 + tone * 1.1 + np.clip(facet, -1.7, 1.9) + (iso.rnd(np.floor(u / 2), v, seed) > .9) * .7; crack = sec - best; L = np.where(crack < .06, .3, np.where(crack < .13, np.where(ay < 0, L + 1.2, L - 1.2), L)); L -= np.clip((v - n + 16) / 8, 0, 2)
    img[:] = STONE[np.clip(np.round(L).astype(int), 0, 7)]
    r = dice(seed, 33); lip = 7 + wave(w, 22, r, True) * 3 + wave(w, 7, r, True) * 1.6; snow = v < lip[None]; S = np.where(v < lip[None] - 4, 6., np.where(v < lip[None] - 1.5, 5., 3.)); img[snow] = SNOW[np.round(S[snow]).astype(int)]
    for y0 in range(1, n // int(sy) + 1):                                                  # snow on ledges: where a block's top edge lies
        ledge = (ay < -.22) & (crack < .3) & (cy == y0) & (iso.rnd(cx % cols, cy, seed + 8) > .62) & ~snow; img[ledge] = SNOW[np.where(crack[ledge] < .13, 3, 5)]
    for x in range(5, w - 3):
        if iso.rnd(x, 1, seed) > .9:
            m = int(5 + 13 * iso.rnd(x, 2, seed)); y = int(lip[x])
            for i in range(m):
                img[min(n - 1, y + i), x] = SNOW[6 if i < m * .5 else 4]
                if i < m * .55:
                    img[min(n - 1, y + i), x + 1] = SNOW[2]
    return img


# ---------- standing paper lamp ----------
def floor_lamp(x, z):
    """Andon: a paper lamp in a dark frame on four feet."""
    L = Layer(x, z, 40, 110, 40, 20); s = .155; a, b, c, d = x - s, z - s, x + s, z + s; w = round(s * 64)
    L.front(np.full((4, w), 3.), a, d, 5, DARK); L.side(np.full((4, w), 2.), c, d, 5, DARK); L.ground(np.full((w, w), 5.), a, b, 5, DARK)
    for dark, paint, at in ((0, L.front, (a, d)), (1.2, L.side, (c, d))):
        n = 40; v, u = np.mgrid[0:n, 0:w]; T = 6.4 - 2.6 * np.hypot((u - w / 2) / w, (v - n * .55) / n * 1.1) * 1.6 - dark * .7; paint(T, *at, 47, PAPER); F = np.full((n, w), np.nan); F[:, 0] = 3.6 - dark; F[:, -1] = 1.6; F[0:2] = 4.4 - dark; F[2] = 1.4; F[-2:] = 3. - dark; F[14], F[27] = 2.6 - dark, 2.6 - dark; F[:, w // 2] = np.where(np.isnan(F[:, w // 2]), 2.8 - dark, F[:, w // 2]); paint(F, *at, 47, DARK)
    T = np.full((w + 4, w + 4), 5.); T[0], T[:, 0], T[-1], T[:, -1] = 6, 6, 3, 3; T[3:-3, 3:-3] = 1.; e = 2 / 32; L.front(np.array([[5.], [3.], [1.4]]) * np.ones((3, w + 4)), a - e, d + e, 50, DARK); L.side(np.array([[3.6], [2.], [1.]]) * np.ones((3, w + 4)), c + e, d + e, 50, DARK); L.ground(T, a - e, b - e, 50, DARK); L.outline(outside=True); L.stamp()
