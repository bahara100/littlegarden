"""The inn of the mockup: stage 3 on a snowy evening. Positions follow GAME_PLAN.md (map, water rule, first release)."""
import math
import numpy as np
from PIL import Image, ImageDraw
import iso
from iso import P, bamboo, bare, box, blob, faceX, faceZ, ground, img, line, paint, pick, pine, rgb, rnd, sprite, stand_in_body, OX, OY, U

ROOT = '../../../'
SPR, ART = ROOT + 'apps/client/public/sprites/', ROOT + 'docs/art/pixel/'
HX0, HX1, HZ1 = 12, 24, 44                              # the entrance hall, a plot in front of the main building
X0, X1, Z0, Z1, WALL, HILL, PEAK = 0, 36, 8, 32, 112, 72, 150   # stage 3 main building (6 plots of 12x12), wall height, two steps of the mountain side
OUTER = {}                                              # rock boxes of each bath, for its outline on the screen
todo = []                                               # (depth, draw) pairs, drawn far to near


def add(depth, fn):
    todo.append((depth, fn))


# ---------- surfaces ----------
def snow(x, z):
    n = rnd(np.floor(x * 8), np.floor(z * 8)); w = np.sin(x * .9 + np.sin(z * .7) * 1.4) + np.sin(z * .8 + x * .3)
    d = np.sin((x + z) * 4 + np.sin((x - z) * .8) * 2 + rnd(np.floor((x - z) / 1.6)) * 6)           # soft drift lines
    tone = np.where(n > .99, 3, np.where(n < .012, 0, np.where((d > .985) & (rnd(np.floor((x - z) * 1.2), np.floor(x + z)) > .62), 0, np.where(w > .75, 2, 1))))
    return pick(['#d3dfef', '#e6eef8', '#edf3fb', '#ffffff'], tone)


def planks(x, z):
    row = np.floor(z * 4); f = z * 4 - row; off = rnd(row) * 3; col = np.floor((x + off) / 2.5); e = (x + off) / 2.5 - col
    tone = np.floor(rnd(row, col) * 3); grain = rnd(np.floor(x * 5), np.floor(z * 16), 4) > .86
    return pick(['#7d4f35', '#9a6642', '#ab744b', '#b98256', '#c8936a'], np.where((f < .13) | (e < .012), 0, np.where(grain, tone, tone + 1)))


def tatami(x, z):
    fx, fz = x / 1.5 % 1, z % 1; edge = (fz < .07) | (fx < .04)
    weave = (np.floor(z * 16) + np.floor(x * 2)) % 2
    return np.where(edge[:, None], pick(['#4f6a4a'], x * 0), pick(['#b9bd84', '#c3c78e', '#ccd09a'], weave + (rnd(np.floor(x / 1.5), np.floor(z)) > .5)))


def slate(x, z):
    row = np.floor(z * 2); sh = x * 2 + (row % 2) * .5; col = np.floor(sh); e = (z * 2 - row < .12) | (sh - col < .08)
    return pick(['#4a5468', '#68748b', '#76839a', '#8593a9'], np.where(e, 0, 1 + np.floor(rnd(row, col) * 3)))


def stones(x, z):
    row = np.floor(z * 1.5); sh = x * 1.5 + (row % 2) * .5; col = np.floor(sh); fx, fz = sh - col - .5, z * 1.5 - row - .5
    r = np.abs(fx) ** 2.6 + np.abs(fz) ** 2.6; base = snow(x, z)
    s = pick(['#7c879d', '#929db2', '#a5b0c4'], np.floor(rnd(row, col) * 3)); rim = pick(['#aebbd3'], x * 0)
    return np.where((r < .075)[:, None], s, np.where((r < .115)[:, None], rim, base))


def water(a, b, c, d):
    def f(x, z):
        px, py = (x - z) * U, (x + z) * U / 2; row = np.floor(py / 4); off = rnd(row, 7) * 60; cell = np.floor((px + off) / 22); e = (px + off) / 22 - cell
        w = np.sin(px * .045 + np.sin(py * .07) * 1.5) + np.sin(py * .11 - px * .02); dash = (np.abs(e - .5) < .16 + .26 * rnd(cell, row, 2)) & (py % 4 < 1.2)
        r = rnd(cell, row); return pick([a, b, c, d], np.where(dash & (r > .9), 3, np.where(dash & (r > .68), 2, np.where(w < -.55, 0, 1))))
    return f


def wood_wall(u, h):
    row = np.floor(h / 7); return pick(['#5a3826', '#74492f', '#835538', '#8f6041'], np.where(h % 7 < 1, 0, 1 + np.floor(rnd(row, np.floor(u * 1.5)) * 3)))


def inn_wall(u, h):
    """Plaster panels, dark posts, and glowing paper windows with a lattice."""
    f = u % 3; post = (f < .14) | (f > 2.93); beam = (h > WALL - 9) | (h < 14) | ((h > 82) & (h < 88))
    win = (f > .5) & (f < 2.5) & (h > 30) & (h < 76) & (np.floor(u / 3) % 2 == 1); lat = win & (((f - .5) % .4 < .04) | ((h - 30) % 11.5 < 1.3) | (f > 2.46) | (h > 74.6))
    plaster = pick(['#d9c6a6', '#e5d4b5', '#ecdec3'], np.where(h < 18, 0, 1 + (rnd(np.floor(u * 8), np.floor(h / 3)) > .72)))
    wood = pick(['#4b2f25', '#613e2e', '#744d38'], 1 + (h % 5 < 1) * -1 + (rnd(np.floor(u * 20), np.floor(h / 6)) > .8))
    paper = pick(['#ffe7ae', '#fff1c9'], rnd(np.floor(u * 2.5), np.floor(h / 11.5)) > .5)
    return np.where((post | beam)[:, None], wood, np.where(lat[:, None], wood, np.where(win[:, None], paper, plaster)))


def cliff(u, h):
    """Natural rock: the nearest of some scattered points gives each chunk its tone."""
    gx, gy = np.floor(u * 1.7), np.floor(h / 17); best, sec, tone = np.full(np.shape(u), 9.), np.full(np.shape(u), 9.), np.zeros(np.shape(u))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            cx, cy = gx + i, gy + j; d = np.hypot(u * 1.7 - cx - rnd(cx, cy, 1), (h / 17 - cy - rnd(cx, cy, 2)) * .8); near = d < best
            sec = np.where(near, best, np.minimum(sec, d)); tone = np.where(near, rnd(cx, cy, 3), tone); best = np.where(near, d, best)
    c = pick(['#424c66', '#59657f', '#68758f', '#7987a1'], np.where(sec - best < .07, 0, 1 + np.floor(tone * 3)))
    sn = h % 78 > 72 - 6 - 9 * rnd(np.floor(u * 5)) * (np.sin(u * 5) > -.4)
    return np.where(sn[:, None], rgb('#eef4fb'), c)


# ---------- things ----------
def glow(x, z, h, r, k=1.):
    GLOW.append((*P(x, z, h), r, k))


GLOW, STEAM, TAGS = [], [], []


def lantern(x, z, h=0, post=34):
    """Standing paper lantern."""
    sx, sy = P(x, z, h); d = ImageDraw.Draw(img)
    if post:
        d.rectangle([sx - 5, sy - 3, sx + 4, sy], fill='#3b2823'); d.rectangle([sx - 1, sy - post, sx, sy - 3], fill='#4f342b')
    t = sy - post; d.rectangle([sx - 7, t - 20, sx + 6, t], fill='#4b2f25'); d.rectangle([sx - 6, t - 18, sx + 5, t - 2], fill='#ffd57e')
    d.rectangle([sx - 6, t - 18, sx - 2, t - 2], fill='#ffe9ae'); d.line([sx - 6, t - 10, sx + 5, t - 10], fill='#c98a4a'); d.line([sx, t - 18, sx, t - 2], fill='#c98a4a')
    d.rectangle([sx - 8, t - 22, sx + 7, t - 20], fill='#6b4534'); GLOW.append((sx, t - 8, 86, .85))


def stone_lantern(x, z):
    sx, sy = P(x, z); d = ImageDraw.Draw(img); g, gl, gd = '#8792a8', '#a9b4c8', '#5b667e'
    d.rectangle([sx - 10, sy - 6, sx + 9, sy], fill=gd); d.rectangle([sx - 10, sy - 6, sx + 9, sy - 4], fill=gl)
    d.rectangle([sx - 4, sy - 26, sx + 3, sy - 6], fill=g); d.rectangle([sx - 4, sy - 26, sx - 3, sy - 6], fill=gl)
    d.rectangle([sx - 9, sy - 31, sx + 8, sy - 26], fill=g); d.rectangle([sx - 7, sy - 44, sx + 6, sy - 31], fill=gd); d.rectangle([sx - 4, sy - 42, sx + 3, sy - 33], fill='#ffd885')
    d.polygon([(sx - 15, sy - 44), (sx + 14, sy - 44), (sx + 5, sy - 54), (sx - 6, sy - 54)], fill=g); d.polygon([(sx - 15, sy - 46), (sx + 14, sy - 46), (sx + 6, sy - 57), (sx - 7, sy - 57)], fill='#f3f7fd'); d.line([sx - 15, sy - 45, sx + 14, sy - 45], fill='#b9c8e0')
    GLOW.append((sx, sy - 38, 70, .75))


def ring(x0, z0, x1, z1, r, wob=0., seed=0, gap=.5):
    """Points round a rounded rectangle in tile space; wob makes the shore uneven."""
    pts = []
    for cx, cz, a0 in ((x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)):
        pts += [(cx + r * math.cos(math.radians(a0 + k * 10)), cz + r * math.sin(math.radians(a0 + k * 10))) for k in range(10)]
    out = []
    for (a, b), (c, e) in zip(pts, pts[1:] + pts[:1]):
        n = max(1, int(math.hypot(c - a, e - b) / gap)); out += [(a + (c - a) * k / n, b + (e - b) * k / n) for k in range(n)]
    mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
    return [(x + (x - mx) * wob * math.sin(i * .55 + seed), z + (z - mz) * wob * math.sin(i * .41 + seed * 2)) for i, (x, z) in enumerate(out)]


def at_level(fn, h):
    return lambda px, py: fn(((px + .5 - OX) / U + (py + .5 + h - OY) / (U / 2)) / 2, ((py + .5 + h - OY) / (U / 2) - (px + .5 - OX) / U) / 2)


def rock_bath(x0, z0, x1, z1, cols, rocks, seed=0, r=2., snowy=.0, size=1., gap=.62):
    """Natural rock pool: shadowed far bank, a shallow sitting ledge, uneven rocks that overlap bathers correctly."""
    shore, mx, mz = ring(x0, z0, x1, z1, r, .02, seed), (x0 + x1) / 2, (z0 + z1) / 2
    scaled = lambda k: [P(mx + (x - mx) * k, mz + (z - mz) * k) for x, z in shore]
    def base():
        q = scaled(.8); paint(scaled(1.), '#39435a'); paint(scaled(.97), at_level(water(cols[1], cols[2], cols[2], cols[3]), 0)); paint(q, at_level(water(*cols), 0))
        for i in range(0, len(shore), 3):                                                              # light catching the sitting ledge
            if rnd(i, seed) > .45:
                line(q[i], q[(i + 2) % len(q)], cols[3])
    add(x0 + z0 + .2, base); last = None; k = 0
    for i, (x, z) in enumerate(ring(x0, z0, x1, z1, r, .02, seed, .12)):
        if last and math.hypot(x - last[0], z - last[1]) < gap * (.8 + .5 * float(rnd(i, seed))):
            continue
        last = (x, z); k += 1; w = int((44 + 30 * float(rnd(k, seed, 3))) * size)
        hh = int(w * (.56 + .2 * float(rnd(k, seed, 4)))); sx, sy = P(x, z)[0], P(x, z)[1] + int(w * .2); OUTER.setdefault(seed, []).append((sx - w // 2, sy - hh, sx + w // 2, sy))
        add(x + z, lambda sx=sx, sy=sy, w=w, hh=hh, k=k: blob(sx, sy, w, hh, rocks, k + seed * 10, snowy))
        if rnd(k, seed, 6) > .62:
            a, b = x + (x - (x0 + x1) / 2) * .13, z + (z - (z0 + z1) / 2) * .13; add(a + b, lambda a=a, b=b, k=k: blob(*P(a, b), 26, 18, rocks, k + 90, snowy))


def tub(x0, z0, x1, z1, cols, h=26, rim=.42):
    """Big cypress tub: thick rim, staves, bamboo hoops, a step in front."""
    stave = lambda u, v: pick(['#5f3b26', '#93603c', '#a8734a', '#b98256'], np.where((v > 7) & (v < 10) | (v > 18) & (v < 21), 3, np.where(u * 3 % 1 < .08, 0, 1 + (rnd(np.floor(u * 3)) > .5))))
    dark = lambda u, v: pick(['#4f3020', '#78492f', '#8b5a39', '#a67a4a'], np.where((v > 7) & (v < 10) | (v > 18) & (v < 21), 3, np.where(u * 3 % 1 < .08, 0, 1 + (rnd(np.floor(u * 3)) > .5))))
    def f():
        box(x0, z0, x1, z1, 0, h, planks, stave, dark, '#3b241b', '#e0b487'); a, b, c, d = x0 + rim, z0 + rim, x1 - rim, z1 - rim
        ground(a, b, c, d, '#33424f', h); faceZ(a, c, b, h - 10, h, '#6f462d'); faceX(b, d, a, h - 10, h, '#5f3b26')
        paint([P(a, b, h - 7), P(c, b, h - 7), P(c, d, h), P(a, d, h)], at_level(water(*cols), h - 7))
        for p, q in (((a, d), (c, d)), ((c, d), (c, b)), ((a, b), (c, b)), ((a, b), (a, d))):
            line(P(*p, h), P(*q, h), '#4a2d20')
        ground(a + .25, b + .3, c - .3, b + .85, water(*[cols[1], cols[2], cols[2], cols[3]]), h - 7)   # sitting step under water
    add((x0 + z0 + x1 + z1) / 2 - 1.6, f)
    add(x0 + z1 + 1.9, lambda: box(x0 + 1, z1 + .05, x0 + 2.8, z1 + .75, 0, 11, planks, '#93603c', '#78492f', '#3b241b', '#e0b487'))


def spout(x, z, h=34, d=1):
    """Wooden spout pouring channel water into a bath on its left side."""
    box(x - .9, z - .18, x + .6, z + .18, h - 6, h, '#a8734a', '#7f5136', '#6b432c', '#3b241b', '#d6a479'); box(x - .05, z - .1, x + .15, z + .1, 0, h - 6, '#744d38', '#5a3826', '#4b2f25')
    s = P(x - .95, z, h - 4); q = P(x - 1.1, z, 2); dr = ImageDraw.Draw(img)
    for i in range(-3, 4):
        dr.line([s[0] + i, s[1], q[0] + i + 2, q[1]], fill=['#8fdde0', '#d9fbf8', '#ffffff', '#b8eeee'][(i + 3) % 4])
    dr.ellipse([q[0] - 12, q[1] - 5, q[0] + 13, q[1] + 5], outline='#eafdff'); STEAM.append((q[0], q[1] - 6, 22, .8))


def bucket(x, z, k=1, h=0):
    s = P(x, z, h); d = ImageDraw.Draw(img)
    for i in range(k):
        y = s[1] - i * 11; d.polygon([(s[0] - 10, y - 13), (s[0] + 9, y - 13), (s[0] + 7, y), (s[0] - 8, y)], fill='#b98256'); d.ellipse([s[0] - 10, y - 17, s[0] + 9, y - 9], fill='#e0b487', outline='#5f3b26'); d.ellipse([s[0] - 7, y - 15, s[0] + 6, y - 11], fill='#7f5136'); d.line([s[0] - 9, y - 6, s[0] + 8, y - 6], fill='#5f3b26')


def screen(x, z, n, axis='x', h=58):
    """Bamboo screen that gives a bath some privacy."""
    f = lambda u, v: pick(['#5f6f3f', '#9db06a', '#b6c681', '#cbd89a'], np.where((v > h - 5) | (np.abs(v - h * .45) < 2), 0, np.where(u * 6 % 1 < .14, 0, 1 + np.floor(rnd(np.floor(u * 6)) * 3))))
    (faceZ(x, x + n, z, 0, h, f), line(P(x, z, h + 1), P(x + n, z, h + 1), '#e3ecb8', 2)) if axis == 'x' else (faceX(z, z + n, x, 0, h, f), line(P(x, z, h + 1), P(x, z + n, h + 1), '#e3ecb8', 2))


HOT, WARM, MILD = ('#2f8f9a', '#46aeb2', '#6cc7c2', '#d8fbef'), ('#3490a8', '#4aabc0', '#72c3d0', '#dcf8fb'), ('#5aa79c', '#79c1ae', '#9ed6c0', '#f0fff0')
BASALT, GREYROCK, PALEROCK = ['#8a7f8f', '#6b6075', '#4d455c', '#352f45'], ['#9aa6bd', '#7b88a2', '#5f6c86', '#454f69'], ['#d8d9d3', '#b5bab9', '#8d979d', '#667079']


def channel(x, z, n, h=0, along='z'):
    a, b = (.2, 0) if along == 'z' else (0, .2)
    box(x, z, x + 1, z + 1, h, h + 6, lambda u, v: pick(['#7a8599', '#8f9aaf'], rnd(np.floor(u * 3), np.floor(v * 3)) > .5), '#566178', '#4a546b', None)
    ground(x + a, z + b, x + 1 - a, z + 1 - b, '#2c5f70', h + 6); ground(x + a, z + b, x + 1 - a, z + 1 - b, water('#3c9db0', '#52b5c2', '#7fd0d4', '#e2fbfa'), h + 5)
    for s in (0, 1):
        line(*((P(x + s, z, h + 6), P(x + s, z + 1, h + 6)) if along == 'z' else (P(x, z + s, h + 6), P(x + 1, z + s, h + 6))), '#39435a')
    if n:
        TAGS.append((P(x + .5, z + .5, h + 7), n, 0))


def roofed(x, z, n, h=0, along='z', end=False):
    """Covered channel: the water stays visible under a snowy roof on posts."""
    channel(x, z, 0, h, along); d = ImageDraw.Draw(img); t = h + 34
    for u, v in (((.04, .5), (.96, .5)) if along == 'z' else ((.5, .04), (.5, .96))):
        a = P(x + u, z + v, h + 4); d.rectangle([a[0] - 2, a[1] - 24, a[0] + 1, a[1]], fill='#4b2f25'); d.line([a[0] - 2, a[1] - 24, a[0] - 2, a[1]], fill='#7a513c')
    if along == 'z':
        near, far, gab = [P(x + .5, z, t + 12), P(x + 1.25, z, t - 8), P(x + 1.25, z + 1, t - 8), P(x + .5, z + 1, t + 12)], [P(x - .25, z, t - 4), P(x + .5, z, t + 12), P(x + .5, z + 1, t + 12), P(x - .25, z + 1, t - 4)], [P(x - .25, z + 1, t - 4), P(x + .5, z + 1, t + 12), P(x + 1.25, z + 1, t - 8)]
        e = (P(x + 1.25, z, t - 8), P(x + 1.25, z + 1, t - 8))
    else:
        near, far, gab = [P(x, z + 1.25, t - 8), P(x, z + .5, t + 12), P(x + 1, z + .5, t + 12), P(x + 1, z + 1.25, t - 8)], [P(x, z - .25, t - 4), P(x + 1, z - .25, t - 4), P(x + 1, z + .5, t + 12), P(x, z + .5, t + 12)], [P(x + 1, z - .25, t - 4), P(x + 1, z + .5, t + 12), P(x + 1, z + 1.25, t - 8)]
        e = (P(x, z + 1.25, t - 8), P(x + 1, z + 1.25, t - 8))
    tile = lambda px, py: pick(['#333d59', '#4c587a', '#66749a'], np.where((px + (2 if along == 'z' else -2) * py) % 9 < 2, 0, 1 + (py % 5 < 1)))
    paint(far, '#b9cae3'); paint(near, tile); lo, hi = (near[1], near[2]), (near[0], near[3])
    if along != 'z':
        lo, hi = (near[0], near[3]), (near[1], near[2])
    q = [(hi[i][0] + (lo[i][0] - hi[i][0]) * k, hi[i][1] + (lo[i][1] - hi[i][1]) * k) for i, k in ((0, 0), (1, 0), (1, .62), (0, .62))]; m = ((q[2][0] + q[3][0]) / 2, (q[2][1] + q[3][1]) / 2 + 3); paint([q[0], q[1], q[2], m, q[3]], '#ffffff'); line(q[0], q[1], '#8fa3c6', 2)
    if end:
        paint(gab, '#6d4533'); line(gab[0], gab[1], '#3b241b', 2); line(gab[1], gab[2], '#3b241b', 2)
    line((e[0][0], e[0][1] + 2), (e[1][0], e[1][1] + 2), '#4d5a79', 3); line(*e, '#b6c5de', 2)
    if n:
        TAGS.append((P(x + .5, z + .5, t + 12), n, 0))


def futon(x, z, c1, c2):
    box(x, z, x + 1.5, z + 2.8, 10, 15, '#f5efe2', '#d9cfbd', '#c9bfae', '#8b7a6c')
    box(x + .25, z + .12, x + 1.25, z + .66, 15, 21, '#ffffff', '#dfe4ee', '#ccd3e0', '#8b90a8')
    box(x - .04, z + .95, x + 1.54, z + 2.86, 15, 21, lambda u, v: pick([c1, c2], (np.floor(u * 3) + np.floor(v * 3)) % 2), c1, c1, '#59405a', c2)


def vase(x, z, h, c='#4f6fa5', bloom='#e58aa8'):
    s = P(x, z, h); d = ImageDraw.Draw(img); d.rectangle([s[0] - 5, s[1] - 13, s[0] + 4, s[1]], fill=c); d.rectangle([s[0] - 3, s[1] - 16, s[0] + 2, s[1] - 13], fill=c); d.line([s[0] - 5, s[1] - 12, s[0] - 5, s[1]], fill='#9fb9e0')
    for a, b in ((-7, -24), (-2, -31), (5, -27), (8, -20)):
        d.line([s[0], s[1] - 15, s[0] + a, s[1] + b], fill='#5f4032'); d.rectangle([s[0] + a - 2, s[1] + b - 2, s[0] + a + 2, s[1] + b + 1], fill=bloom)


def lamp(x, z, h):
    s = P(x, z, h); d = ImageDraw.Draw(img); d.rectangle([s[0] - 6, s[1] - 17, s[0] + 5, s[1]], fill='#6b4534'); d.rectangle([s[0] - 5, s[1] - 15, s[0] + 4, s[1] - 2], fill='#ffdf95'); d.line([s[0], s[1] - 15, s[0], s[1] - 2], fill='#d79b52'); GLOW.append((s[0], s[1] - 8, 100, .75))


def room(x, z, mark, a, b):
    """5x5 guest room for two, sized to the characters."""
    box(x, z, x + 5, z + 5, 0, 10, tatami, '#8b5d3d', '#75492f', '#4b2f25')
    box(x + .15, z + .12, x + 1.1, z + .75, 10, 40, '#8f6041', '#6d4533', wood_wall, '#38231d', '#b98256'); vase(x + .65, z + .45, 40, bloom={'snow': '#eaf3ff', 'camellia': '#d8434f', 'plum': '#f2a3b5'}[mark])
    faceZ(x + 1.5, x + 2.3, z, 34, 84, '#f3e3c0'); line(P(x + 1.45, z, 85), P(x + 2.35, z, 85), '#4b2f25', 3); line(P(x + 1.45, z, 33), P(x + 2.35, z, 33), '#4b2f25', 3); s = P(x + 1.9, z, 68); emblem(s[0] - 8, s[1] - 2, mark)
    futon(x + 1.35, z + .9, a, b); futon(x + 3.2, z + .9, a, b)
    box(x + 2.5, z + .15, x + 3.1, z + .7, 10, 24, '#a8714a', '#7f5136', '#6b432c'); lamp(x + 2.8, z + .42, 24)


def partition(x, z, n=5):
    """Paper screen between rooms, cut low so the room stays visible."""
    faceX(z, z + n, x, 10, 46, lambda u, h: np.where((((u * 1.5) % 1 < .06) | (h > 42) | ((h - 10) % 11 < 1.2))[:, None], rgb('#613e2e'), rgb('#f3e3c0')))
    line(P(x, z, 47), P(x, z + n, 47), '#8b5d3d', 3)


def door(x, z, mark):
    """Front edge of a room: low sill, an open doorway and the picture that matches the key."""
    for a, b in ((x, x + 1.7), (x + 3.2, x + 5)):
        faceZ(a, b, z, 0, 40, lambda u, h: np.where((((u * 2) % 1 < .07) | (h > 36) | ((h - 10) % 9 < 1.2) | (h < 10))[:, None], rgb('#6b4531'), rgb('#f6e8c8')))
        line(P(a, z, 41), P(b, z, 41), '#966747', 3)
    d = ImageDraw.Draw(img)
    for a in (x + 1.7, x + 3.2):
        s = P(a, z); d.rectangle([s[0] - 3, s[1] - 58, s[0] + 2, s[1]], fill='#4b2f25'); d.line([s[0] - 3, s[1] - 58, s[0] - 3, s[1]], fill='#7a513c')
    s = P(x + 3.2, z, 82); d.rectangle([s[0] - 15, s[1] - 1, s[0] + 14, s[1] + 28], fill='#4b2f25'); d.rectangle([s[0] - 13, s[1] + 1, s[0] + 12, s[1] + 26], fill='#f2dfb8'); emblem(s[0] - 8, s[1] + 6, mark)


EMBLEM = {
 'snow': ('#5b8fc9', ['.......#........', '.......#........', '..#....#....#...', '...#.#.#.#.#....', '....##.#.##.....', '...####.####....', '......#.#.......', '########.#######', '......#.#.......', '...####.####....', '....##.#.##.....', '...#.#.#.#.#....', '..#....#....#...', '.......#........', '.......#........']),
 'camellia': ('#c8414b', ['................', '.....####.......', '....######.###..', '..###.##.#####..', '.#####oo######..', '.####oooo####...', '.###oooooo####..', '..###oooo#####..', '.#####oo######..', '.######.######..', '..####...####...', '.......g........', '....ggg.ggg.....', '...gggg.gggg....', '....gg...gg.....']),
 'plum': ('#e58aa8', ['................', '......####......', '.....######.....', '.###.######.###.', '######.##.######', '######.oo.######', '.#####oooo#####.', '...##.oooo.##...', '..####.oo.####..', '.######..######.', '.######..######.', '..####....####..', '................', '................', '................'])}


def emblem(x, y, name, size=1):
    c, rows = EMBLEM[name]; d = ImageDraw.Draw(iso.img)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != '.':
                d.rectangle([x + i * size, y + j * size, x + i * size + size - 1, y + j * size + size - 1], fill={'#': c, 'o': '#f0c04f', 'g': '#4f8a5a'}[ch])


def table(x, z, w, d, h0=10, h=12, c='#9a6642'):
    box(x, z, x + w, z + d, h0 + h - 4, h0 + h, planks, '#74492f', '#5f3a27', '#3b241b', '#cf9b70')


def bowl(x, z, h, food='#f2e3c3', c='#b8443f'):
    s = P(x, z, h); d = ImageDraw.Draw(img); d.ellipse([s[0] - 7, s[1] - 6, s[0] + 6, s[1] + 1], fill=c); d.ellipse([s[0] - 6, s[1] - 7, s[0] + 5, s[1] - 2], fill=food); d.rectangle([s[0] - 3, s[1] - 1, s[0] + 2, s[1] + 2], fill=c)


def cushion(x, z, c, h=10):
    box(x, z, x + .7, z + .7, h, h + 4, c, c, c, '#4a2c3a')


def snowman(x, z, k=1., hat='#b8443f'):
    s = P(x, z); w = int(34 * k); blob(s[0], s[1] + 4, w, int(26 * k), ['#ffffff', '#eef4fc', '#d5e1f1', '#b6c7e0'], 1, edge='#8598ba'); y = s[1] + 4 - int(21 * k); blob(s[0], y, int(24 * k), int(22 * k), ['#ffffff', '#eef4fc', '#d5e1f1', '#b6c7e0'], 2, edge='#8598ba')
    d = ImageDraw.Draw(img); t = y - int(13 * k); d.rectangle([s[0] - 5, t, s[0] - 4, t + 1], fill='#2f2a3a'); d.rectangle([s[0] + 3, t, s[0] + 4, t + 1], fill='#2f2a3a'); d.rectangle([s[0] - 1, t + 3, s[0] + 4, t + 4], fill='#ea8a3c')
    d.rectangle([s[0] - int(9 * k), y - 4, s[0] + int(8 * k), y - 1], fill=hat)


def rabbit(x, z, flip=False):
    """Snow hare: our own small design."""
    art = ['....##....##..', '....#p#..#p#..', '....#p#..#p#..', '....#w#..#w#..', '...#wwwwwwww#.', '..#wwwwwwwwww#', '..#wwkwwwkwww#', '..#wwkwwwkwww#', '..#wrwwnwwrww#', '.#swwwwwwwwww#', '#sswwwwwwwwww#', '#swwwwwwwwwws#', '#sswwwwwwwwss#', '.#ssswwwwsss#.', '..###########.']
    pal = {'#': '#7f90b4', 'w': '#ffffff', 's': '#d3def0', 'p': '#f4b6c2', 'k': '#3a3448', 'r': '#f7c3cb', 'n': '#e58aa0'}; s = P(x, z); d = ImageDraw.Draw(img)
    for j, r in enumerate(art):
        for i, ch in enumerate(r[::-1] if flip else r):
            if ch != '.':
                d.rectangle([s[0] - 14 + i * 2, s[1] - 30 + j * 2, s[0] - 13 + i * 2, s[1] - 29 + j * 2], fill=pal[ch])
