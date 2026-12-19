"""Furniture, the gate, trees and stones of the inn, drawn with the kit in fine.py. Positions are map tiles, heights are pixels.
`turn` is the side the entrance looks to: 0 lower left, 1 lower right, 2 upper right, 3 upper left."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import iso
from iso import P, rgb
from fine import *

TATAMI = ramp('#3c4a3a', '#5a6845', '#7d8852', '#9ba161', '#b3b676', '#c6c78b', '#d8d7a4', '#e9e7c2')
PAPERC = ramp('#a38678', '#c4a68e', '#dcc6a8', '#ecdabc', '#f6e9cf', '#fbf2e0', '#fffaf0', '#ffffff')
INDIGO = ramp('#151b38', '#1f2c56', '#2b4078', '#3a5798', '#5274b6', '#7597cf', '#a4bfe4', '#dbe8f8')
CRIMSON = ramp('#35111f', '#5a1a2a', '#832736', '#ab3a41', '#c9554f', '#de7a68', '#efa78d', '#fbd9c0')
CLAY = ramp('#2b1a20', '#4b2c2c', '#704437', '#946145', '#b58159', '#d0a377', '#e6c59c', '#f7e6c8')
TILEW = ramp('#5f6f8c', '#8b9bb4', '#b3c0d1', '#d0dae5', '#e4ebf1', '#f1f5f8', '#fbfdfe', '#ffffff')
EMBER = ramp('#2a1018', '#6b1f1c', '#b03a1f', '#e2661f', '#f79a32', '#ffc95c', '#ffe9a0', '#fffbe0')
BROTH = ramp('#6b2f1c', '#974a23', '#c26f2c', '#dd9440', '#ecb25a', '#f7cf7f', '#fde7ae', '#fffbe6')
PINE = ramp('#0f1e2b', '#16313b', '#1f464a', '#2c5f58', '#427c69', '#64997c', '#92ba97', '#cadbbf')
BARK = ramp('#231a24', '#382a31', '#4f3b3d', '#68504b', '#836a5e', '#a08876', '#bfab97', '#dfd1bd')
GOLD = ramp('#4a2a1c', '#7c4a1f', '#ad7226', '#d69d35', '#efc24f', '#fbde7d', '#fff2b6', '#ffffff')
ROOF = ramp('#1b2036', '#2a3350', '#3c4868', '#516082', '#6b7c9e', '#8d9dbb', '#b4c1d6', '#dde6f0')
FIELD = ramp('#8199c2', '#a9bcda', '#c9d7ea', '#dce6f3', '#e5edf7', '#ecf2fa', '#f4f8fd', '#ffffff')          # snow on the ground: closer steps than SNOW, so it stays calm
PLUM = ramp('#5c1f3c', '#8f3557', '#c25a7c', '#e387a0', '#f3aebf', '#fbd0d8', '#fee9ec', '#ffffff')


PLOT = 12


class Pic:
    """A flat coloured picture for one face of a thing; dim lowers every level for the side away from the light."""
    def __init__(self, w, n, dim=0.):
        self.w, self.n, self.dim, self.a = w, n, dim, np.zeros((n, w, 3), np.uint8)

    def paint(self, L, c, x=0, y=0):
        L = np.asarray(L, float); n, w = L.shape; x0, y0, x1, y1 = max(0, x), max(0, y), min(self.w, x + w), min(self.n, y + n)
        if x1 > x0 and y1 > y0:
            q = L[y0 - y:y1 - y, x0 - x:x1 - x]; ok = ~np.isnan(q); part = self.a[y0:y1, x0:x1]; part[ok] = c[np.clip(np.round(q[ok] - self.dim).astype(int), 0, 7)]
        return self

    def rect(self, x, y, w, n, level, c):
        return self.paint(np.full((n, w), float(level)), c, x, y)

    def frame(self, x, y, w, n, seed, base=3.8, t=4, c=DARK):
        self.paint(beam(w, t, seed, base), c, x, y); self.paint(beam(w, t, seed + 1, base - .4), c, x, y + n - t); self.paint(post(n, t, seed + 2, base), c, x, y); self.paint(post(n, t, seed + 3, base - .3), c, x + w - t, y); return self

    def rows(self, art, colours, x, y):
        for j, r in enumerate(art):
            for i, ch in enumerate(r):
                if ch != '.' and 0 <= y + j < self.n and 0 <= x + i < self.w:
                    self.a[y + j, x + i] = rgb(colours[ch])
        return self


def face(L, pic, kind, *at):
    lay_rgb(L, pic.a, L.front if kind == 'front' else L.side, *at)


def faces(L, x0, z0, x1, z1, h0, h1, turn, fore, back=None, end=None):
    """The two visible sides of a block; each picture is a function of (width, height, dim)."""
    w, n, t = round((x1 - x0) * 32), round((z1 - z0) * 32), h1 - h0; back, end = back or fore, end or back or fore
    face(L, [fore, end, back, end][turn](w, t, 0.), 'front', x0, z1, h1); face(L, [end, fore, end, back][turn](n, t, 1.), 'side', x1, z1, h1)


def planked(w, n, seed, base=4., across=10):
    """Table or counter top: a few long boards along its longer side, with lit front edges."""
    a, b = (w, n) if w >= n else (n, w); k = max(1, round(b / across)); ys = [round(b * i / k) for i in range(k + 1)]; T = np.vstack([board(a, ys[i + 1] - ys[i], seed + i, base + (.35 if i % 2 else -.1), .85, True, .25) for i in range(k)]); T = T if w >= n else T.T
    T[-1], T[:, -1] = base + 2, base + 1.5; T[0] = np.maximum(T[0], base + .6); return T


def wooden(c=DARK, base=3.6, seed=0):
    return lambda w, n, dim: Pic(w, n, dim).paint(beam(w, n, seed, base) if n < 14 else slats(w, n, seed, 12, base, .4), c)


def block(L, x0, z0, x1, z1, h0, h1, c=DARK, base=4., seed=0, top=None, sides=None, line=True, across=10):
    """A wooden block with its own outline."""
    Q = L.part(); w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); faces(Q, x0, z0, x1, z1, h0, h1, 0, sides or wooden(c, base - .5, seed)); Q.ground(planked(w, n, seed + 5, base, across) if top is None else top, x0, z0, h1, c)
    if line:
        Q.outline()
    L.over(Q)


def emblem_im(name, size=1):
    """The picture of a room, the same as on its key."""
    import scene
    keep = iso.img; iso.img = Image.new('RGBA', (16 * size, 16 * size)); scene.emblem(0, 0, name, size); im, iso.img = iso.img, keep; return im


def text_im(text, size, c):
    f = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', size); im = Image.new('RGBA', (size * len(text) + 6, size + 8)); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((2, 0), text, fill=c, font=f); return im.crop(im.getbbox())


def stick(pic, im, x, y):
    a = np.asarray(im); ys, xs = np.nonzero(a[..., 3]); ok = (ys + y < pic.n) & (xs + x < pic.w) & (ys + y >= 0) & (xs + x >= 0); pic.a[ys[ok] + y, xs[ok] + x] = a[ys[ok], xs[ok], :3]; return pic


# ---------- floor of straw mats ----------
def tatami(w, n, seed):
    """Eight mats in the lucky layout, no four corners meeting; woven lines run along each mat, cloth on its long edges."""
    L, cloth = np.zeros((n, w)), np.zeros((n, w), bool); a, b = w // 4, n // 4; r = dice(seed, 2)
    for k, (x, y, p, q) in enumerate(((0, 0, a, 2 * b), (a, 0, a, 2 * b), (2 * a, 0, 2 * a, b), (2 * a, b, 2 * a, b), (0, 2 * b, 2 * a, b), (0, 3 * b, 2 * a, b), (2 * a, 2 * b, a, 2 * b), (3 * a, 2 * b, a, 2 * b))):
        lie = p >= q; m, s = (p, q) if lie else (q, p); u, v = np.arange(m)[None], np.arange(s)[:, None]; M = 4.3 + r.uniform(-.35, .35) + np.where(v % 2, .45, -.2) + (wave(m, 30, r)[None] > .55) * .4 - (wave(m, 9, r)[None] * np.sin(v * .7) > .75) * .5 + np.zeros((s, m)); C = np.zeros((s, m), bool); C[:3] = C[-3:] = True
        M[:3] = np.array([2.2, 1.6, .8])[:, None]; M[-3:] = np.array([2.6, 1.8, .6])[:, None]; M[1, ::5] = 4.; M[-2, 2::5] = 4.; M[3] = 5.8; M[:, 0] = np.where(C[:, 0], M[:, 0], 5.6); M[:, -1] = np.where(C[:, -1], M[:, -1], 2.6)
        L[y:y + q, x:x + p] = M if lie else M.T; cloth[y:y + q, x:x + p] = C if lie else C.T
    return L, cloth


def platform(x0, z0, x1, z1, h, seed):
    """Raised mat floor in a wooden frame."""
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 240, 160, 240, 160); w, n, t = round((x1 - x0) * 32), round((z1 - z0) * 32), 5
    faces(L, x0, z0, x1, z1, 0, h, 0, lambda w, n, dim: Pic(w, n, dim).paint(beam(w, n - 3, seed, 3.9), DARK).paint(beam(w, 3, seed + 1, 1.8), DARK, 0, n - 3)); F = np.full((n, w), np.nan); v, u = np.mgrid[0:n, 0:w]; d = np.stack([v, n - 1 - v, u, w - 1 - u]); near, who = d.min(0), d.argmin(0)
    for k, (B, along) in enumerate(((board(w, t, seed + 3, 4.4, .8), u), (board(w, t, seed + 4, 4.6, .8), u), (board(n, t, seed + 5, 4.4, .8), v), (board(n, t, seed + 6, 4.3, .8), v))):
        m = (near < t) & (who == k); F[m] = B[near[m], along[m]]
    F[-1], F[:, -1] = 6.2, 5.6; T, C = tatami(w - 2 * t, n - 2 * t, seed); T[0], T[:, 0] = np.minimum(T[0], 1.4), np.minimum(T[:, 0], 1.4); A, B = np.where(C, np.nan, T), np.where(C, T, np.nan); L.ground(A, x0 + t / 32, z0 + t / 32, h, TATAMI); L.ground(B, x0 + t / 32, z0 + t / 32, h, INDIGO); L.ground(F, x0, z0, h, DARK); L.outline(); L.stamp()


def turned(T, turn):
    """A picture given from the back (row 0) to the entrance side, laid for a quarter turn."""
    return [T, T.T[::-1], T[::-1, ::-1], T.T[:, ::-1]][turn]


FLOWER = {'snow': ('..#..', '#.#.#', '.###.', '#.#.#', '..#..'), 'camellia': ('.##..', '####.', '##o##', '.####', '..##.'), 'plum': ('.#.#.', '##o##', '.ooo.', '##o##', '.#.#.')}


def futon(x0, z0, x1, z1, h, turn, kind):
    """Mattress, pillow and a thick quilt with the sign of the room, its top folded back."""
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 110, 90, 110, 90); c = {'snow': INDIGO, 'camellia': CRIMSON, 'plum': PLUM}[kind]; w, n = round(min(x1 - x0, z1 - z0) * 32), round(max(x1 - x0, z1 - z0) * 32); r = dice(len(kind), w)
    def soft(T, k=3):
        m, q = T.shape; v, u = np.mgrid[0:m, 0:q]; a, b = np.minimum(u, q - 1 - u), np.minimum(v, m - 1 - v); T = T.copy(); T[(a < k) & (b < k) & (np.hypot(k - a, k - b) > k + .3)] = np.nan; return T
    def pad(T, x, z, h0, h1, colours, edge):
        m, q = T.shape; Q = L.part()
        for y in range(h0, h1 + 1):
            S = np.where(np.isnan(T), np.nan, edge + (1.2 if y == h1 - 1 else -1. if y == h0 else 0)); Q.ground(S, x, z, y, colours)
        Q.ground(T, x, z, h1, colours); Q.outline(); L.over(Q)
    M = np.full((n, w), 5.); v, u = np.mgrid[0:n, 0:w]; M += .5 * np.sin(u * .4 + v * .09) + (wave(n, 13, r)[:, None] > .4) * .5; pad(turned(soft(M), turn), x0, z0, h, h + 5, CLOTH, 3.2)
    def spot(u0, v0, p, q):                                                                # far corner on the map of a local rectangle in pixels
        a, b = [(u0, v0), (v0, w - u0 - p), (w - u0 - p, n - v0 - q), (n - v0 - q, u0)][turn]; return x0 + a / 32, z0 + b / 32
    p, q = w - 12, 17; V, U_ = np.mgrid[0:q, 0:p]; K = 5.2 + 1.3 * (1 - np.hypot((U_ - p / 2) / (p / 2), (V - q / 2) / (q / 2))) - (np.abs(np.hypot((U_ - p / 2) * .55, V - q / 2) - 4.5) < .7) * .9; pad(turned(soft(K, 4), turn), *spot(6, 3, p, q), h + 5, h + 10, CLOTH, 3.4)
    p, q = w + 4, n - 27; V, U_ = np.mgrid[0:q, 0:p]; D = 3.2 + 1.5 * np.sin(np.pi * np.clip(U_ / p, 0, 1)) ** .7 - .9 * (V > q - 7) + .55 * np.sin(U_ * .23 + 2.2 * np.sin(V * .07)) * (V > 12)
    D[:, 0], D[:, -1], D[-1] = 2., 1.4, 1.4; D[13:][(V[13:] % 18) < 1] -= 1.; D[13:][(V[13:] % 18) == 1] += .7
    for j, y in enumerate(range(17, q - 8, 13)):
        for x in range(5 + (j % 2) * 8, p - 8, 16):
            for b, row in enumerate(FLOWER[kind]):
                for a, ch in enumerate(row):
                    if ch != '.':
                        D[y + b, x + a] = 6.6 if ch == '#' else 7.4
    D = soft(D); Q = L.part(); at = spot(-2, 27, p, q); D2 = turned(D, turn)
    for y in range(h + 4, h + 12):
        Q.ground(np.where(np.isnan(D2), np.nan, 2.6 if y == h + 10 else 1.8 if y > h + 4 else .6), *at, y, c)
    Q.ground(D2, *at, h + 12, c); fold = np.full((q, p), np.nan); fold[:11] = 5.2 + .9 * np.sin(U_[:11] * .19) * .6; fold[0] = 6.6; fold[10] = 2.4; fold[9] = 4.; fold[:, 0] = np.where(np.isnan(fold[:, 0]), np.nan, 3.4); Q.ground(turned(np.where(np.isnan(D), np.nan, fold), turn), *at, h + 13, CLOTH); Q.outline(); L.over(Q); L.stamp()


def low_screen(w, n, dim):
    """Paper screen round a room: thin lattice, boards at the foot, a rail on top."""
    p = Pic(w, n, dim * .55); v, u = np.mgrid[0:n, 0:w]; p.paint(4.6 + (iso.rnd(u, v, 3) > .97) * .8 - .7 * (v < 9) + .4 * np.sin(u * .05), PAPERC); p.dim = dim
    for x in range(0, w, 13):
        p.paint(np.full((n, 1), 3.2), DARK, x, 0); p.paint(np.full((n, 1), 2.4), PAPERC, x + 1, 0)
    for y in range(14, n - 12, 9):
        p.paint(np.full((1, w), 3.2), DARK, 0, y); p.paint(np.full((1, w), 2.6), PAPERC, 0, y + 1)
    for x in range(0, w + 1, 52):
        p.paint(post(n, 4, x, 3.8), DARK, min(x, w - 4), 0)
    p.paint(slats(w, 9, 5, 14, 3.4, .3, .7), DARK, 0, n - 9); p.paint(beam(w, 2, 8, 3.6), DARK, 0, n - 10); p.paint(beam(w, 5, 9, 4.4), DARK, 0, 0); return p


def screen_x(x, z0, z1, h0, h1):
    L = Layer(x, z0, 200, 80, 40, 140); Q = L.part(); n = round((z1 - z0) * 32); face(Q, low_screen(n, h1 - h0, 1.), 'side', x, z1, h1); T = np.full((n, 4), 5.); T[:, 0] = 6.2; T[:, -1] = 3.6; Q.ground(T, x - 4 / 32, z0, h1, DARK); Q.outline(); Q.stamp()


def screen_z(x0, x1, z, h0, h1):
    L = Layer(x0, z, 40, 80, 200, 140); Q = L.part(); n = round((x1 - x0) * 32); face(Q, low_screen(n, h1 - h0, 0.), 'front', x0, z, h1); T = np.full((4, n), 5.); T[0] = 6.2; T[-1] = 3.8; Q.ground(T, x0, z - 4 / 32, h1, DARK); Q.outline(); Q.stamp()


def sill(x0, z0, x1, z1, h=20):
    """Low panel on the sides of a room that face the viewer."""
    def panel(w, n, dim):
        p = Pic(w, n, dim).paint(slats(w, n, w, 11, 3.3, .35, .8), DARK); p.paint(beam(w, 5, 3, 4.3), DARK); p.paint(beam(w, 4, 4, 3.2), DARK, 0, n - 4)
        for x in (0, w - 5) if w > 20 else ():
            p.paint(post(n, 5, 6 + x, 4.), DARK, x, 0)
        return p
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 140, 90, 140, 90); block(L, x0, z0, x1, z1, 0, h, DARK, 4.6, 12, sides=panel); L.stamp()


def pillar(x, z, h, s=.1, c=DARK, base=4.):
    L = Layer(x, z, 30, h + 30, 30, 30); block(L, x - s, z - s, x + s, z + s, 0, h, c, base, 3, sides=lambda w, n, dim: Pic(w, n, dim).paint(post(n, w, 5, base), c)); s_ = P(x + s, z + s, h)
    for y in range(s_[1] + 1, s_[1] + h - 2):
        L.dot(s_[0], y, DARK[6] if y < s_[1] + 5 else DARK[5])
    L.stamp()


def plaque(x, z, h, kind):
    """Wooden board with the picture that matches the key, hung from a post."""
    s = P(x, z, h); L = Layer(x, z, 40, h + 50, 40, 20); Q = L.part(); B = planked(29, 29, 3, 4.6, 10); B[0], B[:, 0], B[-1], B[:, -1] = 6.4, 5.8, 2.4, 2.6; F = B.copy(); F[4:25, 4:25] = np.nan; Q.flat(np.full((29, 29), 5.2), s[0], s[1] + 28, PAPERC); Q.flat(F, s[0], s[1] + 28, DARK); G = np.full((29, 29), np.nan); G[4, 4:25] = 2.6; G[4:25, 4] = 2.8; Q.flat(G, s[0], s[1] + 28, PAPERC); Q.paste(emblem_im(kind), s[0] - 8, s[1] + 6); Q.outline(outside=True); L.over(Q)
    for a in (-9, 8):
        for k in range(5):
            L.dot(s[0] + a, s[1] - 1 - k, GOLD[4 if k % 2 else 2])
    L.stamp()


# ---------- small things ----------
def bedside(x, z, h):
    """Little paper lamp on the floor."""
    L = Layer(x, z, 20, h + 50, 20, 20); s = P(x, z, h); Q = L.part(); Q.lathe(s[0], s[1], 19, lambda t: 6.5 + 2 * math.sin(t * 3.1), PAPER, 4.6, 2, tuple((k, k + .05, DARK, 3.4) for k in (0, .3, .6)) + ((.93, 1, DARK, 4.),)); Q.disc(s[0], s[1] - 19, 5, 1, DARK); Q.outline(outside=True); L.over(Q); L.stamp()


def tea_tray(x, z, h):
    """Low tray table with a pot and two cups."""
    L = Layer(x, z, 40, h + 40, 40, 30); block(L, x - .42, z - .42, x + .42, z + .42, h, h + 8, CRIMSON, 3.4, 4, top=np.pad(np.full((23, 23), 2.6), 2, constant_values=4.6)); s = P(x - .05, z - .1, h + 8); teapot(L, s[0], s[1])
    for a, b in ((.22, -.05), (-.02, .26)):
        q = P(x + a, z + b, h + 8); cup(L, q[0], q[1])
    L.stamp()


def teapot(L, sx, sy, c=IRON):
    Q = L.part(); Q.lathe(sx, sy, 9, lambda t: 4.5 + 3.6 * math.sin(min(1, t * 1.15 + .1) * 3.1) ** .8, c, 3.2, 1); Q.disc(sx, sy - 9, 4, 5, c); Q.dot(sx - 1, sy - 12, c[5], 2, 2)
    for k, (a, b) in enumerate(((8, -6), (9, -7), (10, -8), (10, -9))):
        Q.dot(sx + a, sy + b, c[4], 2)
    for k in range(-6, 7):
        Q.dot(sx + k, sy - 11 - round(5 * math.sqrt(max(0, 1 - (k / 6.5) ** 2))), GOLD[3 if k < 0 else 2])
    Q.outline(outside=True); L.over(Q)


def cup(L, sx, sy, c=TILEW, tea=True):
    Q = L.part(); Q.lathe(sx, sy, 5, lambda t: 2.6 + .9 * t, c, 4.4, 1); Q.disc(sx, sy - 5, 3.4, 6, c); Q.disc(sx, sy - 5, 2.2, 4, LEAF if tea else c); Q.outline('#3a4468', outside=True); L.over(Q)


def bowl(L, sx, sy, food, r=8, c=CRIMSON):
    """A served bowl or plate: noodle, rice, fish, stew."""
    Q = L.part()
    if food == 'fish':
        Q.lathe(sx, sy, 3, lambda t: r * (.6 + .6 * t), TILEW, 4.6, 1); Q.disc(sx, sy - 3, r * 1.2, 6, TILEW); Q.disc(sx, sy - 3, r * 1.2 - 1.6, 4.6, TILEW)
        art = ('...oooooo...o', '.oolllllloo.o', 'olkllbllbllob', '.oolllblloo.o', '...oooooo...o'); pal = {'o': '#7a3f22', 'l': '#d88f45', 'b': '#9c5528', 'k': '#2a1a22'}
        for j, row in enumerate(art):
            for i, ch in enumerate(row):
                if ch != '.':
                    Q.dot(sx - 6 + i, sy - 6 + j, pal[ch])
        Q.dot(sx + 3, sy - 1, LEAF[5], 3); Q.dot(sx + 4, sy - 2, LEAF[6], 2)
    else:
        Q.lathe(sx, sy, 7, lambda t: r * (.5 + .5 * math.sqrt(t)), c, 3.8, 1, ((.72, .84, GOLD, 4.4),)); Q.disc(sx, sy - 7, r, 5.6, c)
        if food == 'rice':
            Q.disc(sx, sy - 7, r - 1.2, 4., CLOTH); Q.disc(sx, sy - 8.6, r - 2, 5., CLOTH); Q.disc(sx - .6, sy - 9.8, r - 3.4, 6.4, CLOTH); Q.dot(sx - 1, sy - 11, CRIMSON[4], 2, 2); Q.dot(sx - 1, sy - 11, CRIMSON[6])
        else:
            red = food == 'spicy'; Q.disc(sx, sy - 7, r - 1.3, 3, CRIMSON if red else BROTH, fn=lambda a, b: np.where(np.sin(a * 9 + 3 * np.sin(b * 5)) > .35, 5.4, 3.4))
            for a, b, col in ((-4, -8, BROTH[6]), (-1, -7, BROTH[6]), (2, -9, '#fffbe6'), (3, -9, YUZU[4]), (-3, -6, LEAF[5]), (1, -6, LEAF[6]), (4, -7, LEAF[4]), (-1, -10, CRIMSON[4])):
                Q.dot(sx + a, sy + b, col, 2 if a < 2 else 1)
    Q.outline(outside=True); L.over(Q)


def branch_vase(L, sx, sy, kind='camellia'):
    Q = L.part(); r = dice(len(kind))
    for dx, dy in ((-8, -27), (-2, -33), (6, -29), (10, -21)):
        Q.stroke((sx, sy - 13), (sx + dx // 2, sy + dy // 2 - 8), BARK[2]); Q.stroke((sx + dx // 2, sy + dy // 2 - 8), (sx + dx, sy + dy), BARK[3])
    for dx, dy, big in ((-8, -28, 1), (-2, -34, 1), (6, -30, 0), (10, -22, 1), (-5, -21, 0), (4, -20, 0)):
        a, b = sx + dx, sy + dy
        if big:
            for j, row in enumerate(('.ddd.', 'dmlmd', 'dlglm', 'dmlmd', '.ddd.')):
                for i, ch in enumerate(row):
                    if ch != '.':
                        Q.dot(a - 2 + i, b - 2 + j, {'d': CRIMSON[2], 'm': CRIMSON[4], 'l': CRIMSON[5], 'g': GOLD[5]}[ch])
            Q.dot(a + 2, b + 3, LEAF[3], 3); Q.dot(a + 3, b + 2, LEAF[5], 2)
        else:
            Q.dot(a, b, CRIMSON[4], 2, 2); Q.dot(a, b, CRIMSON[6]); Q.dot(a - 2, b + 2, LEAF[4], 2)
    Q.lathe(sx, sy, 14, lambda t: 2.6 + 3.8 * math.sin(min(1., t * 1.05 + .12) * 2.6) ** 1.3 + (1.4 if t > .93 else 0), INDIGO, 4., 1, ((.42, .52, TILEW, 4.6),)); Q.outline(outside=True); L.over(Q)


def counter_bell(L, sx, sy):
    Q = L.part(); Q.lathe(sx, sy, 3, lambda t: 10, CRIMSON, 3.6, 2); Q.disc(sx, sy - 3, 10, 5, CRIMSON); Q.lathe(sx, sy - 3, 10, lambda t: 8 * math.sqrt(max(.02, 1 - t * t * .95)), GOLD, 4., 1, ((0, .1, GOLD, 5.4),)); Q.dot(sx - 1, sy - 16, GOLD[5], 2, 3); Q.dot(sx - 4, sy - 10, GOLD[7], 2, 2); Q.outline(outside=True); L.over(Q)


def ledger(L, x, z, h, turn):
    """Open guest book with a brush beside it."""
    T = np.full((17, 26), 5.4); T[:, 12:14] = 3.; T[:, 11], T[:, 14] = 4.2, 6.4; T[0], T[:, 0], T[-1], T[:, -1] = 6.4, 6., 3.2, 3.4
    for y in range(3, 15, 2):
        for a in (2, 16):
            T[y, a:a + 5 + (y * 3 + a) % 4] = 2.2
    Q = L.part(); T = turned(T, turn); n, w = T.shape; at = x - w / 64, z - n / 64
    for y in range(3):
        Q.ground(np.full((n, w), 2. + y), *at, h + y, PAPERC)
    Q.ground(T, *at, h + 3, PAPERC); Q.outline(outside=True); L.over(Q); s = P(x + w / 64 + .12, z, h + 2); Q = L.part(); Q.stroke((s[0] - 6, s[1] + 4), (s[0] + 5, s[1] - 2), CLAY[4], 2); Q.dot(s[0] - 8, s[1] + 4, IRON[1], 3, 2); Q.outline(outside=True); L.over(Q)


# ---------- reception ----------
def key_wall(w, n, dim):
    """Back board with two rows of room keys over a rack of shoe lockers."""
    p = Pic(w, n, dim).paint(slats(w, n, 4, 15, 2.9, .3, .8), DARK)
    for y in (9, 27):
        p.paint(beam(w, 4, y, 4.2), DARK, 0, y); p.paint(np.full((2, w), 1.4), DARK, 0, y + 4)
        for k, x in enumerate(range(12, w - 10, 15)):
            if (k * 7 + y) % 5 == 0:
                p.rect(x + 2, y + 1, 2, 2, 5, GOLD); continue
            col = (INDIGO, CRIMSON, PLUM)[(k + y) % 3]; p.rect(x + 2, y + 1, 2, 3, 5, GOLD); p.rect(x, y + 4, 7, 12, 1, DARK); p.paint(board(5, 10, k, 5., .5, False, 0), HINOKI, x + 1, y + 5); p.rect(x + 2, y + 7, 3, 3, 4.4, col); p.rect(x + 2, y + 7, 1, 1, 6.4, col); p.rect(x + 3, y + 16, 1, 3, 4, col)
    y = 48
    for k, x in enumerate(range(3, w - 14, 16)):
        p.rect(x, y, 15, n - y, .6, DARK); p.paint(planked(13, n - y - 3, k, 4.4, 8), DARK, x + 1, y + 1); p.rect(x + 5, y + 5, 5, 5, 5.4, HINOKI); p.rect(x + 6, y + 7, 3, 1, 1.6, HINOKI)
    p.paint(beam(w, 6, 2, 4.6), DARK); p.paint(beam(w, 4, 11, 4.), DARK, 0, y - 4); p.paint(post(n, 6, 3, 4.), DARK); p.paint(post(n, 6, 4, 3.8), DARK, w - 6, 0); return p


def plain_back(w, n, dim):
    p = Pic(w, n, dim).paint(slats(w, n, 14, 14, 3.4, .4), DARK); p.paint(beam(w, 5, 2, 4.4), DARK); p.paint(beam(w, 4, 6, 3.6), DARK, 0, n // 2 - 2); p.paint(beam(w, 4, 4, 3.), DARK, 0, n - 4); p.paint(post(n, 5, 3, 4.), DARK); p.paint(post(n, 5, 5, 3.8), DARK, w - 5, 0); return p


def key_rack(x0, z0, x1, z1, turn):
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 140, 150, 140, 90); Q = L.part(); faces(Q, x0, z0, x1, z1, 0, 64, turn, key_wall, plain_back, wooden(DARK, 3.6, 9)); w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); Q.ground(planked(w, n, 5, 4.8, 12), x0, z0, 64, DARK); Q.outline(); L.over(Q); L.stamp()


def counter_front(w, n, dim):
    """Lattice panels in a frame, with the indigo cloth of the house in the middle."""
    p = Pic(w, n, dim).paint(np.full((n, w), 1.), DARK)
    for x in range(1, w, 5):
        p.paint(post(n, 3, x, 3.9), DARK, x, 0)
    for k in range(4):
        x = round(k * (w - 6) / 3); p.paint(post(n, 6, 20 + k, 4.2), DARK, x, 0)
    p.paint(beam(w, 5, 2, 4.8), DARK); p.paint(beam(w, 5, 4, 3.7), DARK, 0, n - 5); m = w // 2
    if w > 100:
        C = 2.4 + .9 * np.sin(np.arange(44) * .42)[None] + np.zeros((23, 44)); C[0] = 4.6; C[-1] = .8; C[:, 0], C[:, -1] = 4., .8; C[:, 21:23] = .6; p.paint(C, INDIGO, m - 22, 5); stick(p, recolour(emblem_im('snow'), '#f6f9fe'), m - 8, 9)
    return p


def recolour(im, c):
    a = np.asarray(im).copy(); a[a[..., 3] > 0, :3] = rgb(c); return Image.fromarray(a)


def counter(x0, z0, x1, z1, h, turn, at):
    """Reception counter; at(u, v) gives the place of a thing lying on it."""
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 150, 130, 150, 100); Q = L.part(); faces(Q, x0, z0, x1, z1, 0, h, turn, counter_front, plain_back, wooden(DARK, 3.4, 9)); w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); Q.ground(planked(w, n, 7, 4.8, 9), x0, z0, h, DARK); Q.outline(); L.over(Q)
    things = [(at(.7, 1.5), lambda s, q: branch_vase(L, s[0], s[1] + 3)), (at(2.5, 1.55), lambda s, q: ledger(L, *q, h, turn)), (at(4.3, 1.55), lambda s, q: counter_bell(L, s[0], s[1] + 4))]
    for q, f in sorted(things, key=lambda t: sum(t[0])):
        f(P(*q, h), q)
    L.stamp()


# ---------- kitchen ----------
def stove_front(w, n, dim):
    """Glazed tiles with a few blue ones, two fire mouths, a wooden edge."""
    p = Pic(w, n, dim); r = dice(w, 8)
    for j, y in enumerate(range(5, n, 8)):
        for i, x in enumerate(range(-(j % 2) * 5, w, 10)):
            T = np.full((8, 10), 4.6 + r.uniform(-.4, .4)); T[0], T[:, 0] = 6.2, 5.8; T[-1], T[:, -1] = 1., 1.; T[-2] = 3.4; T[2, 2:4] = 7; p.paint(T, TILEW, x, y)
            if (i * 3 + j * 5) % 7 == 0:
                p.rows(('..b..', '.bwb.', 'bwwwb', '.bwb.', '..b..'), {'b': '#3f68a8', 'w': '#8fbcec'}, x + 2, y + 1)
    if w > 100:
        for x in (round(w * .2), round(w * .62)):
            for j in range(20):
                half = 13 if j > 7 else round(13 * math.sqrt(1 - ((7 - j) / 8.2) ** 2)); y = n - 21 + j
                for i in range(-half - 2, half + 3):
                    inner = abs(i) <= half - (1 if j > 1 else 3)
                    if not inner:
                        p.rect(x + i, y, 1, 1, 3.4 + (i < 0) - (j % 4 == 0) * 1.6, STONE)
                    else:
                        g = j - 10 - 4 * abs(math.sin(i * .9)) - abs(i) * .25; p.rect(x + i, y, 1, 1, dim + (0 if g < -3 else 1 if g < -1 else 2.4 if g < 1 else 3.6 if g < 3 else 5 if g < 6 else 6), EMBER)
            for i in range(-9, 10, 5):
                p.rect(x + i, n - 5, 4, 2, 1.8, BARK); p.rect(x + i, n - 5, 1, 1, 4 + dim, EMBER)
    p.paint(beam(w, 5, 3, 4.6), DARK); p.paint(np.full((2, w), 1.), STONE, 0, n - 1); return p


def stove(x0, z0, x1, z1, h, turn, at):
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 170, 140, 170, 110); Q = L.part(); faces(Q, x0, z0, x1, z1, 0, h, turn, stove_front, stove_front, stove_front); w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); k = max(w, n) // 4; S = [(i * k, 0, k, min(w, n)) if w > n else (0, i * k, min(w, n), k) for i in range(4)]; T = paved(w, n, S, 31, 3.2, 1.); T[-1], T[:, -1] = 5.6, 4.8; Q.ground(T, x0, z0, h, STONE); Q.outline(); L.over(Q)
    def ring(s):
        Q = L.part(); Q.disc(s[0], s[1], 17, 1.2, IRON); Q.disc(s[0], s[1], 14, 2.4, EMBER); L.over(Q)
    def kettle(s):
        ring(s); Q = L.part(); Q.lathe(s[0], s[1], 17, lambda t: 9 + 5.5 * math.sin(min(1, t * 1.1 + .12) * 2.9), IRON, 3.4, 1, ((.5, .56, IRON, 5.4),)); Q.disc(s[0], s[1] - 17, 8, 4.4, IRON); Q.disc(s[0], s[1] - 18, 6, 5.4, IRON); Q.dot(s[0] - 1, s[1] - 23, GOLD[4], 3, 3); Q.dot(s[0] - 1, s[1] - 23, GOLD[6])
        for i in range(6):
            Q.dot(s[0] + 13 + i, s[1] - 10 - i, IRON[5 - i // 3], 3, 2)
        for i in range(-11, 12):
            Q.dot(s[0] + i, s[1] - 20 - round(13 * math.sqrt(max(0, 1 - (i / 11.5) ** 2))), DARK[5 if i < 2 else 3], 1, 2)
        Q.outline(outside=True); L.over(Q)
    def soup(s):
        ring(s); Q = L.part(); Q.lathe(s[0], s[1], 17, lambda t: 14 + 1.2 * t + (1 if t > .92 else 0), COPPER, 4., 2, ((.9, 1, COPPER, 5.6),)); Q.disc(s[0], s[1] - 17, 15.6, 5.8, COPPER); Q.disc(s[0], s[1] - 16, 13.6, 4, BROTH, fn=lambda a, b: np.where(np.sin(a * 11 + 3 * np.sin(b * 6)) > .4, 5.6, np.where(b < -.5, 2.6, 4.)))
        for a, b, c in ((-7, -17, '#fffbe6'), (-6, -17, YUZU[4]), (3, -19, '#fffbe6'), (4, -19, YUZU[4]), (-2, -14, LEAF[5]), (5, -14, LEAF[6]), (-9, -14, LEAF[4]), (0, -20, CRIMSON[4]), (8, -17, CRIMSON[5])):
            Q.dot(s[0] + a, s[1] + b, c, 3 if isinstance(c, str) else 2, 2)
        for a in (-18, 15):
            Q.dot(s[0] + a, s[1] - 14, COPPER[3], 4, 3); Q.dot(s[0] + a, s[1] - 14, COPPER[6], 4)
        for i in range(9):                                                                 # ladle
            Q.dot(s[0] + 6 + i, s[1] - 18 - i * 2, HINOKI[5 if i % 2 else 6], 2, 2)
        Q.outline(outside=True); L.over(Q)
    def rice(s):
        ring(s); Q = L.part(); Q.lathe(s[0], s[1], 13, lambda t: 11 + 3 * math.sin(min(1, t + .2) * 2.2), IRON, 3.2, 3); Q.lathe(s[0], s[1] - 11, 2, lambda t: 17, IRON, 4.4, 3); Q.lathe(s[0], s[1] - 13, 5, lambda t: 13, HINOKI, 4., 4); T = board(27, 27, 3, 5.4, .9, False, 0); Q.disc(s[0], s[1] - 18, 13, 5, HINOKI, fn=lambda a, b: T[np.clip((b * 13 + 13).astype(int), 0, 26), np.clip((a * 13 + 13).astype(int), 0, 26)])
        for a in (-6, 4):
            Q.dot(s[0] + a, s[1] - 24, HINOKI[6], 3, 5); Q.dot(s[0] + a + 2, s[1] - 23, HINOKI[3], 1, 4)
        Q.dot(s[0] - 8, s[1] - 25, HINOKI[6], 17, 2); Q.dot(s[0] - 8, s[1] - 23, HINOKI[3], 17); Q.outline(outside=True); L.over(Q)
    def clay(s):
        ring(s); Q = L.part(); Q.lathe(s[0], s[1], 11, lambda t: 10 + 5 * math.sqrt(t), CLAY, 3.8, 5, ((.6, .78, TILEW, 4.2),)); Q.lathe(s[0], s[1] - 11, 8, lambda t: 14.5 * math.sqrt(max(.04, 1 - t * t)), CLAY, 4.8, 6, ((.28, .4, TILEW, 4.8),)); Q.lathe(s[0], s[1] - 18, 4, lambda t: 2.4 + 1.2 * t, CLAY, 5.4, 7)
        for a in (-18, 14):
            Q.dot(s[0] + a, s[1] - 10, CLAY[3], 5, 3); Q.dot(s[0] + a, s[1] - 10, CLAY[6], 5)
        Q.outline(outside=True); L.over(Q)
    for q, f in sorted(((at(.95 + i * 1.37, .55), f) for i, f in enumerate((kettle, soup, rice, clay))), key=lambda t: sum(t[0])):
        f(P(*q, h - 2))
    L.stamp()


def serving_front(w, n, dim):
    p = Pic(w, n, dim).paint(slats(w, n, 11, 12, 3.9, .45), DARK)
    for k in range(5):
        p.paint(post(n, 5, 30 + k, 4.3), DARK, round(k * (w - 5) / 4), 0)
    p.paint(beam(w, 5, 2, 4.9), DARK); p.paint(beam(w, 4, 4, 3.6), DARK, 0, n - 4); p.paint(beam(w, 3, 5, 4.3), DARK, 0, n // 2 + 2); return p


def serving(x0, z0, x1, z1, h, turn, at):
    """Long counter where the dishes wait."""
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 170, 130, 170, 110); Q = L.part(); faces(Q, x0, z0, x1, z1, 0, h, turn, serving_front, plain_back, wooden(DARK, 3.6, 9)); w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); Q.ground(planked(w, n, 17, 4.9, 9), x0, z0, h, DARK); Q.outline(); L.over(Q)
    dishes = [(at(.6 + i * 1.18, 3.45), k) for i, k in enumerate(('spicy', 'fish', 'rice', 'noodle', 'fish'))] + [(at(5.5, 3.5), 'pot')]
    for q, k in sorted(dishes, key=lambda t: sum(t[0])):
        s = P(*q, h); teapot(L, s[0], s[1] + 2) if k == 'pot' else bowl(L, s[0], s[1] + 3, k, 9 if k != 'fish' else 10, INDIGO if k == 'noodle' else CRIMSON)
    L.stamp()


def kitchen_floor(x0, z0, x1, z1):
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 190, 110, 190, 110); w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); L.ground(paved(w, n, [(x, z, 16, 16) for z in range(0, n, 16) for x in range(0, w, 16)], 71, 4.6, 2.2), x0, z0, 0, STONE); L.stamp()


# ---------- places to eat ----------
def cushion(x, z, h, c):
    """Square floor cushion with a tuft and tassels."""
    L = Layer(x, z, 40, h + 40, 40, 30); w = 27; v, u = np.mgrid[0:w, 0:w]; d = np.minimum(np.minimum(u, w - 1 - u), np.minimum(v, w - 1 - v)); T = 3.6 + np.clip(d, 0, 6) * .16 - 1.3 * np.exp(-((u - 13) ** 2 + (v - 13) ** 2) / 9.) - (np.abs(np.abs(u - 13) - np.abs(v - 13)) < 1) * .9 * (d > 3); T[0], T[:, 0] = 5.2, 5.; T[-1], T[:, -1] = 4.8, 4.4; a, b = np.minimum(u, w - 1 - u), np.minimum(v, w - 1 - v); T[a + b < 3] = np.nan; at = x - w / 64, z - w / 64; Q = L.part()
    for y in range(h, h + 5):
        Q.ground(np.where(np.isnan(T), np.nan, 2.2 if y == h + 3 else 1.4), *at, y, c)
    Q.ground(T, *at, h + 5, c); Q.outline(); L.over(Q); s = P(x, z, h + 5); L.dot(s[0] - 1, s[1], GOLD[5], 2, 2)
    for a, b in ((-.43, .43), (.43, -.43), (.43, .43)):
        s = P(x + a, z + b, h + 3); L.dot(s[0] - 1, s[1], GOLD[4], 2, 3); L.dot(s[0] - 1, s[1] + 2, GOLD[2], 2)
    L.stamp()


def dining_table(x0, z0, x1, z1, h0, h1, places):
    """Low lacquered table laid for four; places are (x, z, dish)."""
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 170, 120, 170, 110); s = .14
    for x, z in ((x0 + .05, z0 + .05), (x1 - .05 - s, z0 + .05), (x0 + .05, z1 - .05 - s), (x1 - .05 - s, z1 - .05 - s)):
        block(L, x, z, x + s, z + s, h0, h1 - 3, CRIMSON, 2.6, 2, sides=lambda w, n, dim: Pic(w, n, dim).paint(post(n, w, 5, 2.6), CRIMSON))
    w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); T = planked(w, n, 41, 3.3, 14); v, u = np.mgrid[0:n, 0:w]; T += ((u - v) % 58 < 9) * .9 + ((u - v) % 58 == 12) * .9; block(L, x0, z0, x1, z1, h1 - 5, h1, CRIMSON, 3.4, 40, top=T)
    for x, z, k in sorted(places, key=lambda t: t[0] + t[1]):
        s = P(x, z, h1)
        if k == 'pot':
            teapot(L, s[0], s[1] + 2)
        elif k == 'cup':
            cup(L, s[0], s[1] + 1)
        elif k.startswith('sticks'):
            for o in (0, 2):
                (L.stroke((s[0] - 5, s[1] - 2 + o), (s[0] + 5, s[1] + 3 + o), HINOKI[6 - o // 2]) if k[-1] == 'x' else L.stroke((s[0] - 5, s[1] + 3 + o), (s[0] + 5, s[1] - 2 + o), HINOKI[6 - o // 2]))
        else:
            bowl(L, s[0], s[1] + 3, k, 8, INDIGO if k == 'rice' else CRIMSON)
    L.stamp()


# ---------- outside: gate, low walls, stone and water ----------
def snow_cap(w, n, seed, droop=3):
    """Snow along an edge: round on top, blue underneath, hanging a little lower here and there."""
    r = dice(seed, w); low = n - droop + (wave(w, 13, r) * .5 + .5) * droop; v = np.arange(n)[:, None]; L = np.where(v < 1, 7., np.where(v < low[None] - 4, 6.2, np.where(v < low[None] - 2, 5., 3.4))); L[v >= low[None]] = np.nan; return L


def eaves(L, x0, x1, z, h, seed=0, depth=1.25, rise=24):
    """Gabled roof over a wall along x: tiles at the eaves, a thick quilt of snow above, the timbered gable at its near end."""
    w = round((x1 - x0) * 32); kx, ky = depth * 32, depth * 16 + rise; n = round(kx / 2 + ky); ox, oy = P(x0, z + depth, h); gx, gy = P(x1, z + depth, h); hgt = 8
    G = L.part(); a, b = G.px - gx, G.py - gy; s = a / (2 * kx); low = -a / 2; high = low - rise * (1 - np.abs(2 * s - 1)); ok = (s >= 0) & (s <= 1) & (b <= low + 1) & (b >= high)                # gable triangle under the two slopes
    G.rgb[ok] = PLASTER[np.where((a[ok] % 9 < 1), 2, 3)]; G.on |= ok; tie = ok & (b > low - 4); G.rgb[tie] = DARK[3]; king = ok & (np.abs(2 * s - 1) < .07); G.rgb[king] = DARK[4]
    barge = (s >= -.02) & (s <= 1.02) & (b >= high - 3) & (b < high + 6); G.rgb[barge] = DARK[np.clip(np.round(5 - (b[barge] - high[barge] + 3) * .45).astype(int), 1, 5)]; G.on |= barge; cap = (s >= -.02) & (s <= 1.02) & (b >= high - 10) & (b < high - 2); G.rgb[cap] = SNOW[np.clip(np.round(5 - (b[cap] - high[cap] + 10) * .3).astype(int), 2, 5)]; G.on |= cap; G.outline(); L.over(G)
    Q = L.part(); a, b = Q.px - ox, Q.py - oy; s = (a / 2 - b) / (kx / 2 + ky); u = np.floor(a - s * kx).astype(int); row = np.floor(s * n).astype(int); T = np.zeros((n, w)); k = np.arange(w) % 12
    T += np.where(k < 2, 5.6, np.where(k < 5, 4.4, np.where(k < 8, 3.2, np.where(k < 11, 1.9, .5))))[None]; v = np.arange(n)[:, None]; T += np.where(v % 9 == 0, -2.2, np.where(v % 9 == 1, 1.2, 0)); Q._lay(T, u, row, ROOF)
    r = dice(seed, w); line_ = 20 + wave(w, 27, r) * 7 + wave(w, 9, r) * 2.4; S = np.where(v > line_[None] + 9, 6.4, np.where(v > line_[None] + 4, 5.4, np.where(v > line_[None] + 1.6, 4.2, 2.4))); mound = wave(w, 40, r)[None] + wave(n, 16, r)[:, None]; S = S + np.where((mound > .8) & (S > 6), .9, np.where((mound < -.8) & (S > 6), -1., 0)); S[v[:, 0] > n - 4] = 7; S[np.broadcast_to(v < line_[None], S.shape)] = np.nan; Q._lay(S, u, row, SNOW)
    e = np.arange(w) % 12; end = np.full((hgt, w), 1.); disc = np.hypot(e - 4, (np.arange(hgt)[:, None] - 3.5)); end = np.where(disc < 2, 2.6, np.where(disc < 3.6, 5.2, 1.)); end[0] = np.maximum(end[0], 4.4); Q._lay(end, a, b - np.floor((a + 1) / 2).astype(int), ROOF)
    for x in range(4, w - 4):
        if r.random() < .06:
            for i in range(int(r.integers(4, 11))):
                Q.dot(ox + x, oy + (x + 1) // 2 + hgt + i, SNOW[6 if i < 4 else 4])
    Q.outline(); L.over(Q)


def big_lantern(L, sx, sy):
    """Red paper lantern with ribs, black caps and the snow sign."""
    Q = L.part(); Q.stroke((sx, sy - 12), (sx, sy), GOLD[2], 2); Q.lathe(sx, sy + 38, 36, lambda t: 8 + 6.4 * math.sin(math.pi * (t * .92 + .04)) ** .6, CRIMSON, 4.5, 1, tuple((k / 8 + .02, k / 8 + .045, CRIMSON, 2.4) for k in range(1, 8)) + ((0, .03, IRON, 3.), (.95, 1, IRON, 4.)))
    ok = Q.on & (Q.py > sy + 6) & (Q.py < sy + 32) & (np.hypot((Q.px - sx + 2) / 7, (Q.py - sy - 19) / 12) < 1); lift = {tuple(CRIMSON[i]): CRIMSON[min(7, i + 1)] for i in range(8)}; px = Q.rgb[ok]; Q.rgb[ok] = np.array([lift.get(tuple(c), c) for c in px]) if len(px) else px
    Q.paste(recolour(emblem_im('snow').crop((0, 0, 15, 15)), '#fff6da'), sx - 7, sy + 12); Q.disc(sx, sy + 1, 8.5, 4, IRON); Q.lathe(sx, sy + 43, 4, lambda t: 6, IRON, 3.4, 1)
    for a in (-2, 0, 2):
        Q.stroke((sx + a, sy + 43), (sx + a, sy + 50), GOLD[4 if a == 0 else 3])
    Q.outline(outside=True); L.over(Q)


def gate(x, z):
    """Entrance: thick posts on stone feet, the name of the inn, indigo cloth, a snowy tiled roof and two lanterns."""
    L = Layer(x + 2, z, 220, 260, 220, 130); Q = L.part(); w = round(4.2 * 32); T = paved(w, 29, [(i * 34, 0, 34 if i < 3 else w - 102, 29) for i in range(4)], 8, 4.6, 1.); Q.ground(T, x - .1, z, 5, STONE); faces(Q, x - .1, z, x + 4.1, z + 29 / 32, 0, 5, 0, lambda w, n, dim: Pic(w, n, dim).paint(beam(w, n, 3, 3.6), STONE)); Q.outline(); L.over(Q)
    for a in (x - .1, x + 4.1):
        block(L, a - .24, z - .24, a + .24, z + .24, 0, 11, STONE, 4.4, 3, top=flagstone(15, 15, 3, 4.6)); block(L, a - .17, z - .17, a + .17, z + .17, 9, 140, DARK, 4., int(a * 7) % 9, sides=lambda w, n, dim: Pic(w, n, dim).paint(post(n, w, 5, 4.2), DARK).paint(beam(w, 4, 2, 4.4), GOLD, 0, n - 12).paint(beam(w, 4, 2, 4.4), GOLD, 0, 20))
    block(L, x - .5, z - .14, x + 4.5, z + .14, 104, 112, DARK, 4.4, 21); block(L, x - .8, z - .2, x + 4.8, z + .2, 130, 142, DARK, 4.6, 22)
    sign = Pic(68, 22).paint(planked(68, 22, 7, 4.6, 8), DARK); sign.frame(0, 0, 68, 22, 4, 4.4, 3, GOLD); im = text_im('설화천', 15, '#fff2b6'); stick(sign, recolour(im, '#2a1a22'), 35 - im.width // 2, 12 - im.height // 2); stick(sign, im, 34 - im.width // 2, 11 - im.height // 2); Q = L.part(); face(Q, sign, 'front', x + 2 - 34 / 32, z + .26, 132); Q.outline(outside=True); L.over(Q)
    for i in range(5):                                                                     # five strips of cloth, each with its own folds
        n = 36 + (i % 2) * 2; C = 3. + 1.2 * np.sin(np.arange(24) * .5 + i)[None] * np.linspace(.4, 1.2, n)[:, None]; C[0:3] = 4.4; C[-1] = 1; C[:, 0], C[:, -1] = np.maximum(C[:, 0], 4.6), .8; p = Pic(24, n).paint(C, INDIGO); Q = L.part()
        if i in (1, 2, 3):
            stick(p, recolour(emblem_im('snow'), '#eaf1fa'), 4, 11)
        face(Q, p, 'front', x + .13 + i * .765, z + .16, 104); Q.outline(); L.over(Q)
    eaves(L, x - 1.15, x + 5.15, z, 146, 3)
    for a in (x - .8, x + 4.8):
        s = P(a, z + 1.05, 138); big_lantern(L, s[0], s[1] + 6)
    L.stamp()


def low_wall(side, x, z, n):
    """Front wall, cut low so the rooms stay visible: boards on a stone foot under a snowy rail."""
    def pic(w, t, dim):
        p = Pic(w, t, dim).paint(slats(w, t, 5, 12, 3.5, .4, .9), DARK)
        for k in range(0, w, 96):
            p.paint(post(t, 7, 3 + k, 4.1), DARK, k, 0)
        p.paint(beam(w, 5, 4, 4.6), DARK); G = np.hstack([flagstone(24, 8, k + w, 4., 2, .2) for k in range(w // 24)]); p.rect(0, t - 8, w, 8, 1, STONE); p.paint(G, STONE, 0, t - 8); return p
    L = Layer(x, z, 420, 60, 420, 260); w = n * 32; S = snow_cap(w, 10, 6, 5)
    if side == 'z':
        face(L, pic(w, 24, 0.), 'front', x, z, 22); T = np.full((10, w), 6.); T[0] = 7; T[3:6] = 6.; L.ground(T, x, z - 10 / 32, 24, SNOW); L.front(S[2:], x, z, 24, SNOW)
    else:
        face(L, pic(w, 24, 1.1), 'side', x, z + n, 22); T = np.full((w, 10), 6.); T[:, 0] = 7; L.ground(T, x - 10 / 32, z, 24, SNOW); L.side(S[2:] - 1., x, z + n, 24, SNOW)
    L.stamp()


def wall_top(side, x, z, n, h):
    """Snow lying on top of a far wall, over a dark plate."""
    L = Layer(x, z, 420, 260, 420, 260); w = n * 32; S = np.vstack([np.full((1, w), 7.), np.full((3, w), 6.2), snow_cap(w, 8, 12, 4)]); B = beam(w, 4, 3, 3.)
    if side == 'z':
        L.front(B, x, z, h + 4, DARK); L.front(S, x, z, h + 13, SNOW); L.front(np.full((1, w), 1.4), x, z, h + 14, SNOW)
    else:
        L.side(B - 1, x, z + n, h + 4, DARK); L.side(S - .8, x, z + n, h + 13, SNOW); L.side(np.full((1, w), 1.2), x, z + n, h + 14, SNOW)
    L.stamp()


def boulder(L, sx, sy, w, h, seed, snow=.35, c=STONE, base=4.):
    """Weathered rock: a few big planes, one or two cracks, pits, snow lying on top."""
    Q = L.part(); r = dice(seed, w, h); x, y = (Q.px + .5 - sx) / (w / 2), (sy + .5 - Q.py) / h; ok = (np.abs(x) < 1.1) & (y > -.2) & (y < 1.1); x, y, gx, gy = x[ok], y[ok], Q.px[ok], Q.py[ok]
    ang = np.arctan2(y - .35, x); R = 1 + .07 * np.sin(ang * 3 + seed) + .05 * np.sin(ang * 5 + 2 * seed); yy = np.where(y > .35, (y - .35) / .65, (y - .35) / .42); inside = np.abs(x) ** 2.3 + np.abs(yy) ** 2.2 < R
    k = max(4, round(w * h / 480)); qx, qy, qt = r.uniform(-.9, .9, k), r.uniform(0, .9, k), r.uniform(-.5, .5, k); wob = .05 * np.sin(x * 11 + seed) + .05 * np.sin(y * 13 + seed); d = np.hypot(x[:, None] - qx + wob[:, None], (y[:, None] - qy) * h / w * 2.); o = np.argsort(d, 1); one, two = np.take_along_axis(d, o[:, :1], 1)[:, 0], np.take_along_axis(d, o[:, 1:2], 1)[:, 0]; i, j = o[:, 0], o[:, 1]
    L_ = base + qt[i] - x * 1.3 + (y - .45) * 2.4 - (x - qx[i]) * 1.1 + (y - qy[i]) * 1.5; crack = two - one; deep = (i * 3 + j * 3 + i * j) % 3 == 0; L_ = np.where((crack < .05) & deep, L_ - 2.3, np.where(crack < .05, L_ - .9, np.where((crack < .12) & (y < qy[i]) & deep, L_ + .9, L_))); spot = iso.rnd(gx // 2, gy, seed); L_ = np.where(spot > .95, L_ - 1.1, np.where(spot < .04, L_ + 1, L_)); L_ = np.where(y < .12, L_ - 1.1, L_); col = c[np.clip(np.round(L_).astype(int), 0, 7)]
    if snow:
        edge = 1 - snow + .08 * np.sin(x * 7 + seed) + .05 * np.sin(x * 17 + seed) + (iso.rnd(gx // 3, 1, seed) - .5) * .1; low = edge - np.abs(x) * .1; cap = yy > low; S = np.where(yy > low + .2, 6.4 - (x > .3) * 1., np.where(yy > low + .1, 5., 3.2)); col[cap] = SNOW[np.clip(np.round(S[cap]).astype(int), 0, 7)]
    ys, xs = np.nonzero(ok); Q.rgb[ys[inside], xs[inside]] = col[inside]; Q.on[ys[inside], xs[inside]] = True; Q.outline(); L.over(Q)


def rock(x, z, w, h, seed, snow=.42):
    L = Layer(x, z, w, h + 20, w, 20); s = P(x, z); boulder(L, s[0], s[1] + 4, w, h, seed, snow); L.stamp()


def spring(x0, z0, x1, z1):
    """The source: deep green water between snowy boulders."""
    import scene
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 210, 150, 210, 130); m, n = round((x1 - x0) * 32), round((z1 - z0) * 32); v, u = np.mgrid[0:n, 0:m]; a, b = (u + .5) / m * 2 - 1, (v + .5) / n * 2 - 1; ang = np.arctan2(b, a); R = np.abs(a) ** 3 + np.abs(b) ** 3; W_ = pool(m, n, 8, 2.8, 1.1); shore = R > .62; W_ = np.where(shore, np.maximum(W_, 4.2), W_); W_ = np.where(np.abs(R - .62) < .05, 6.4, W_); W_[R > 1] = np.nan
    GREEN = ramp('#10424f', '#176163', '#208077', '#359c8c', '#58b7a1', '#8ad1b8', '#c6ecd8', '#f6fffb'); L.ground(W_, x0, z0, 0, GREEN); pts = scene.ring(x0, z0, x1, z1, 1.6, .02, 4, .12); last, rocks = None, []
    for i, (x, z) in enumerate(pts):
        if last and math.hypot(x - last[0], z - last[1]) < .62 * (.85 + .5 * float(iso.rnd(i, 4))):
            continue
        last = (x, z); k = len(rocks); w = 36 + int(30 * float(iso.rnd(k, 4, 3))); rocks.append((x + z, x, z, w, int(w * (.62 + .22 * float(iso.rnd(k, 4, 4)))), k))
    for _, x, z, w, h, k in sorted(rocks):
        if x > x0 + 1.7 and x < x0 + 3.3 and z > z1 - .5:                                   # the water leaves here
            continue
        s = P(x, z); boulder(L, s[0], s[1] + int(w * .2), w, h, k + 3, .4)
    L.stamp()


def falls(x, z, hill):
    """Hot water dropping from the hill through a wooden spout."""
    L = Layer(x + .5, z, 60, hill + 40, 60, 40); Q = L.part(); n, w = hill - 2, 24; v, u = np.mgrid[0:n, 0:w]; r = dice(5, n); streak = iso.rnd(np.floor((u + np.sin(v * .1) * .8) / 2), 1, 3); flow = iso.rnd(np.floor(u / 2), np.floor((v + 40 * iso.rnd(np.floor(u / 2), 5)) / 13), 4); T = 3.2 + streak * 1.8 + (flow > .6) * 1.6 - (np.minimum(u, w - 1 - u) < 2) * 1.4 + (v > n - 9) * 1.8; Q.front(T, x + 4 / 32, z, hill + 2, WATER); L.over(Q)
    block(L, x - .06, z - .1, x + 1.06, z + .14, hill - 6, hill + 4, DARK, 4.4, 4); s = P(x + .5, z + .22, 2); Q = L.part()
    for a, b, rr, lv in ((0, 1, 19, 5.), (-7, 0, 9, 6), (8, 2, 9, 6), (0, -1, 10, 7), (-13, 3, 5, 7), (13, 5, 5, 7)):
        Q.disc(s[0] + a, s[1] + b, rr, lv, WATER)
    L.over(Q)
    for a, b in ((-18, -7), (-12, -14), (15, -8), (20, -3), (9, -15), (-22, 0)):
        L.dot(s[0] + a, s[1] + b, '#f6fffb', 2, 2)
    L.stamp()


def footbridge(x0, z0, x1, z1, axis):
    """Short plank bridge with rails at its edges; axis is the way people walk."""
    L = Layer((x0 + x1) / 2, (z0 + z1) / 2, 60, 60, 60, 60); w, n = round((x1 - x0) * 32), round((z1 - z0) * 32); T = np.hstack([board(n, 6, i, 5. + (i % 2) * .5, .8).T for i in range(math.ceil(w / 6))])[:, :w] if axis == 'x' else np.vstack([board(w, 6, i, 5. + (i % 2) * .5, .8) for i in range(math.ceil(n / 6))])[:n]
    block(L, x0, z0, x1, z1, 7, 12, HINOKI, 4.4, 5, top=T)
    for k in (0, 1):
        (block(L, x0, (z0, z1 - .1)[k], x1, (z0 + .1, z1)[k], 11, 15, DARK, 4.6, 7) if axis == 'x' else block(L, (x0, x1 - .1)[k], z0, (x0 + .1, x1)[k], z1, 11, 15, DARK, 4.6, 7))
    L.stamp()


def drifts(seed, n=384):
    """Snowfield that repeats every twelve tiles: soft mounds with lit and blue sides, a few sparkles."""
    v, u = np.mgrid[0:n, 0:n]; k = 2 * math.pi / n; r = dice(seed, 6); H = np.zeros((n, n))
    for a, b, s in ((1, 2, 1.), (2, -1, .9), (3, 1, .6), (-2, 4, .55), (5, 3, .35), (4, -6, .3), (7, 2, .22)):
        H += s * np.sin(k * (a * u + b * v) + seed * 0 + a * 1.7 + b * .6 + 1.1 * np.sin(k * (b * u - a * v)))
    light = (H - np.roll(H, 3, 1)) * 5 + (H - np.roll(H, 3, 0)) * 2.4; L = 5.3 + np.where(light > 1.05, 1., np.where(light < -1.3, -1.7, np.where(light < -.7, -.8, 0))); spot = r.random((n, n)); L[spot > .9992] = 7.4; L[spot < .0005] = 3.6
    for _ in range(5):                                                                     # a stone or a tuft showing through
        x, y = int(r.integers(12, n - 12)), int(r.integers(12, n - 12)); L[y:y + 2, x:x + 4] = 2.4; L[y - 1, x:x + 4] = 7; L[y + 2, x + 1:x + 5] = 3.8
    return L


def snowfield(x, z, seed):
    L = Layer(x, z, 420, 20, 420, 420); L.ground(np.pad(drifts(seed), 2, mode='wrap'), x - 2 / 32, z - 2 / 32, 0, FIELD); L.stamp()


def road(x, z):
    """Cobbled way, four tiles wide: stones set close in packed snow, its borders half covered by drifts."""
    L = Layer(x, z, 420, 20, 180, 280); r = dice(44); T = np.full((384, 128), 2.4); T[r.random(T.shape) > .8] = 3.; stone = np.zeros(T.shape, bool)
    for j in range(24):
        ws = [int(r.integers(12, 24))]
        while sum(ws) < 128:
            ws.append(int(r.integers(19, 30)))
        ws[-1] -= sum(ws) - 128
        if ws[-1] < 12:
            last = ws.pop(); ws[-1] += last
        q = 0
        for i, w in enumerate(ws):
            S = flagstone(w, 16, 500 + j * 9 + i, 4.3 + r.uniform(-.5, .5), 4, .4); ok = ~np.isnan(S); T[j * 16:j * 16 + 16, q:q + w][ok] = S[ok]; stone[j * 16:j * 16 + 16, q:q + w] |= ok; q += w
    S = np.where(stone, np.nan, T); L.ground(S[:2], x, z + PLOT, 0, SNOW); L.ground(np.where(stone, T, np.nan)[:2], x, z + PLOT, 0, STONE); L.ground(S, x, z, 0, SNOW); L.ground(np.where(stone, T, np.nan), x, z, 0, STONE); u = np.arange(128)[None]; e1, e2 = 7 + 6 * wave(384, 31, r, True)[:, None] + 2 * wave(384, 9, r, True)[:, None], 7 + 6 * wave(384, 29, r, True)[:, None] + 2 * wave(384, 8, r, True)[:, None]; d = np.maximum(e1 - u, e2 - (127 - u)); D = drifts(0)[:, :128].copy(); D = np.where(d < 1.2, 3.4, np.where(d < 2.6, 4.6, D)); D[d < 0] = np.nan
    for _ in range(26):                                                                    # snow lying in patches between the steps
        a, b, p, q = int(r.integers(10, 110)), int(r.integers(6, 376)), r.uniform(4, 10), r.uniform(2, 5); v, w = np.mgrid[0:384, 0:128]; m = np.hypot((w - a) / p, (v - b) / q) + .18 * np.sin(w * .9 + b); D[(m < 1) & np.isnan(D)] = 4.4; D[m < .8] = 6.
    L.ground(D, x, z, 0, FIELD); L.stamp()


def stone_lantern(x, z):
    """Snow-capped garden lantern of cut stone, a light behind its paper."""
    L = Layer(x, z, 44, 120, 44, 24); plain = lambda b: (lambda w, n, dim: Pic(w, n, dim).paint(np.pad(np.full((n - 1, w - 1), b), ((1, 0), (1, 0)), constant_values=b + 1.4) + (iso.rnd(np.arange(w)[None], np.arange(n)[:, None], 4) > .9) * -1., STONE)); sq = lambda s, *a: block(L, x - s, z - s, x + s, z + s, *a[:2], STONE, a[2], 3, top=flagstone(round(s * 64), round(s * 64), 4, a[2] + .6, 1, 0.), sides=a[3] if len(a) > 3 else plain(a[2]))
    def lit(w, n, dim):
        p = Pic(w, n, dim).paint(np.full((n, w), 4.), STONE); q = Pic(w - 6, n - 5, dim * .6).paint(np.full((n - 5, w - 6), 5.) + (np.arange(n - 5)[:, None] > 3) * .9, PAPER); p.a[3:n - 2, 3:w - 3] = q.a; p.paint(np.full((n - 5, 1), 1.6), STONE, w // 2, 3); p.paint(np.full((1, w - 6), 1.6), STONE, 3, n // 2); return p
    sq(.36, 0, 5, 3.8); sq(.27, 5, 10, 4.2); sq(.13, 10, 30, 4.2); sq(.3, 30, 35, 4.3); sq(.22, 35, 52, 4., lit); Q = L.part()
    for lo, hi, a, b, c, lv in ((50, 54, .44, .46, STONE, 4.), (54, 64, .43, .1, STONE, 4.4)):
        for y in range(lo, hi):
            s = a + (b - a) * ((y - lo) / (hi - lo)) ** .7; w = round(s * 64); T = np.full((w, w), lv); T[:, -1] = lv - 1.4; T[-1] = lv + .4; Q.ground(T, x - s, z - s, y, c)
    for y in range(55, 67):                                                                # snow on the roof, a little smaller than it
        s = .42 * (1 - ((y - 55) / 13) ** 1.5) + .05; w = round(s * 64); T = np.full((w, w), 6.4); T[:, -1], T[-1] = 4., 5.4; m = np.minimum.outer(np.minimum(np.arange(w), w - 1 - np.arange(w)), np.minimum(np.arange(w), w - 1 - np.arange(w))); Q.ground(T, x - s, z - s, y, SNOW)
    Q.outline(); L.over(Q); s = P(x, z, 66); Q = L.part(); Q.lathe(s[0], s[1], 8, lambda t: 3.4 * math.sin(min(1, t + .15) * 2.9) + .6, STONE, 4.8, 2); Q.outline(outside=True); L.over(Q); L.stamp()


def pine(cx_, z_, size, seed, snow):
    """Fir built of drooping tufts, tier over tier, each with its own load of snow."""
    H, W_ = int(156 * size), int(50 * size); L = Layer(cx_, z_, W_ + 24, H + 24, W_ + 24, 24); cx, by = P(cx_, z_); r = dice(seed, H); tiers = 8; Q = L.part()
    T = L.part(); T.flat(post(int(22 * size), 9, 3, 3.4), cx, by + 1, BARK); T.outline(); L.over(T); a, b = Q.px + .5 - cx, by - Q.py; core = (b > 9 * size) & (b < H - 8) & (np.abs(a) < W_ * .76 * (1 - (b - 9 * size) / (H - 9 * size))); Q.rgb[core] = PINE[np.where(iso.rnd(Q.px[core], Q.py[core] // 3, seed) > .8, 1, 0)]; Q.on |= core
    def tuft(x, y, a, b, light, load, lean):
        xs, ys = Q.px - x, Q.py - y; box = (np.abs(xs) < a + 2) & (np.abs(ys) < b * 1.6 + 4); X, Y = xs[box] / a, ys[box] - lean * xs[box]; ok = np.abs(X) < 1; arc = np.sqrt(np.clip(1 - X * X, 0, 1)); needles = 3. * iso.rnd(xs[box], x, seed) - 1 + (xs[box] % 3 == 0) * 1.5; top, bot = -b * .62 * arc, b * .62 * arc + needles; ins = ok & (Y >= top) & (Y <= bot); t = (Y - top) / np.maximum(bot - top, 1)
        g = 2. + t * 2.2 + light - X * .7 + (xs[box] % 3 == 0) * .7 - (xs[box] % 4 == 2) * .7; edge = load * (.8 + .35 * np.sin(xs[box] * .5 + x)); sn = t < edge; col = PINE[np.clip(np.round(np.where(bot - Y < 1.2, g - 2.2, g)).astype(int), 0, 7)]; S = 6.5 - (X > .35) * 1.2 - (X > .75) * .9 - (t > edge - .16) * 2.1 + light * .5; col[sn] = SNOW[np.clip(np.round(S[sn]).astype(int), 1, 7)]
        yy, xx = np.nonzero(box); Q.rgb[yy[ins], xx[ins]] = col[ins]; Q.on[yy[ins], xx[ins]] = True
    for i in range(tiers):                                                                 # lowest tier first
        f = i / (tiers - 1); R = W_ * (1 - f) ** .95 * .86 + 5; y0 = by - 17 * size - (H - 38 * size) * f ** .94; n = max(2, int(R * 2 / 10)); ts = []
        for k in range(n * 2):
            th = math.pi * 2 * (k + .5 * (i % 2)) / (n * 2) + r.uniform(-.16, .16); ts.append((math.sin(th), math.cos(th)))
        for s, c in sorted(ts):
            if s < -.4:
                continue
            rr = R * r.uniform(.8, 1.08) * (1 if s < .3 else .9); a = (9 + 3.4 * (1 - f)) * size * r.uniform(.85, 1.15); tuft(round(cx + c * rr * .88), round(y0 + s * rr * .32 + abs(c) * rr * .14 + r.uniform(-2, 2)), a, 12.5 * size * r.uniform(.85, 1.12), -.6 * c + (.35 if s > .3 else -.3), snow * r.uniform(.65, 1.3), .34 * c)
    tuft(cx, round(by - H + 22 * size), 7.5 * size, 14 * size, .3, snow * 1.2, 0); top = by - H + 2
    for y in range(int(22 * size)):                                                        # the spire: a thin point, snow on its left
        half = .6 + y * .24; row = np.arange(-int(half), int(half) + 1)
        for a in row:
            Q.dot(cx + a, top + y, SNOW[6 if a < half * .2 else 4] if y < 9 * size + (a * 5) % 4 else PINE[4 if a < 0 else 2])
    Q.outline(); L.over(Q); L.stamp()


def bare_tree(x, z, size, seed, bloom):
    """Leafless tree: lit bark, snow on the upper side of its boughs, blossom on the plum."""
    L = Layer(x, z, 130, 190, 130, 20); cx, by = P(x, z); Q = L.part(); r = dice(seed, 3); buds, snow = [], []
    def grow(px, py, a, n, w, k):
        steps = int(n); bend = r.uniform(-.018, .018)
        for i in range(steps):
            px += math.cos(a); py -= math.sin(a); a += bend + r.uniform(-.03, .03); t = max(1, round(w * (1 - .35 * i / steps))); x0, y0 = round(px - t / 2), round(py)
            if abs(math.cos(a)) < .72:
                for j in range(t):
                    Q.dot(x0 + j, y0, BARK[4 if j == 0 and t > 2 else 3 if j < t / 2 else 1 if j == t - 1 else 2])
            else:
                for j in range(t):
                    Q.dot(round(px), round(py - t / 2) + j, BARK[4 if j == 0 and t > 1 else 3 if j < t / 2 else 1])
            if abs(math.cos(a)) > .42:
                snow.append((round(px), round(py - t / 2) - 1, t, i, steps))
            if n < 22 * size and i > 4 and i % 5 == 0 and r.random() < .6:
                buds.append((round(px), round(py)))
        if n < 10 * size:
            buds.append((round(px), round(py))); return
        for i in range(2 + (r.random() > .55)):
            grow(px, py, a + (i - .62) * r.uniform(.5, .74), n * r.uniform(.62, .8), w * .64, k + 1)
    grow(cx, by, 1.57 + r.uniform(-.12, .12), 36 * size, 9 * size, 1); Q.outline(outside=True)
    for a, b, t, i, n in snow:
        if 1 < i < n - 1:
            Q.dot(a, b - 1, SNOW[6 if i % 7 else 5], 1, 2)
            if t > 2:
                Q.dot(a, b + 1, SNOW[4])
    L.over(Q)
    for a, b in buds:
        if bloom:                                                                          # small clumps, light above, shade below
            for dx, dy in ((0, 0),) + ((int(r.integers(-5, 5)), int(r.integers(-4, 4))),) * (r.random() < .8):
                for j, (o, m, lv) in enumerate(((1, 3, (6, 6, 5)), (0, 5, (5, 6, 5, 4, 3)), (0, 5, (5, 4, 5, 3, 3)), (1, 3, (3, 3, 2)))):
                    for i in range(m):
                        L.dot(a - 2 + o + i + dx, b - 2 + j + dy, PLUM[lv[i]])
                L.dot(a + dx, b + dy - 1, GOLD[5])
        elif r.random() < .5:
            L.dot(a - 1, b - 2, SNOW[6], 3, 2); L.dot(a - 1, b, SNOW[4], 3)
    L.stamp()


def bamboo(x, z, size, seed):
    """Clump of canes bending under snow."""
    L = Layer(x, z, 90, 190, 90, 20); cx, by = P(x, z); r = dice(seed, 8); C = ramp('#1c3a35', '#2a5546', '#3f7556', '#5d9668', '#82b57f', '#acd09c', '#d6e8bf', '#f7fbe6'); canes = []
    for i in range(8):
        canes.append((int((i - 3.5) * 8 * size + r.uniform(-3, 3)), int(r.integers(0, 8)), int(r.uniform(88, 138) * size), r.uniform(-16, 16)))
    for dx, dy, n, lean in sorted(canes, key=lambda c: c[1]):
        Q = L.part()
        for s in range(n):
            q = cx + dx + round(lean * (s / n) ** 2); node = s % 17; y = by - 7 + dy - s
            Q.dot(q, y, C[6 if node == 1 else 5 if node else 1]); Q.dot(q + 1, y, C[4 if node else 1]); Q.dot(q + 2, y, C[3 if node else 1]); Q.dot(q + 3, y, C[2 if node else 1])
        Q.outline(outside=True); L.over(Q); tx, ty = cx + dx + round(lean), by - 7 + dy - n
        for k in range(8):
            s = n - int(r.uniform(0, .5) * n); q = cx + dx + round(lean * (s / n) ** 2) + 1; d = r.choice([-1, 1]); g, far = int(r.integers(1, 4)), int(r.integers(3, 9)); a, b = q + d * far, by - 7 + dy - s - far // 2; Q = L.part(); L.stroke((q, by - 7 + dy - s), (a, b), C[2])
            for t in range(13):
                h = [0, 1, 2, 2, 3, 3, 3, 2, 2, 2, 1, 1, 1][t]; Q.dot(a + d * t, b + t // 2 - h // 2, C[g + 1], 1, max(1, h)); Q.dot(a + d * t, b + t // 2 + h // 2, C[g - 1])
                if k % 3 and t < 9:
                    Q.dot(a + d * t, b + t // 2 - h // 2 - 1, SNOW[6 if d * t < 4 else 5], 1, 2)
            Q.outline(C[0], outside=True); L.over(Q)
    L.stamp()


def snowman(x, z, scarf=CRIMSON):
    """Snowman with a bucket hat and a scarf."""
    L = Layer(x, z, 50, 100, 50, 20); sx, sy = P(x, z); Q = L.part(); ball = lambda R: (lambda t: R * math.sqrt(max(.03, 1 - (2 * t - .95) ** 2))); Q.lathe(sx, sy + 3, 34, ball(21), SNOW, 5.4, 1); Q.lathe(sx, sy - 21, 5, lambda t: 13.5, scarf, 4., 3); Q.lathe(sx, sy - 27, 26, ball(15), SNOW, 5.8, 2)
    for k in range(13):
        Q.dot(sx + 6, sy - 17 + k, scarf[4 if k % 4 < 2 else 2], 5)
    Q.outline(); L.over(Q)
    for a in (-6, 4):
        L.dot(sx + a, sy - 38, '#211c2b', 3, 3); L.dot(sx + a, sy - 38, '#ffffff')
    L.dot(sx - 1, sy - 34, '#ea8a3c', 7, 2); L.dot(sx - 1, sy - 33, '#b45a22', 6); L.dot(sx - 9, sy - 33, PLUM[4], 3, 2); L.dot(sx + 7, sy - 33, PLUM[4], 3, 2)
    for y in (-11, -4):
        L.dot(sx - 1, sy + y, '#33202b', 3, 3); L.dot(sx - 1, sy + y, '#8f624b')
    pail(L, sx + 1, sy - 48, 9, 11); L.stamp()


def house_plant(x, z):
    """Little pine in a blue pot."""
    L = Layer(x, z, 50, 90, 50, 20); sx, sy = P(x, z); Q = L.part(); Q.lathe(sx, sy + 2, 15, lambda t: 9 + 4 * t + (1 if t > .85 else 0), INDIGO, 4.2, 1, ((.4, .5, TILEW, 4.6), (.85, 1, INDIGO, 5.4))); Q.disc(sx, sy - 13, 12, 1.4, BARK); Q.outline(outside=True); L.over(Q); Q = L.part()
    for i in range(22):
        a = round(5 * math.sin(i * .2)); Q.dot(sx - 2 + a, sy - 14 - i, BARK[4]); Q.dot(sx - 1 + a, sy - 14 - i, BARK[3], 2); Q.dot(sx + 1 + a, sy - 14 - i, BARK[1])
    Q.outline(outside=True); L.over(Q)
    for dx, dy, w, n in ((-10, -24, 24, 13), (11, -30, 26, 14), (0, -38, 28, 17)):
        Q = L.part(); a, b = (Q.px + .5 - sx - dx) / (w / 2), (Q.py + .5 - sy - dy) / (n / 2); ok = a * a + np.where(b > 0, b * 1.5, b) ** 2 < 1 + .14 * np.sin(Q.px * 1.9 + dy); lv = 4.4 - b * 1.9 - a * .9 + (iso.rnd(Q.px, Q.py, dy + 40) > .7) * .9 - (iso.rnd(Q.px, Q.py, dy + 41) > .8) * .9; Q.rgb[ok] = LEAF[np.clip(np.round(lv[ok]).astype(int), 0, 7)]; Q.on |= ok; Q.outline(); L.over(Q)
    L.stamp()


def private_sign(x, z):
    """Board that keeps a bath for one guest."""
    L = Layer(x, z, 40, 70, 40, 20); sx, sy = P(x, z); Q = L.part(); Q.flat(post(46, 5, 3, 4.2), sx, sy, DARK); Q.outline(outside=True); L.over(Q); Q = L.part(); B = planked(44, 27, 8, 5.2, 9); B[0], B[:, 0] = 6.6, 6.2; Q.flat(B, sx, sy - 21, HINOKI); t = text_im('전세', 15, '#832736'); Q.paste(recolour(t, '#f5d493'), sx - t.width // 2 + 1, sy - 41); Q.paste(t, sx - t.width // 2, sy - 42); Q.outline(outside=True); L.over(Q); S = snow_cap(46, 6, 4, 3); Q = L.part(); Q.flat(S, sx, sy - 44, SNOW); L.over(Q); L.stamp()
