"""Placeholder art of the first test version, cut out of the mockup's own drawing code (iso.py, scene.py, layout.py).
Writes apps/seolhwacheon/src/art/{atlas.png, atlas.json, icon-*.png}. Run here: py game_art.py
Every picture is drawn twice, on two backgrounds; pixels that differ are see-through. Nothing here is final game art."""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import iso
import scene
from iso import P, bamboo, bare, blob, box, faceX, faceZ, ground, img, line, pick, pine, put, rgb, rnd, stand_in_body, HGT, U, W
from scene import *

ns = dict(vars(scene), W=W, HGT=HGT); exec(open('layout.py', encoding='utf8').read(), ns)               # only for its small helpers; nothing is drawn
TILE, TILES, bowl_food, roof_z, red_lantern = ns['TILE'], ns['TILES'], ns['FOOD'], ns['roof_z'], ns['red_lantern']
OUT = '../../../apps/seolhwacheon/src/art/'; os.makedirs(OUT, exist_ok=True)
BX, BZ, PLOT = 24, 24, 12                                                                 # where things are drawn; a multiple of 12 keeps the patterns joined up
frames, pieces = {}, {}                                                                   # name -> (image, dx, dy) from the point P(BX, BZ); piece name -> strips


def cut(name, fn, pad=(900, 700, 900, 500)):
    """Draws fn() on red and on green and keeps what is the same; stores the offset from the footprint's far corner."""
    ox, oy = P(BX, BZ); x0, y0, x1, y1 = max(0, ox - pad[0]), max(0, oy - pad[1]), min(W, ox + pad[2]), min(HGT, oy + pad[3]); got = []
    for c in ((255, 0, 60), (0, 255, 90)):
        img.paste(c, (x0, y0, x1, y1)); scene.GLOW.clear(); scene.STEAM.clear(); fn(); got.append(np.asarray(img.crop((x0, y0, x1, y1))).copy())
    same = (got[0] == got[1]).all(2); ys, xs = np.nonzero(same)
    if not len(ys):
        raise ValueError(name + ' is empty')
    a, b, c, d = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    im = np.dstack([got[0], same * np.uint8(255)])[b:d, a:c]; im[im[..., 3] == 0] = 0
    frames[name] = (Image.fromarray(im.astype(np.uint8)), int(x0 + a - ox), int(y0 + b - oy))


def strips(name, rect, frame=None):
    """Cuts a standing thing into 32px columns, each with the depth (x + z) of its footprint at that column, so people pass it correctly on every side."""
    frame = frame or name; im, dx, _ = frames[frame]; x0, z0, x1, z1 = rect; out = []
    for k in range(math.floor(dx / 32), math.ceil((dx + im.width) / 32)):
        a, b = max(dx, k * 32), min(dx + im.width, k * 32 + 32)
        if b <= a:
            continue
        s = min(max((a + b) / 2 / 32, x0 - z1 + .02), x1 - z0 - .02)
        lo, hi = max(x0 + x0 - s, z0 + z0 + s), min(x1 + x1 - s, z1 + z1 + s)
        out.append([int(a - dx), int(b - a), round((lo + hi) / 2, 2)])
    pieces[name] = out


# ---------- facilities, drawn for each quarter turn from one description ----------
class Model:
    """Boxes in the facility's own frame: u along its width, v from the back to the entrance side."""
    def __init__(self, kind, w, d, turn):
        self.kind, self.w, self.d, self.turn, self.items, self.rect = kind, w, d, turn, {}, {}

    def at(self, u, v):
        return [(u, v), (v, self.w - u), (self.w - u, self.d - v), (self.d - v, u)][self.turn]

    def area(self, u0, v0, u1, v1):
        (a, b), (c, e) = self.at(u0, v0), self.at(u1, v1); return min(a, c), min(b, e), max(a, c), max(b, e)

    def put(self, part, u0, v0, u1, v1, fn, key=None):
        r = self.area(u0, v0, u1, v1); self.items.setdefault(part, []).append(((r[0] + r[1] + r[2] + r[3]) / 2 if key is None else key, lambda: fn(*(q + (BX if i % 2 == 0 else BZ) for i, q in enumerate(r)))))
        o = self.rect.get(part); self.rect[part] = r if not o else (min(o[0], r[0]), min(o[1], r[1]), max(o[2], r[2]), max(o[3], r[3]))

    def box(self, part, u0, v0, u1, v1, h0, h1, *mat, **kw):
        self.put(part, u0, v0, u1, v1, lambda a, b, c, d: box(a, b, c, d, h0, h1, *mat), **kw)

    def dot(self, part, u, v, fn, **kw):
        self.put(part, u - .01, v - .01, u + .01, v + .01, lambda a, b, c, d: fn((a + c) / 2, (b + d) / 2), **kw)

    def save(self):
        out = []
        for part, items in self.items.items():
            name = f'{self.kind}-{self.turn}-{part}'; items.sort(key=lambda t: t[0]); cut(name, lambda: [f() for _, f in items])
            if part.startswith('flat'):
                frames[name] += ('flat',)
            else:
                strips(name, self.rect[part])
            out.append(name)
        models[f'{self.kind}-{self.turn}'] = out


models = {}
WOOD = (planks, wood_wall, wood_wall, '#38231d', '#cf9b70')
PALE = (planks, '#93603c', '#78492f', '#3b241b', '#e0b487')


def paper(u, h):
    return np.where((((u * 1.5) % 1 < .07) | (h > 44) | ((h - 10) % 12 < 1.3) | (h < 13))[:, None], rgb('#613e2e'), rgb('#f3e3c0'))


def back_screen(m, part, side, length, gap=None):
    """Paper screen along a far edge of the footprint: side 'x' is the edge x = 0, 'z' the edge z = 0."""
    for a, b in ([(0, length)] if not gap else [(0, gap[0]), (gap[1], length)]):
        def f(a=a, b=b):
            if side == 'x':
                faceX(BZ + a, BZ + b, BX + .08, 8, 48, paper); line(P(BX + .08, BZ + a, 49), P(BX + .08, BZ + b, 49), '#8b5d3d', 3)
            else:
                faceZ(BX + a, BX + b, BZ + .08, 8, 48, paper); line(P(BX + a, BZ + .08, 49), P(BX + b, BZ + .08, 49), '#8b5d3d', 3)
        m.items.setdefault(part, []).append((-9, f))


def front_sill(m, part, side, w, d, gap=None):
    """Low edge on the sides towards the viewer."""
    length = d if side == 'x' else w
    for a, b in ([(0, length)] if not gap else [(0, gap[0]), (gap[1], length)]):
        m.items.setdefault(part, []).append((90, (lambda a=a, b=b: box(BX + w - .14, BZ + a, BX + w, BZ + b, 0, 20, '#b98256', '#8f6041', '#744d38', '#38231d', '#d6a479')) if side == 'x' else (lambda a=a, b=b: box(BX + a, BZ + d - .14, BX + b, BZ + d, 0, 20, '#b98256', '#8f6041', '#744d38', '#38231d', '#d6a479'))))


def room_model(turn, name='room', mark='snow', quilt=('#5f83b8', '#87a8d4')):
    m = Model(name, 5, 5, turn); m.box('flat', 0, 0, 5, 5, 0, 10, tatami, '#8b5d3d', '#75492f', '#4b2f25', key=-99)
    for u in (.7, 2.7):                                                                    # futon, pillow at the back
        m.box('flat', u, .7, u + 1.5, 3.5, 10, 15, '#f5efe2', '#d9cfbd', '#c9bfae', '#8b7a6c', key=0)
        m.box('flat', u + .2, .8, u + 1.3, 1.4, 15, 21, '#ffffff', '#dfe4ee', '#ccd3e0', '#8b90a8', key=1 if turn in (0, 1) else 3)
        m.box('flat', u - .04, 1.65, u + 1.54, 3.56, 15, 21, lambda x, z: pick(quilt, (np.floor(x * 3) + np.floor(z * 3)) % 2), quilt[0], quilt[0], '#59405a', quilt[1], key=2)
    # The entrance side has a two-tile opening with posts and the picture that matches the key.
    sides = {'x0': ('x', 5), 'z0': ('z', 5)}; entry = ['z1', 'x1', 'z0', 'x0'][turn]; gap = (1.6, 3.4)
    for s in ('x0', 'z0'):
        back_screen(m, 'back' + s[0], s[0], 5, gap if entry == s else None); m.rect['back' + s[0]] = (0, 0, .1, 5) if s == 'x0' else (0, 0, 5, .1)
    for s in ('x1', 'z1'):
        front_sill(m, 'front' + s[0], s[0], 5, 5, gap if entry == s else None); m.rect['front' + s[0]] = (4.86, 0, 5, 5) if s == 'x1' else (0, 4.86, 5, 5)
    part = ('front' if entry[1] == '1' else 'back') + entry[0]
    def sign(x, z):
        s = P(x, z, 84); d = ImageDraw.Draw(img); d.rectangle([s[0] - 15, s[1] - 1, s[0] + 14, s[1] + 28], fill='#4b2f25'); d.rectangle([s[0] - 13, s[1] + 1, s[0] + 12, s[1] + 26], fill='#f2dfb8'); emblem(s[0] - 8, s[1] + 6, mark)
    edge = 4.93 if entry[1] == '1' else 4.93
    for u in gap:
        m.items.setdefault(part, []).append((95, lambda u=u: (lambda q: box(BX + q[0] - .09, BZ + q[1] - .09, BX + q[0] + .09, BZ + q[1] + .09, 0, 58, '#8f6041', '#6d4533', '#5a3826', '#2f1d18'))(m.at(u, edge))))
    m.items[part].append((96, lambda: sign(*(lambda q: (BX + q[0], BZ + q[1]))(m.at(gap[1], edge)))))
    m.save()


def tub_model(turn):
    m = Model('tub', 5, 4, turn); rim, h = .42, 26
    def stave(a, b):
        return lambda u, v: pick([a, '#93603c', '#a8734a', b], np.where((v > 7) & (v < 10) | (v > 18) & (v < 21), 3, np.where(u * 3 % 1 < .08, 0, 1 + (rnd(np.floor(u * 3)) > .5))))
    def body(x0, z0, x1, z1):
        box(x0, z0, x1, z1, 0, h, planks, stave('#5f3b26', '#b98256'), stave('#4f3020', '#a67a4a'), '#3b241b', '#e0b487'); a, b, c, d = x0 + rim, z0 + rim, x1 - rim, z1 - rim
        ground(a, b, c, d, '#33424f', h); faceZ(a, c, b, h - 10, h, '#6f462d'); faceX(b, d, a, h - 10, h, '#5f3b26')
        iso.paint([P(a, b, h - 7), P(c, b, h - 7), P(c, d, h), P(a, d, h)], at_level(water(*WARM), h - 7))
        for p, q in (((a, d), (c, d)), ((c, d), (c, b)), ((a, b), (c, b)), ((a, b), (a, d))):
            line(P(*p, h), P(*q, h), '#4a2d20')
        ground(a + .25, b + .3, c - .3, b + .85, water(WARM[1], WARM[2], WARM[2], WARM[3]), h - 7)
    m.put('body', .06, .06, 4.94, 3.72, body)
    m.box('body', 1.6, 3.74, 3.4, 3.98, 0, 11, *PALE)                                        # step on the entrance side
    m.rect['body'] = m.area(0, 0, 5, 4)
    m.save()
    # The same tub without water: shown until a channel reaches it.
    n = Model('tubdry', 5, 4, turn)
    def empty(x0, z0, x1, z1):
        body(x0, z0, x1, z1); a, b, c, d = x0 + rim, z0 + rim, x1 - rim, z1 - rim
        ground(a, b, c, d, '#5a3c2a', h); faceZ(a, c, b, h - 22, h, stave('#3f281b', '#7a5334')); faceX(b, d, a, h - 22, h, stave('#382318', '#6d492d'))
        iso.paint([P(a, b, 4), P(c, b, 4), P(c, d, h), P(a, d, h)], lambda px, py: pick(['#4a3122', '#5d402c', '#6d4c34'], np.floor((px + 2 * py) / 14) % 3)); line(P(a, d, h), P(c, d, h), '#4a2d20'); line(P(c, d, h), P(c, b, h), '#4a2d20')
    n.put('body', .06, .06, 4.94, 3.72, empty); n.box('body', 1.6, 3.74, 3.4, 3.98, 0, 11, *PALE); n.rect['body'] = n.area(0, 0, 5, 4); n.save()


def bell(x, z):
    s = P(x, z, 34); d = ImageDraw.Draw(img); d.ellipse([s[0] - 11, s[1] - 8, s[0] + 10, s[1] + 3], fill='#b98a2f'); d.pieslice([s[0] - 11, s[1] - 20, s[0] + 10, s[1] + 5], 180, 360, fill='#f0c95c'); d.rectangle([s[0] - 2, s[1] - 24, s[0] + 1, s[1] - 20], fill='#b98a2f')


def keys(x, z):
    s = P(x, z, 52); d = ImageDraw.Draw(img); d.line([s[0], s[1], s[0], s[1] + 7], fill='#d8b24a', width=2); d.rectangle([s[0] - 5, s[1] + 7, s[0] + 5, s[1] + 23], fill='#8a5a39'); d.rectangle([s[0] - 4, s[1] + 8, s[0] + 4, s[1] + 21], fill='#e9b981'); d.rectangle([s[0] - 2, s[1] + 12, s[0] + 2, s[1] + 16], fill='#5b8fc9')


def desk_model(turn):
    m = Model('desk', 5, 2, turn)
    m.box('rack', .25, .04, 4.75, .2, 0, 62, '#8f6041', wood_wall, '#5a3826', '#38231d', '#b98256')
    for i in range(4 if turn in (0, 1) else 0):                                              # seen from behind, the keys hang on the far side
        m.dot('rack', .9 + i * 1.07, .22, keys, key=99)
    m.rect['rack'] = m.area(.2, 0, 4.8, .25)
    m.box('counter', .1, 1.15, 4.9, 1.95, 0, 34, planks, lambda u, h: np.where((h > 29)[:, None], rgb('#b98256'), np.where(((u * 1.2) % 1 < .06)[:, None], rgb('#4b2f25'), wood_wall(u, h))), wood_wall, '#38231d', '#d6a479')
    m.box('counter', 2, 1.3, 3, 1.8, 34, 38, '#f4ecd8', '#cbbb98', '#b5a582', '#6b5744', key=90); m.dot('counter', .7, 1.55, lambda x, z: vase(x, z, 34), key=91); m.dot('counter', 4.3, 1.55, bell, key=92)
    m.save()


def pot(c, soup):
    def f(x, z):
        s = P(x, z, 34); d = ImageDraw.Draw(img); d.ellipse([s[0] - 17, s[1] - 14, s[0] + 16, s[1] + 4], fill=c); d.rectangle([s[0] - 17, s[1] - 21, s[0] + 16, s[1] - 5], fill=c); d.rectangle([s[0] - 17, s[1] - 21, s[0] - 14, s[1] - 5], fill='#aab3c4'); d.ellipse([s[0] - 17, s[1] - 29, s[0] + 16, s[1] - 12], fill=soup, outline='#262b38')
    return f


def kitchen_model(turn):
    m = Model('kitchen', 6, 4, turn)
    m.put('flat', 0, 0, 6, 4, lambda a, b, c, d: ground(a, b, c, d, lambda x, z: pick(['#8d97a6', '#a9b3c0', '#b8c1cc'], np.where((x * 1.5 % 1 < .05) | (z * 1.5 % 1 < .05), 0, 1 + (np.floor(x * 1.5) + np.floor(z * 1.5)) % 2))))
    m.box('stove', .05, .05, 5.95, 1.05, 0, 32, '#8a94a4', TILE, TILE, '#39414f', '#f4f7fa')
    for i, (c, s) in enumerate((('#3f4656', '#6d778a'), ('#8d4a3a', '#e9d8a8'), ('#3f4656', '#f4efe2'), ('#4c6f7d', '#d98b5a'))):
        m.dot('stove', .9 + i * 1.4, .55, pot(c, s), key=50 + sum(m.at(.9 + i * 1.4, .55)))
    m.box('counter', .05, 3.05, 5.95, 3.9, 0, 30, *WOOD)
    for i, f in enumerate(('#f0c56a', '#e8eef2', '#d98b5a', '#f0c56a', '#e8eef2')):
        m.dot('counter', .7 + i * 1.15, 3.45, lambda x, z, f=f: bowl(x, z, 30, f), key=50 + sum(m.at(.7 + i * 1.15, 3.45)))
    m.save()


def dining_model(turn):
    m = Model('dining', 6, 6, turn); m.box('flat', 0, 0, 6, 6, 0, 10, tatami, '#8b5d3d', '#75492f', '#4b2f25', key=-99)
    for u in (1.6, 4.3):
        for v in (.75, 2.45, 3.65, 5.35):
            m.put('flat', u - .4, v - .4, u + .4, v + .4, lambda a, b, c, d: box(a, b, c, d, 10, 14, '#5c6fa8', '#4a5a8e', '#41507f', '#2f3a63'))
    for k, v in enumerate((1.2, 4.1)):
        part = f'table{k}'; m.box(part, .7, v, 5.3, v + .8, 20, 24, planks, '#74492f', '#5f3a27', '#3b241b', '#cf9b70')
        for u in (.85, 5.05):
            for q in (v + .1, v + .62):
                m.box(part, u, q, u + .12, q + .12, 10, 20, '#5f3a27', '#5f3a27', '#4b2f25', None, key=-50)
        for i, f in enumerate(('#f0c56a', '#e8eef2', '#d98b5a')):
            m.dot(part, 1.5 + i * 1.5, v + .4, lambda x, z, f=f: bowl(x, z, 24, f), key=50)
    m.save()


for t in range(4):
    room_model(t); room_model(t, 'room2', 'camellia', ('#b04a55', '#d0737a')); tub_model(t); desk_model(t); kitchen_model(t); dining_model(t)


# ---------- ground by plots, edges of the house, the mountain ----------
def snow12(seed):
    """Snow that repeats every 12 tiles, so plots join without a seam."""
    k = 2 * math.pi / PLOT
    def f(x, z):
        n = rnd(np.floor(x % PLOT * 8), np.floor(z % PLOT * 8), seed); w = np.sin(2 * k * x + 1.3 * np.sin(k * z) + seed * 0) + np.sin(k * 2 * z + k * x)
        d = np.sin((x + z) * k * 8 + np.sin((x - z) * k * 2) * 2); a, b = np.floor(x % PLOT * 1.2), np.floor(z % PLOT * 1.2)
        return pick(['#d3dfef', '#e6eef8', '#edf3fb', '#ffffff'], np.where(n > .99, 3, np.where(n < .012, 0, np.where((d > .985) & (rnd(a, b, seed) > .62), 0, np.where(w > .75, 2, 1)))))
    return f


def floor12(x, z):
    return planks(x % PLOT, z % PLOT)


for s in range(3):
    cut(f'snow-{s}', lambda: ground(BX, BZ, BX + PLOT, BZ + PLOT, snow12(s)))
cut('floor', lambda: ground(BX, BZ, BX + PLOT, BZ + PLOT, floor12))
def road(x, z):
    row = np.floor(z % PLOT * 1.5); sh = x % PLOT * 1.5 + (row % 2) * .5; col = np.floor(sh); fx, fz = sh - col - .5, z * 1.5 % 1 - .5; r = np.abs(fx) ** 2.6 + np.abs(fz) ** 2.6
    s = pick(['#7c879d', '#929db2', '#a5b0c4'], np.floor(rnd(row, col) * 3)); rim = pick(['#aebbd3'], x * 0); return np.where((r < .075)[:, None], s, np.where((r < .115)[:, None], rim, snow12(0)(x, z)))
cut('road', lambda: ground(BX, BZ, BX + 4, BZ + PLOT, road))
def slate1(x, z):
    e = (x % 1 < .05) | (z % 1 < .05); return pick(['#4a5468', '#68748b', '#76839a', '#8593a9'], np.where(e, 0, 1 + np.floor(rnd(np.floor(x * 2), np.floor(z * 2)) * 3)))
for i in range(4):
    cut(f'slate-{i}', lambda: ground(BX, BZ, BX + 1, BZ + 1, lambda x, z: slate1(x + i * 3, z + i)))


def wall(name, side, fn, top, h0=0, cap=True):
    """Twelve tiles of wall on the far edge x = 0 ('x') or z = 0 ('z') of a plot."""
    def f():
        if side == 'x':
            faceX(BZ, BZ + PLOT, BX, h0, top, fn)
        else:
            faceZ(BX, BX + PLOT, BZ, h0, top, fn)
        if cap:
            a, b = P(BX, BZ, top + 6), P(*((BX, BZ + PLOT) if side == 'x' else (BX + PLOT, BZ)), top + 6); line(a, b, '#8f6248', 4); line((a[0], a[1] - 5), (b[0], b[1] - 5), '#f3f7fd', 7); line((a[0], a[1] + 3), (b[0], b[1] + 3), '#38231d', 2)
    cut(name, f); strips(name, (0, 0, .01, PLOT) if side == 'x' else (0, 0, PLOT, .01))


def rock(u, h):
    return cliff(u, h)


wall('wall-x', 'x', inn_wall, WALL); wall('wall-z', 'z', inn_wall, WALL); wall('cliff', 'z', rock, HILL, cap=False)
def stub(side):
    def f():
        if side == 'z':
            faceZ(BX, BX + PLOT, BZ, 0, 20, lambda u, h: np.where((h > 16)[:, None], rgb('#613e2e'), np.where((u % 3 < .12)[:, None], rgb('#4b2f25'), rgb('#cdb994')))); iso.paint([P(BX, BZ - .3, 20), P(BX + PLOT, BZ - .3, 20), P(BX + PLOT, BZ, 20), P(BX, BZ, 20)], '#f3f7fd'); line(P(BX, BZ, 20), P(BX + PLOT, BZ, 20), '#b9c8e0')
        else:
            faceX(BZ, BZ + PLOT, BX, 0, 20, lambda u, h: np.where((h > 16)[:, None], rgb('#54352a'), np.where((u % 3 < .12)[:, None], rgb('#432a22'), rgb('#b8a684')))); iso.paint([P(BX - .3, BZ, 20), P(BX, BZ, 20), P(BX, BZ + PLOT, 20), P(BX - .3, BZ + PLOT, 20)], '#f3f7fd'); line(P(BX, BZ, 20), P(BX, BZ + PLOT, 20), '#b9c8e0')
    cut(f'stub-{side}', f); strips(f'stub-{side}', (0, 0, .01, PLOT) if side == 'x' else (0, 0, PLOT, .01))
stub('x'); stub('z')
def gate():
    x0, x1, z = BX, BX + 4, BZ
    box(x0 - .1, z, x1 + .1, z + .9, 0, 5, '#b3bdcd', '#76829a', '#65718a', '#3a4358')
    for x in (x0 - .1, x1 + .1):
        box(x - .16, z - .2, x + .16, z + .15, 0, 138, '#744d38', '#5a3826', '#4b2f25', '#2f1d18')
    box(x0 - .7, z - .25, x1 + .7, z + .2, 132, 144, '#8f6041', '#6d4533', '#5a3826', '#2f1d18')
    for i in range(5):
        faceZ(x0 + .12 + i * .77, x0 + .82 + i * .77, z + .1, 94, 131, lambda u, h: pick(['#2b3f70', '#35508a'], (u * 5 + h * .25) % 5 < 1))
    s = P(x0 + 2, z + .1, 127); emblem(s[0] - 15, s[1] - 2, 'snow', 2); roof_z(x0 - 1.1, x1 + 1.1, z, 156); red_lantern(x0 - .8, z + 1.1, 128); red_lantern(x1 + .8, z + 1.1, 128)
cut('gate', gate); strips('gate', (-.9, 0, 4.9, .4))

# ---------- the spring and its channels ----------
def spring():
    scene.todo.clear(); rock_bath(BX, BZ, BX + 5, BZ + 4, ('#4fb9b4', '#74d2c6', '#a5e7d7', '#f2fffa'), GREYROCK, 4, 1.6, .4, .85, .7)
    for _, f in sorted(scene.todo, key=lambda t: t[0]):
        f()
    scene.todo.clear()
cut('spring', spring); strips('spring', (0, 0, 5, 4))


def water_tile(mask, wet, h=6):
    """One channel tile; bits: 1 to +x, 2 to +z, 4 to -z, 8 to -x."""
    x, z = BX, BZ; stone = lambda u, v: pick(['#7a8599', '#8f9aaf', '#9aa5ba'], np.floor(rnd(np.floor(u * 4), np.floor(v * 4)) * 3))
    box(x, z, x + 1, z + 1, 0, h, stone, '#566178', '#4a546b', None); g = .2
    rects = [(g, g, 1 - g, 1 - g)] + [r for bit, r in ((1, (1 - g, g, 1, 1 - g)), (2, (g, 1 - g, 1 - g, 1)), (4, (g, 0, 1 - g, g)), (8, (0, g, g, 1 - g))) if mask & bit]
    for a, b, c, d in rects:
        ground(x + a, z + b, x + c, z + d, '#2c5f70' if wet else '#59637a', h)
    for a, b, c, d in rects:
        s = 2 if wet else 0
        if wet:
            ground(x + a, z + b, x + c, z + d, water('#3c9db0', '#52b5c2', '#7fd0d4', '#e2fbfa'), h - s)
        else:
            ground(x + a, z + b, x + c, z + d, lambda u, v: pick(['#6b7488', '#626b80', '#7a8397'], np.floor(rnd(np.floor(u * 8), np.floor(v * 8)) * 3)), h - 1)
    e = '#39435a'                                                                          # rim where the water stops
    for bit, p, q in ((1, (1 - g, g), (1 - g, 1 - g)), (2, (g, 1 - g), (1 - g, 1 - g)), (4, (g, g), (1 - g, g)), (8, (g, g), (g, 1 - g))):
        if not mask & bit:
            line(P(x + p[0], z + p[1], h), P(x + q[0], z + q[1], h), e)
    for bit, (p, q), (r, s) in ((1, ((1 - g, g), (1, g)), ((1 - g, 1 - g), (1, 1 - g))), (2, ((g, 1 - g), (g, 1)), ((1 - g, 1 - g), (1 - g, 1))), (4, ((g, 0), (g, g)), ((1 - g, 0), (1 - g, g))), (8, ((0, g), (g, g)), ((0, 1 - g), (g, 1 - g)))):
        if mask & bit:
            line(P(x + p[0], z + p[1], h), P(x + q[0], z + q[1], h), e); line(P(x + r[0], z + r[1], h), P(x + s[0], z + s[1], h), e)
for mask in range(16):
    cut(f'wet-{mask}', lambda: water_tile(mask, True)); cut(f'dry-{mask}', lambda: water_tile(mask, False))
cut('bridge-x', lambda: box(BX - .12, BZ + .04, BX + 1.12, BZ + .96, 7, 12, lambda x, z: planks(z, x), '#74492f', '#5f3a27', '#3b241b', '#cf9b70'))     # crossed along x
cut('bridge-z', lambda: box(BX + .04, BZ - .12, BX + .96, BZ + 1.12, 7, 12, planks, '#74492f', '#5f3a27', '#3b241b', '#cf9b70'))
def falls():
    faceZ(BX + .16, BX + .84, BZ, 2, HILL + 4, lambda u, h: pick(['#52b5c2', '#7fd0d4', '#c9f3f2', '#ffffff'], rnd(np.floor(u * 14), np.floor(h / 9)) * 4)); box(BX - .08, BZ - .1, BX + 1.08, BZ + .16, HILL - 7, HILL + 3, '#8f6041', '#6d4533', '#5a3826', '#38231d')
    s = P(BX + .5, BZ + .2, 2); d = ImageDraw.Draw(img); d.ellipse([s[0] - 17, s[1] - 7, s[0] + 16, s[1] + 6], fill='#dff8f6'); d.ellipse([s[0] - 10, s[1] - 4, s[0] + 9, s[1] + 3], fill='#ffffff')
cut('falls', falls); strips('falls', (0, 0, 1, .02))

# ---------- trees and small things ----------
at0 = lambda: P(BX, BZ)
for i in range(5):
    cut(f'pine-{i}', lambda: pine(*at0(), 1.02 + .13 * i, i * 7 + 3, .32 + .04 * i))
for i in range(3):
    cut(f'bare-{i}', lambda: bare(*at0(), 1.15 + .16 * i, i * 5 + 2, '#e79ab2' if i == 2 else None))
for i in range(2):
    cut(f'bamboo-{i}', lambda: bamboo(*at0(), 1.1 + .25 * i, i + 4)); cut(f'rock-{i}', lambda: blob(*at0(), 78 - 18 * i, 52 - 14 * i, GREYROCK, i * 4 + 2, .46))
cut('stone-lantern', lambda: scene.stone_lantern(BX, BZ)); cut('lantern', lambda: scene.lantern(BX, BZ, 0, 54)); cut('plant', lambda: ns['plant'](BX, BZ)); cut('snowman', lambda: scene.snowman(BX, BZ, 1.5, '#e08a4a'))
cut('sign', lambda: (lambda s, d: (d.rectangle([s[0] - 2, s[1] - 46, s[0] + 1, s[1]], fill='#4b2f25'), d.rectangle([s[0] - 22, s[1] - 50, s[0] + 21, s[1] - 22], fill='#4b2f25'), d.rectangle([s[0] - 20, s[1] - 48, s[0] + 19, s[1] - 24], fill='#f2dfb8'), setattr(d, 'fontmode', '1'), d.text((s[0], s[1] - 36), '전세', fill='#8c313c', font=F[15], anchor='mm')))(at0(), ImageDraw.Draw(img)) if (F := {15: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 15)}) else None)

# ---------- people without drawings yet ----------
BODY = ART + 'garden-body-head85-v1/'; TMP = os.environ.get('TEMP', '.') + '/seolhwacheon-'
LOOKS = {'guest0': ('bun', 0), 'guest1': ('tail', 1), 'guest2': ('bob', 2), 'guest3': ('long', 0), 'ludmilla': ('long', 3), 'mica': ('short', 3)}
for who, (style, tone) in LOOKS.items():
    for side in ('se', 'ne'):
        for pose in ('idle', 'walk', 'sit'):
            sheet = Image.open(BODY + f'{pose}-{side}.png').convert('RGBA'); n = sheet.width // 96
            for k in range(n):
                f = f'{TMP}cut-{side}.png'; sheet.crop((k * 96, 0, k * 96 + 96, 96)).save(f); im = stand_in_body(f, style, tone); frames[f'{who}-{pose}-{side}' + (f'-{k}' if n > 1 else '')] = (im, -48, -89 if pose == 'sit' else -91)
for side in ('se', 'ne'):
    os.remove(f'{TMP}cut-{side}.png')

# Heads only, for the water and the futon: the head layers of the approved drawings (row 76 is the neck).
for who, layer, game in (('neon', 'neon-vision-eye-idle-96-v1', 'neon/v1'), ('scarlet', 'scarlet2-base-v2', 'scarlet2/approved-v6'), ('snow', 'snow-white-idle-96-v2', 'snow-white/v3')):
    mask = Image.open(ART + layer + '/head-se.png').convert('RGBA').getchannel('A'); im = Image.new('RGBA', (128, 128)); im.paste(Image.open(SPR + game + '/idle-se.png').convert('RGBA'), (0, 0), mask); frames[f'{who}-head'] = (im.crop((0, 0, 128, 80)), -64, -76)
for who, (style, tone) in LOOKS.items():
    frames[f'{who}-head'] = (frames[f'{who}-idle-se'][0].crop((0, 0, 96, 53)), -48, -52)

# ---------- temperature tags, wish bubbles, small effects ----------
B = {s: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', s) for s in (11, 12, 13)}
KIND = {'over': ('#8e2f3f', '#ffe3dc'), 'hot': ('#d8503f', '#fff3e6'), 'warm': ('#e58f2c', '#fffbe9'), 'mild': ('#3f97c9', '#f0fbff'), 'cold': ('#7b86a0', '#f3f6fb')}
kind = lambda t: 'over' if t >= 47 else 'hot' if t >= 44 else 'warm' if t >= 40 else 'mild' if t >= 36 else 'cold'
def picture(name, w, h, fn, dx, dy):
    im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im); d.fontmode = '1'; fn(im, d); frames[name] = (im, dx, dy)
for t in range(20, 49):
    c, ink = KIND[kind(t)]
    picture(f't-{t}', 22, 17, lambda im, d: (d.rectangle([0, 1, 21, 15], fill='#3a2530'), d.rectangle([1, 0, 20, 16], fill='#3a2530'), d.rectangle([1, 1, 20, 15], fill=c), d.text((11, 8), str(t), fill=ink, font=B[13], anchor='mm')), -11, -8)
src = open('ui.py', encoding='utf8').read(); a = src.index('def icon(name):'); icons = {'Image': Image, 'rgb': rgb, 'A': lambda p: SPR + p}; exec(src[a:src.index('def put_icon')], icons); icon = icons['icon']
extra = {'key-room': ['................', '..........###...', '.........#yyy#..', '.........#y.y#..', '.........#yyy#..', '........#y###...', '.......#y#......', '......#y#.......', '.....#yy#.......', '.....##y#.......', '...####.........', '..#BBBB#........', '..#BrrB#........', '..#BrrB#........', '..#BBBB#........', '...####.........'],
         'key-shoe': ['................', '................', '.....######.....', '....#BBBBBB#....', '....#B....B#....', '....#BBBBBB#....', '....#BBBBBB#....', '....#BBddBB#....', '....#BBddBB#....', '....#BBBBBB#....', '....#BBddBB#....', '....#BBddBB#....', '....#BBBBBB#....', '.....######.....', '................', '................'],
         'drop': ['................', '.......##.......', '......#cc#......', '......#cc#......', '.....#cccc#.....', '.....#cccc#.....', '....#cccccc#....', '....#cwcccc#....', '...#cwcccccc#...', '...#cwcccccc#...', '...#cwcccccb#...', '...#ccwccccb#...', '....#ccccbb#....', '.....#bbbb#.....', '......####......', '................'],
         'foot': ['................', '....##..........', '...#nn#..##.....', '...#nnn##nn#....', '...#nnn#nnn#....', '...#nnn#nnn#....', '...#nnn#nnn#....', '....#nn#nnn#....', '....####nn#.....', '...#nn##nn#.....', '...#nn#.###.....', '....##.#nn#.....', '.......#nn#.....', '........##......', '................', '................'],
         'star': ['................', '.......##.......', '......#yy#......', '......#yy#......', '.....#yyyy#.....', '.######yy######.', '.#yyyyyyyyyyyy#.', '..#yyyyyyyyyy#..', '...#yyyyyyyy#...', '....#yyyyyy#....', '....#yyyyyy#....', '...#yyyyyyyy#...', '...#yyy##yyy#...', '...#y##..##y#...', '....#......#....', '................'],
         'miss': ['................', '................', '................', '...##......##...', '..#gg#....#gg#..', '...#gg#..#gg#...', '....#gg##gg#....', '.....#gggg#.....', '......#gg#......', '.....#gggg#.....', '....#gg##gg#....', '...#gg#..#gg#...', '..#gg#....#gg#..', '...##......##...', '................', '................']}
col = {'#': '#4a2f3a', 'y': '#f4bd3a', 'B': '#e9b981', 'r': '#c8414b', 'd': '#8a5a39', 'c': '#6cc7e2', 'w': '#ffffff', 'b': '#3f97c9', 'n': '#a8734a', 'g': '#9aa5bd'}
def symbol(name):
    if name in ('dots', 'note'):
        return Image.open(SPR + f'ui/emotes/{name}.png').convert('RGBA')
    if name not in extra:
        return icon(name)
    im = Image.new('RGBA', (16, 16))
    for j, r in enumerate(extra[name]):
        for i, ch in enumerate(r):
            if ch != '.':
                im.putpixel((i, j), (*rgb(col[ch]), 255))
    return im
def bubble(name, sym, k=None, text=None):
    w, h = 46 if k or text else 40, 38 + (14 if k or text else 0)
    def f(im, d):
        x = w // 2; d.polygon([(x - 6, h - 1), (x + 5, h - 1), (x, h + 8)], fill='#4a2f3a'); d.rounded_rectangle([0, 0, w - 1, h - 1], 8, fill='#4a2f3a'); d.rounded_rectangle([2, 2, w - 3, h - 3], 6, fill='#fffdf5'); d.polygon([(x - 4, h - 3), (x + 3, h - 3), (x, h + 4)], fill='#fffdf5')
        s = symbol(sym).resize((32, 32), 0); im.paste(s, (x - 16, 3), s)
        if k or text:
            d.rectangle([5, h - 17, w - 6, h - 4], fill=KIND[k][0] if k else '#8a6d60'); d.text((x, h - 11), text or {'hot': '뜨거운', 'warm': '따뜻한', 'mild': '미지근'}[k], fill='#ffffff', font=B[12], anchor='mm')
    picture(name, w, h + 10, f, -w // 2, -(h + 10))
for k in ('hot', 'warm', 'mild'):
    bubble(f'want-{k}', 'bath', k)
bubble('want-any', 'bath', None, '아무 탕'); bubble('want-noodle', 'noodle'); bubble('want-fish', 'fish'); bubble('want-rice', 'rice'); bubble('want-rice2', 'rice', None, '곱빼기'); bubble('want-rice3', 'rice', None, '3인분')
for n in ('dots', 'star', 'miss', 'key-room', 'key-shoe', 'note'):
    bubble(f'say-{n}', n)
def puff(im, d):
    yy, xx = np.mgrid[0:24, 0:24]; r = np.hypot(xx - 11.5, (yy - 11.5) * 1.2) / 11.5 + (rnd(xx // 3, yy // 3) - .5) * .3; a = np.zeros((24, 24, 4), np.uint8); a[..., :3] = (246, 250, 255); a[..., 3] = np.where(r < .55, 150, np.where(r < .85, 90, np.where(r < 1.05, 40, 0))); big = Image.fromarray(a).resize((48, 48), 0); im.paste(big, (0, 0))
picture('puff', 48, 48, puff, -24, -24)
def glow_(im, d):
    yy, xx = np.mgrid[0:64, 0:128]; r = np.hypot((xx - 63.5) / 63.5, (yy - 31.5) / 31.5); a = np.zeros((64, 128, 4), np.uint8); a[..., :3] = (255, 206, 120); a[..., 3] = np.clip(np.floor(np.clip(1 - r, 0, 1) * 7) / 7 * 150, 0, 255); big = Image.fromarray(a).resize((256, 128), 0); im.paste(big, (0, 0))
picture('glow', 256, 128, glow_, -128, -64)
picture('ripple', 70, 22, lambda im, d: (d.arc([10, 3, 59, 17], 8, 172, fill='#eafdff'), d.arc([2, 1, 67, 21], 25, 155, fill='#9adbe6')), -35, -11)
picture('tile', 66, 34, lambda im, d: d.polygon([(33, 1), (64, 17), (33, 32), (1, 17)], fill='#ffffff'), -33, 0)
picture('spot', 20, 11, lambda im, d: (d.ellipse([0, 0, 19, 10], fill='#7a4a12'), d.ellipse([2, 1, 17, 9], fill='#ffd84a')), -10, -5)

for n in ('bath', 'noodle', 'fish', 'rice', 'star', 'drop', 'foot', 'key-room', 'key-shoe'):
    symbol(n).save(OUT + f'icon-{n}.png', optimize=True)
off = np.asarray(symbol('star')).copy(); y_ = (off[..., :3] == rgb(col['y'])).all(2); off[y_, :3] = rgb('#e2d5bb'); off[(off[..., 3] > 0) & ~y_, :3] = rgb('#b7a68d'); Image.fromarray(off).save(OUT + 'icon-star-off.png', optimize=True)
coin = Image.new('RGBA', (20, 20)); q = ImageDraw.Draw(coin); q.ellipse([0, 0, 19, 19], fill='#39426a'); q.ellipse([1, 1, 18, 18], fill='#e8f1fc'); keep = iso.img; iso.img = coin; emblem(3, 3, 'snow', 1); iso.img = keep; coin.save(OUT + 'icon-song.png', optimize=True)

# ---------- one sheet ----------
order = sorted(frames, key=lambda n: (-frames[n][0].height, n)); WIDTH = 4096; x = y = row = 0; where = {}
for n in order:
    im = frames[n][0]
    if x + im.width + 2 > WIDTH:
        x, y, row = 0, y + row + 2, 0
    where[n] = (x, y); x += im.width + 2; row = max(row, im.height)
sheet = Image.new('RGBA', (WIDTH, y + row))
for n, at in where.items():
    sheet.paste(frames[n][0], at)
sheet.save(OUT + 'atlas.png', optimize=True)
json.dump({'frames': {n: [*where[n], *frames[n][0].size, frames[n][1], frames[n][2]] for n in sorted(frames)}, 'strips': pieces, 'models': models}, open(OUT + 'atlas.json', 'w', newline='\n'), separators=(',', ':'))
print(len(frames), 'pictures,', sum(map(len, pieces.values())), 'strips, sheet', sheet.size, os.path.getsize(OUT + 'atlas.png') // 1024, 'KB')
