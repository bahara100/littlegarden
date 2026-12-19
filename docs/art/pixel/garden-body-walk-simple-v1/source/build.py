"""Simple walk for the common body, made from the standing picture only (garden-body-head85-v1/idle-{se,ne}.png).
Four frames: step, stand, other step, stand. The stand frames are the standing picture itself, untouched.
A step frame = the whole upper body (head, arms, shirt, shorts) moved down one row, and each leg of the standing picture
pushed along the walking direction: every row slides sideways by a whole number of pixels, nothing at the hip and the
full stride at the shoe, and the back foot also sits higher, so its knee looks bent. No leg is drawn anew.
Writes walk-{se,ne,sw,nw}.png (4 x 96x96) and test-*.png (her left leg and arm red, right blue)."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
IDLE = OUT.parent / 'garden-body-head85-v1'
N = 96
# split: column of the dark line between the legs, per row (both legs keep it as their own outline)
# right_from: rows where the shoe on the right starts further right; hand: boxes of the hand that hangs below the shorts
# near: which side of the line the leg nearer to the viewer is on (her right leg in both views)
# ahead, back: direction of a leg on the ground in the picture (x per stride, rows)
VIEW = {
    'se': dict(top=72, hand=[(36, 72, 42, 75)], split={**{y: 51 for y in range(60, 76)}, 76: 50, **{y: 49 for y in range(77, 85)}, 85: 50, 86: 50, 87: 50, 88: 50, 89: 50, 90: 50},
               right_from={88: 51, 89: 52, 90: 52}, near='left', ahead=(1, 1), back=(-1, -2), ink='39223b'),
    'ne': dict(top=71, hand=[(34, 71, 40, 72)], split={**{y: 48 for y in range(60, 72)}, **{y: 49 for y in range(72, 76)}, **{y: 48 for y in range(76, 90)}},
               right_from={}, near='right', ahead=(1, -2), back=(-1, 1), ink='27052d'),
}
STRIDE = {'wide': 3, 'cross': 2}        # pixels each shoe slides; less when the legs cross, so that both shoes show

def legs(a, v):
    L, R = np.zeros_like(a), np.zeros_like(a)
    for y in range(v['top'], N):
        x = v['split'].get(y, 50)
        x1 = v['right_from'].get(y, x)
        L[y, :x + 1], R[y, x1:] = a[y, :x + 1], a[y, x1:]
    for x0, y0, x1, y1 in v['hand']: L[y0:y1 + 1, x0:x1 + 1] = 0
    return L, R

def push(leg, dx, dy, top):
    """Slide the rows of one leg: 0 at the hip, dx from the ankle down; then move it dy rows."""
    out = np.zeros_like(leg)
    for y in range(top, N):
        t = min(1, max(0, (y - top) / 9)); s = int(round(dx * t))
        row = np.roll(leg[y], s, axis=0)
        if 0 <= y + dy < N: out[y + dy] = row
    return out

def inner_line(pic, v):
    """The standing legs touch at the thigh, without a line. Where a step opens a gap there, its rim gets the outline."""
    solid = pic[..., 3] > 0; ink = [int(v['ink'][i:i + 2], 16) for i in (0, 2, 4)]
    for y in range(v['top'], N):
        xs = np.flatnonzero(solid[y]); hole = [x for x in range(xs.min(), xs.max()) if not solid[y, x]] if len(xs) else []
        hole = [x for x in hole if x > 43]                         # not the gap between hand and thigh
        if hole:
            for x in (min(hole) - 1, max(hole) + 1):
                if pic[y, x, :3].astype(int).sum() > 330: pic[y, x, :3] = ink
    lab, n = ndimage.label(pic[..., 3] == 0)                       # single empty dots shut in between hand and thigh
    for k in range(1, n + 1):
        if (lab == k).sum() <= 2: pic[lab == k] = [*ink, 255]
    return pic

def over(*layers):
    r = np.zeros((N, N, 4), np.uint8)
    for l in layers: r = np.where(l[..., 3:] > 0, l, r)
    return r

def frames(d, idle):
    v = VIEW[d]; L, R = legs(idle, v)
    body = idle.copy(); body[v['top']:] = 0
    for x0, y0, x1, y1 in v['hand']: body[y0:y1 + 1, x0:x1 + 1] = idle[y0:y1 + 1, x0:x1 + 1]
    low = np.zeros_like(body); low[1:] = body[:-1]
    near, far = (L, R) if v['near'] == 'left' else (R, L)
    out = []
    for lead in ('far', 'near'):                                   # far leg (her left) ahead first
        left_ahead = (lead == 'far') == (v['near'] == 'right')     # is the leg on the left of the picture ahead?
        s = STRIDE['cross' if left_ahead else 'wide']
        mv = {True: v['ahead'], False: v['back']}
        f, n = mv[lead == 'far'], mv[lead == 'near']
        step = over(push(far, f[0] * s, f[1], v['top']), push(near, n[0] * s, n[1], v['top']), low)
        out += [inner_line(step, v), idle.copy()]
    return out

def tint(idle, d):
    """Test clothes: her left leg and arm red, her right ones blue (see-through, so the shading stays)."""
    v = VIEW[d]; L, R = legs(idle, v); a = idle.astype(float)
    side = np.zeros((N, N), int)
    side[(L[..., 3] > 0)], side[(R[..., 3] > 0)] = 1, 2
    skin = (idle[..., 3] > 0) & (idle[..., 0].astype(int) - idle[..., 2] > 25) & (idle[..., 0] > 200)
    yy, xx = np.mgrid[0:N, 0:N]
    side[skin & (yy > 54) & (yy < v['top'] + 4) & (xx < 46) & (side == 0)] = 1
    side[skin & (yy > 54) & (yy < v['top']) & (xx > 55) & (side == 0)] = 2
    her_left = 2 if d == 'se' else 1
    for k in (1, 2):
        c = np.array((225, 60, 60) if k == her_left else (60, 90, 225), float)
        m = (side == k) & (idle[..., :3].astype(int).sum(2) > 250); a[m, :3] = a[m, :3] * .45 + c * .55
    return a.round().astype(np.uint8)

if __name__ == '__main__':
    for d in ('se', 'ne'):
        idle = np.array(Image.open(IDLE / f'idle-{d}.png').convert('RGBA')); idle[idle[..., 3] == 0] = 0
        for name, pic in (('walk', idle), ('test', tint(idle, d))):
            f = frames(d, pic)
            Image.fromarray(np.hstack(f)).save(OUT / f'{name}-{d}.png')
            Image.fromarray(np.hstack([x[:, ::-1] for x in f])).save(OUT / f"{name}-{d[0]}w.png")
