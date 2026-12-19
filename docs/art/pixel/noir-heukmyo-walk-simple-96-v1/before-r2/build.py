"""Noir: Heukmyo simple walk V1, made from her approved standing picture only (noir-heukmyo-idle-96-v1/idle-{se,ne}.png).
Same four frames as garden-body-walk-simple-v1: step, stand, other step, stand. The stand frames are the standing
picture, untouched. In a step frame everything but the legs (head, sleeves, fan, skirt) moves down one row, and each leg
  - slides sideways row by row: nothing under the skirt, the full stride at the boot (SHEAR rows);
  - loses the rows listed in 'bend' when its foot is the one further up the picture (the knee bends): rows of plain
    stocking or skin, so the heart mark, the boots and their laces stay whole.
No leg is drawn anew. Writes walk-{se,ne,sw,nw}.png (4 x 128x128), test-*.png (left leg red, right blue), build.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
IDLE = OUT.parent / 'noir-heukmyo-idle-96-v1'
N = 128
rows = lambda a, b, x0, x1: {y: (x0, x1) for y in range(a, b + 1)}
# cells of each leg: row -> first and last column. 'right'/'left' are her own legs; the right one is nearer in both views
LEG = {
    'se': {'right': {93: (56, 60), 94: (55, 61), 95: (55, 61), 96: (55, 61), **rows(97, 99, 55, 62), 100: (55, 62), **rows(101, 104, 55, 65), **rows(105, 115, 55, 66)},
           'left': {97: (72, 75), 98: (71, 75), 99: (70, 75), 100: (68, 75), **rows(101, 115, 67, 75)}},
    'ne': {'right': {**rows(95, 96, 72, 76), **rows(97, 99, 71, 76), 100: (71, 75), **rows(101, 115, 65, 75)},
           'left': {98: (57, 61), 99: (57, 63), 100: (56, 64), **rows(101, 115, 55, 64)}},
}
SHEAR = {'se': {'right': (98, 106), 'left': (98, 106)}, 'ne': {'right': (99, 107), 'left': (98, 105)}}
BEND = {'se': {'right': (99, 102, 103), 'left': (98, 102, 103)}, 'ne': {'right': (98, 102, 103), 'left': (99, 101, 102)}}
# frame: shift of each boot in the picture, whether its knee bends
STEP = {
    'se': [{'left': (2, False), 'right': (-3, True)}, {'left': (-3, True), 'right': (2, False)}],
    'ne': [{'left': (3, True), 'right': (-2, False)}, {'left': (-3, False), 'right': (3, True)}],
}

SKIRT = {'se': (60, 73), 'ne': (62, 73)}                          # columns where a thigh meets the edge of the skirt

def part(a, cells):
    p = np.zeros_like(a)
    for y, (x0, x1) in cells.items(): p[y, x0:x1 + 1] = a[y, x0:x1 + 1]
    return p

def over(*layers):
    r = np.zeros((N, N, 4), np.uint8)
    for l in layers: r = np.where(l[..., 3:] > 0, l, r)
    return r

def move(leg, d, who, dx, bend):
    a, b = SHEAR[d][who]; keep = [y for y in sorted(LEG[d][who]) if not (bend and y in BEND[d][who])]
    out = np.zeros_like(leg); top = min(LEG[d][who]) + 1
    for i, y in enumerate(keep):
        s = int(round(dx * min(1, max(0, (y - a) / (b - a)))))
        if top + i < N: out[top + i] = np.roll(leg[y], s, axis=0)
    return out

def mend(pic, body, d):
    """Where a thigh slid away from the edge of the skirt, the empty dots between them take the thigh's colour."""
    n = 0
    for y in range(94, 103):
        for x in range(*SKIRT[d]):
            if pic[y, x, 3] or not (body[y, x - 1, 3] or body[y, x + 1, 3]): continue
            for side in (1, -1):
                if body[y, x + side, 3] and pic[y, x - side, 3] and not body[y, x - side, 3]: pic[y, x] = pic[y, x - side]; n += 1; break
    return n

def frames(d, idle):
    L = {w: part(idle, c) for w, c in LEG[d].items()}
    up = np.where((L['left'] + L['right'])[..., 3:] > 0, 0, idle)
    low = np.zeros_like(up); low[1:] = up[:-1]
    out, info = [], []
    for st in STEP[d]:
        pic = over(move(L['left'], d, 'left', *st['left']), move(L['right'], d, 'right', *st['right']), low)
        info.append(mend(pic, low, d)); out += [pic, idle.copy()]
    return out, info

def tint(idle, d):
    a = idle.astype(float)
    for w, c in (('left', (235, 60, 60)), ('right', (60, 100, 240))):
        m = part(idle, LEG[d][w])[..., 3] > 0; m &= idle[..., :3].astype(int).sum(2) > 125
        a[m, :3] = a[m, :3] * .4 + np.array(c) * .6
    return a.round().astype(np.uint8)

if __name__ == '__main__':
    log = {}
    for d in ('se', 'ne'):
        idle = np.array(Image.open(IDLE / f'idle-{d}.png').convert('RGBA')); idle[idle[..., 3] == 0] = 0
        for name, pic in (('walk', idle), ('test', tint(idle, d))):
            f, info = frames(d, pic); log[f'{name}-{d}'] = {'mended': info}
            Image.fromarray(np.hstack(f)).save(OUT / f'{name}-{d}.png')
            Image.fromarray(np.hstack([x[:, ::-1] for x in f])).save(OUT / f'{name}-{d[0]}w.png')
    (HERE / 'build.json').write_text(json.dumps(log) + '\n', encoding='utf8', newline='\n'); print(log)
