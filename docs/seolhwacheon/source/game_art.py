"""Art of the first test version: facilities, ground, buildings and trees drawn with fine.py and things.py; people without drawings yet, tags and bubbles.
Writes apps/seolhwacheon/src/art/{atlas.png, atlas.json, icon-*.png, ludmilla-*.png, mica-*.png, blanc-*.png, noir-*.png, rapunzel-*.png}. Run here: py game_art.py"""
import json
import math
import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import fine
import iso
import scene
import things as T
from iso import P, img, rgb, rnd, stand_in_body, HGT, W
from scene import *

OUT = '../../../apps/seolhwacheon/src/art/'; os.makedirs(OUT, exist_ok=True)
BX, BZ, PLOT = 24, 24, 12                                                                 # where things are drawn; a multiple of 12 keeps the patterns joined up
frames, pieces = {}, {}                                                                   # name -> (image, dx, dy) from the point P(BX, BZ); piece name -> strips


def cut(name, fn, pad=(440, 320, 440, 440)):
    """Catches everything fn() stamps in a see-through picture; stores the offset from the footprint's far corner."""
    ox, oy = P(BX, BZ); x0, y0 = ox - pad[0], oy - pad[1]; im = np.zeros((pad[1] + pad[3], pad[0] + pad[2], 4), np.uint8); keep = iso.put
    def put(colour, on, x, y):
        ys, xs = np.nonzero(on); a, b = xs + x - x0, ys + y - y0; ok = (a >= 0) & (b >= 0) & (a < im.shape[1]) & (b < im.shape[0])
        if not ok.all():
            raise ValueError(name + ' is larger than its sheet')
        im[b, a, :3] = colour[ys, xs]; im[b, a, 3] = 255
    iso.put = put; fn(); iso.put = keep; ys, xs = np.nonzero(im[..., 3]); a, b, c, d = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1; frames[name] = (Image.fromarray(im[b:d, a:c]), int(x0 + a - ox), int(y0 + b - oy))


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


    def place(self, u, v):
        """The map point of a place in the facility."""
        a, b = self.at(u, v); return BX + a, BZ + b


models = {}


def room_model(turn, name='room', kind='snow'):
    """Raised mats, two futons, a lamp and tea; paper screens behind, low panels in front, the picture of the key at the entrance."""
    m = Model(name, 5, 5, turn); m.put('flat', 0, 0, 5, 5, lambda a, b, c, d: T.platform(a, b, c, d, 10, 3), key=-99)
    for u in (.7, 2.7):
        m.put('flat', u, .7, u + 1.5, 3.5, lambda a, b, c, d: T.futon(a, b, c, d, 10, turn, kind))
    m.dot('flat', 2.45, .5, lambda x, z: T.bedside(x, z, 10)); m.dot('flat', .9, 4.25, lambda x, z: T.tea_tray(x, z, 10))
    entry = ['z1', 'x1', 'z0', 'x0'][turn]
    for s in ('x0', 'z0', 'x1', 'z1'):                                                     # the entrance side has a two-tile opening
        side, near = s[0], s[1] == '1'; part = ('front' if near else 'back') + side; m.rect[part] = {'x0': (0, 0, .1, 5), 'z0': (0, 0, 5, .1), 'x1': (4.86, 0, 5, 5), 'z1': (0, 4.86, 5, 5)}[s]
        for a, b in ([(0, 1.6), (3.4, 5)] if entry == s else [(0, 5)]):
            fn = {'x0': lambda a=a, b=b: T.screen_x(BX + .12, BZ + a, BZ + b, 10, 48), 'z0': lambda a=a, b=b: T.screen_z(BX + a, BX + b, BZ + .12, 10, 48), 'x1': lambda a=a, b=b: T.sill(BX + 4.86, BZ + a, BX + 5, BZ + b), 'z1': lambda a=a, b=b: T.sill(BX + a, BZ + 4.86, BX + b, BZ + 5)}[s]
            m.items.setdefault(part, []).append((90 if near else -9, fn))
    part = ('front' if entry[1] == '1' else 'back') + entry[0]
    for k, u in enumerate((1.6, 3.4)):
        m.items[part].append((95 + sum(m.at(u, 4.93)) * .01, lambda u=u: T.pillar(*m.place(u, 4.93), 58)))
    m.items[part].append((97, lambda: T.plaque(*m.place(3.4, 4.93), 84, kind))); m.save()


def tub_model(turn):
    """Four-seat tub; its rim (.42) and water line (19) are where the bathers' places in facilities.ts expect them."""
    for name, wet in (('tub', True), ('tubdry', False)):                                   # dry: shown until a channel reaches it
        m = Model(name, 5, 4, turn); props = [(k, *m.place(u, v)) for k, u, v in (('towel-z' if turn % 2 == 0 else 'towel-x', .27, 2.35), ('pail', 4.62, .42))]
        m.put('body', .06, .06, 4.94, 3.72, lambda a, b, c, d: fine.tub(a, b, c, d, 26, wet, props)); m.put('body', 1.6, 3.72, 3.4, 4, lambda a, b, c, d: fine.duckboard(a, b, c, d, 10)); m.rect['body'] = m.area(0, 0, 5, 4); m.save()


def desk_model(turn):
    m = Model('desk', 5, 2, turn); m.put('rack', .25, .04, 4.75, .25, lambda a, b, c, d: T.key_rack(a, b, c, d, turn)); m.rect['rack'] = m.area(.2, 0, 4.8, .25)
    m.put('counter', .1, 1.15, 4.9, 1.95, lambda a, b, c, d: T.counter(a, b, c, d, 34, turn, m.place)); m.save()


def kitchen_model(turn):
    m = Model('kitchen', 6, 4, turn); m.put('flat', 0, 0, 6, 4, T.kitchen_floor)
    m.put('stove', .05, .05, 5.95, 1.05, lambda a, b, c, d: T.stove(a, b, c, d, 32, turn, m.place)); m.put('counter', .05, 3.05, 5.95, 3.9, lambda a, b, c, d: T.serving(a, b, c, d, 30, turn, m.place)); m.save()


def dining_model(turn):
    m = Model('dining', 6, 6, turn); m.put('flat', 0, 0, 6, 6, lambda a, b, c, d: T.platform(a, b, c, d, 10, 5), key=-99)
    for i, u in enumerate((1.6, 4.3)):
        for j, v in enumerate((.75, 2.45, 3.65, 5.35)):
            m.dot('flat', u, v, lambda x, z, c=(T.INDIGO, T.CRIMSON)[(i + j) % 2]: T.cushion(x, z, 10, c))
    for k, v in enumerate((1.2, 4.1)):
        meal = [((1.6, .2), 'noodle'), ((1.6, .6), 'rice'), ((2.25, .22), 'cup'), ((3, .42), 'pot'), ((3.65, .58), 'cup'), ((4.3, .2), 'fish'), ((4.3, .6), 'spicy')]
        m.put(f'table{k}', .7, v, 5.3, v + .8, lambda a, b, c, d, v=v: T.dining_table(a, b, c, d, 10, 24, [(*m.place(q[0], v + q[1]), w) for q, w in meal]))
    m.save()


for t in range(4):
    room_model(t); room_model(t, 'room2', 'camellia'); tub_model(t); desk_model(t); kitchen_model(t); dining_model(t)


# ---------- ground by plots, edges of the house, the mountain ----------
def lay(fn, up=20, down=420):
    L = fine.Layer(BX, BZ, 420, up, 420, down); fn(L); L.stamp()


for s in range(3):
    cut(f'snow-{s}', lambda: T.snowfield(BX, BZ, s))
# The floor and the snow are two pixels wider all round, so no seam shows between plots when the map is made smaller.
cut('floor', lambda: lay(lambda L: L.ground(np.pad(fine.floor_boards(384, 384, 1), 2, mode='wrap'), BX - 2 / 32, BZ - 2 / 32, 0, fine.FLOOR))); cut('road', lambda: T.road(BX, BZ))
for i in range(8):
    cut(f'slate-{i}', lambda: lay(lambda L: L.ground(fine.slate_tile(i), BX, BZ, 0, fine.STONE)))


def far_wall(name, side, picture, top, cap=True):
    """Twelve tiles of wall on the far edge x = 0 ('x') or z = 0 ('z') of a plot."""
    def f():
        lay(lambda L: fine.lay_rgb(L, picture, *((L.side, BX, BZ + PLOT, top) if side == 'x' else (L.front, BX, BZ, top))), 260)
        if cap:
            T.wall_top(side, BX, BZ, PLOT, top)
    cut(name, f); strips(name, (0, 0, .01, PLOT) if side == 'x' else (0, 0, PLOT, .01))


far_wall('wall-x', 'x', fine.house_wall(384, WALL, 3, .55), WALL); far_wall('wall-z', 'z', fine.house_wall(384, WALL, 8), WALL); far_wall('cliff', 'z', fine.cliff_face(384, HILL, 4), HILL, cap=False)
for side in 'xz':
    cut(f'stub-{side}', lambda: T.low_wall(side, BX, BZ, PLOT)); strips(f'stub-{side}', (0, 0, .01, PLOT) if side == 'x' else (0, 0, PLOT, .01))
cut('gate', lambda: T.gate(BX, BZ)); strips('gate', (-.9, 0, 4.9, .4))

# ---------- the spring and its channels ----------
cut('spring', lambda: T.spring(BX, BZ, BX + 5, BZ + 4)); strips('spring', (0, 0, 5, 4))
for mask in range(16):                                                                     # bits: 1 to +x, 2 to +z, 4 to -z, 8 to -x
    cut(f'wet-{mask}', lambda: fine.channel(BX, BZ, mask, True)); cut(f'dry-{mask}', lambda: fine.channel(BX, BZ, mask, False))
cut('bridge-x', lambda: T.footbridge(BX - .12, BZ + .04, BX + 1.12, BZ + .96, 'x')); cut('bridge-z', lambda: T.footbridge(BX + .04, BZ - .12, BX + .96, BZ + 1.12, 'z'))     # crossed along x, along z
cut('falls', lambda: T.falls(BX, BZ, HILL)); strips('falls', (0, 0, 1, .02))

# ---------- trees and small things ----------
for i in range(5):
    cut(f'pine-{i}', lambda: T.pine(BX, BZ, 1.02 + .13 * i, i * 7 + 3, .32 + .04 * i))
for i in range(3):
    cut(f'bare-{i}', lambda: T.bare_tree(BX, BZ, 1.15 + .16 * i, i * 5 + 2, i == 2))
for i in range(2):
    cut(f'bamboo-{i}', lambda: T.bamboo(BX, BZ, 1.1 + .25 * i, i + 4)); cut(f'rock-{i}', lambda: T.rock(BX, BZ, 78 - 18 * i, 52 - 14 * i, i * 2 + 3))
cut('stone-lantern', lambda: T.stone_lantern(BX, BZ)); cut('lantern', lambda: fine.floor_lamp(BX, BZ)); cut('plant', lambda: T.house_plant(BX, BZ)); cut('snowman', lambda: T.snowman(BX, BZ)); cut('sign', lambda: T.private_sign(BX, BZ))

# ---------- people without drawings yet ----------
BODY = ART + 'garden-body-head85-v1/'; TMP = os.environ.get('TEMP', '.') + '/seolhwacheon-'
LOOKS = {'guest0': ('bun', 0), 'guest1': ('tail', 1), 'guest2': ('bob', 2), 'guest3': ('long', 0)}
for who, (style, tone) in LOOKS.items():
    for side in ('se', 'ne'):
        for pose in ('idle', 'walk', 'sit'):
            sheet = Image.open(BODY + f'{pose}-{side}.png').convert('RGBA'); n = sheet.width // 96
            for k in range(n):
                f = f'{TMP}cut-{side}.png'; sheet.crop((k * 96, 0, k * 96 + 96, 96)).save(f); im = stand_in_body(f, style, tone); frames[f'{who}-{pose}-{side}' + (f'-{k}' if n > 1 else '')] = (im, -48, -89 if pose == 'sit' else -91)
for side in ('se', 'ne'):
    os.remove(f'{TMP}cut-{side}.png')

# The two who run the inn and two guests: their approved standing drawings and walks, copied as they are.
# Ludmilla and Mica work here, so they need no seat, no bath and no bed.
for who, name in (('ludmilla', 'ludmilla-winter-owner'), ('mica', 'mica-snow-buddy'), ('blanc', 'blanc-baekmyo'), ('noir', 'noir-heukmyo')):
    for side in ('se', 'ne'):
        shutil.copyfile(f'{ART}{name}-idle-96-v1/idle-{side}.png', f'{OUT}{who}-idle-{side}.png')
        shutil.copyfile(f'{ART}{name}-walk-simple-96-v1/walk-{side}.png', f'{OUT}{who}-walk-{side}.png')
# Rapunzel has no walk yet. The others who come as guests are taken from the park's folder by art.ts.
for side in ('se', 'ne'):
    shutil.copyfile(f'{ART}rapunzel-sanctuary-idle-96-v1/idle-{side}.png', f'{OUT}rapunzel-idle-{side}.png')

# Heads only, for the water and the futon: the head layers of the approved drawings (row 76 is the neck).
for who, layer, idle in (('neon', 'neon-vision-eye-idle-96-v1', SPR + 'neon/v1'), ('scarlet', 'scarlet2-base-v2', SPR + 'scarlet2/approved-v6'), ('snow', 'snow-white-idle-96-v2', SPR + 'snow-white/v3'),
                         ('blanc', 'blanc-baekmyo-idle-96-v1', ART + 'blanc-baekmyo-idle-96-v1'), ('noir', 'noir-heukmyo-idle-96-v1', ART + 'noir-heukmyo-idle-96-v1'),
                         ('rapi', 'rapi-redhood-idle-96-v3', SPR + 'rapi/v1'), ('anis', 'anis-star-idle-96-v1', SPR + 'anis/v1'), ('rapunzel', 'rapunzel-sanctuary-idle-96-v1', ART + 'rapunzel-sanctuary-idle-96-v1')):
    mask = Image.open(ART + layer + '/head-se.png').convert('RGBA').getchannel('A'); im = Image.new('RGBA', (128, 128)); im.paste(Image.open(idle + '/idle-se.png').convert('RGBA'), (0, 0), mask); frames[f'{who}-head'] = (im.crop((0, 0, 128, 80)), -64, -76)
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
    yy, xx = np.mgrid[0:48, 0:48]; r = np.min([np.hypot(xx - x, (yy - y) * 1.15) / q for x, y, q in ((24, 26, 15), (14, 29, 9), (34, 28, 10), (19, 17, 10), (30, 15, 9), (25, 8, 6))], 0); a = np.zeros((48, 48, 4), np.uint8); a[..., :3] = (246, 250, 255); a[..., 3] = np.where(r < .5, 150, np.where(r < .78, 96, np.where(r < 1, 44, 0))); im.paste(Image.fromarray(a), (0, 0))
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

# ---------- what shines at night ----------
def lit(name, *colours):
    """The same picture with nothing but its bright pixels; the game lays it over the darkened one."""
    im, *rest = frames[name]; a = np.asarray(im).copy(); on = np.zeros(a.shape[:2], bool)
    for c in colours:
        on |= (a[..., :3] == c[:3]).all(2)
    a[~on] = 0; frames['lit-' + name] = (Image.fromarray(a), *rest)
    if name in pieces:
        pieces['lit-' + name] = pieces[name]


PAPER = fine.PAPER[1:7]
for n in ('wall-x', 'wall-z', 'lantern', 'stone-lantern'):
    lit(n, *PAPER)
lit('gate', *T.CRIMSON[2:], np.array(rgb('#fff6da')))
for t in range(4):
    lit(f'kitchen-{t}-stove', *T.EMBER[1:])
    for n in ('room', 'room2'):
        lit(f'{n}-{t}-flat', *PAPER)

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
