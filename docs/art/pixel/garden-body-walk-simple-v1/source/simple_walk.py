"""Simple walk, round 2: every frame is put together from cells of the approved standing picture, nothing is drawn anew.

  1 her left foot ahead   2 her right foot lifted while it passes   3 her right foot ahead   4 her left foot lifted

Step frames (1, 3): the body and the head go down BOB rows; legs and arms slide sideways row by row (nothing at the
hip or shoulder, the full swing at the boot or hand), arms opposite to the legs. All hair and
ornaments go with the head. Passing frames (2, 4): the standing picture with one foot lifted.

A character gives, for each view, a dict:
  legs / arms: {'left'|'right': {row: (first column, last column)}}      her own left and right
  shorts:      {row: (x0, x1)}   cells inside the near leg that belong to the clothes in front of it
  bend:        {leg: rows}       plain rows taken out when the knee bends: a lift takes the first two, a step one more per row the body went down
  steps:       [frame 1, frame 3], each {'left': (slides, bent), 'right': ..., 'arm-left': (slides, rows taken out), ...}
  near:        the nearer side of her body ('right' in both SE and NE)
  free_arms:   True when the moving part hangs clear of the body (long sleeves), so no gap needs closing
  under:       arms drawn behind the body in a frame: {(frame, 'left')}
  with_head:   {row: [(x0, x1)]} cells of the body layer that move with the head (chin line, a fan held at the face)
  tuck:        {leg: (row, n)}   for a leg that comes out from under a skirt: this row of it goes on n rows up, behind the cloth
  lining:      {row: (x0, x1)}   inside of a slit skirt behind a leg; where the leg was, the lining goes on
  cloth:       [(cells, slides in frame 1, slides in frame 3)]   skirt hem, sleeves, a lantern; drawn over the body in this order
  beside_hair: True when cloth also touches the hair, so that a gap against the hair is closed too
  hem:         (x0, x1) columns where a thigh slides away from the edge of a skirt; a gap there takes the thigh's colour
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

N = 128
BOB = (1, 1)                  # rows the body and the head go down in a step
rows = lambda a, b, x0, x1: {y: (x0, x1) for y in range(a, b + 1)}

def load(p):
    a = np.array(Image.open(p).convert('RGBA')); a[a[..., 3] == 0] = 0
    return a

def part(a, cells):
    p = np.zeros_like(a)
    for y, (x0, x1) in cells.items(): p[y, x0:x1 + 1] = a[y, x0:x1 + 1]
    return p

def over(*layers):
    r = np.zeros((N, N, 4), np.uint8)
    for l in layers: r = np.where(l[..., 3:] > 0, l, r)
    return r

def down(a, n):
    r = np.zeros_like(a); r[n:] = a[:N - n] if n else a
    return r

def move(piece, cells, slide, drop=(), dy=1, body_side=0):
    """Slide a limb row by row. body_side: +1/-1 = the body is to its right/left; a limb swinging away keeps touching it."""
    out = np.zeros_like(piece); top = min(cells) + dy
    for i, y in enumerate(y for y in sorted(cells) if y not in drop):
        s = slide[min(i, len(slide) - 1)]
        if top + i >= N: break
        line = np.roll(piece[y], s, axis=0); x = cells[y][1 if body_side > 0 else 0]
        if body_side and s * body_side < 0 and piece[y, x, 3]:
            for k in range(abs(s)): line[x - k * body_side] = piece[y, x]
        out[top + i] = line
    return out

def sway(core, body, cloth, k):
    """The body with its loose cloth slid row by row; where the cloth touched something, its edge goes on over the gap."""
    core = core.copy(); moved = []
    for cells, *slides in cloth:
        piece = part(core, cells); out = np.zeros_like(piece)
        for i, y in enumerate(sorted(cells)):
            s = slides[k][min(i, len(slides[k]) - 1)]; out[y] = np.roll(piece[y], s, axis=0)
            x = cells[y][0 if s > 0 else 1]; back = -1 if s > 0 else 1
            if s and piece[y, x, 3] and body[y, x + back, 3]:
                for j in range(abs(s)): out[y, x - j * back] = piece[y, x]
            core[y, cells[y][0]:cells[y][1] + 1] = 0
        moved.append(out)
    return over(core, *moved)

def mend(pic, core, hem):
    for y in range(90, 104):
        for x in range(*hem):
            if pic[y, x, 3]: continue
            for s in (1, -1):
                if core[y, x + s, 3] and pic[y, x - s, 3] and not core[y, x - s, 3]: pic[y, x] = pic[y, x - s]; break

def dots(pic):
    lab, n = ndimage.label(pic[..., 3] == 0); size = np.bincount(lab.ravel())
    return [tuple(int(c[0]) for c in np.where(lab == k)) for k in range(1, n + 1) if size[k] == 1]

def frames(v, body, head, bob=BOB):
    body, head = body.copy(), head.copy()
    for y, spans in v.get('with_head', {}).items():
        for x0, x1 in spans:
            m = head[y, x0:x1 + 1, 3] == 0; head[y, x0:x1 + 1][m] = body[y, x0:x1 + 1][m]; body[y, x0:x1 + 1] = 0
    legs = {w: part(body, c) for w, c in v['legs'].items()}; arms = {w: part(body, c) for w, c in v['arms'].items()}
    core = np.where(sum(p[..., 3:].astype(int) for p in (*legs.values(), *arms.values())) > 0, 0, body).astype(np.uint8)
    for y, (x0, x1) in v.get('shorts', {}).items():
        core[y, x0:x1 + 1] = body[y, x0:x1 + 1]; legs[v['near']][y, x0:x1 + 1] = legs[v['near']][y, x0 - 1]
    cells = {w: dict(c) for w, c in v['legs'].items()}; lining = np.zeros_like(core)
    for w, (top, n) in v.get('tuck', {}).items():
        for y in range(top - n, top): legs[w][y] = legs[w][top]; cells[w][y] = cells[w][top]
    for y, (x0, x1) in v.get('lining', {}).items():
        free = [x for x in range(x0, x1 + 1) if core[y, x, 3]]
        for x in range(x0, x1 + 1): lining[y, x] = core[y, min(free, key=lambda q: abs(q - x))]
        core[y, x0:x1 + 1] = 0
    near, far = v['near'], 'left' if v['near'] == 'right' else 'right'
    side = {w: 0 if v.get('free_arms') else 1 if np.mean([c[0] for c in v['arms'][w].values()]) < 64 else -1 for w in v['arms']}
    out = []
    for f, lifted in ((1, 'right'), (3, 'left')):
        st = v['steps'][f // 2]; L, A = {}, {}
        for w in ('left', 'right'):
            slide, bent = st[w]; L[w] = move(legs[w], cells[w], slide, v['bend'][w][:2 + bob[0]] if bent else (), bob[0])
            if w in arms: slide, drop = st['arm-' + w]; A[w] = move(arms[w], v['arms'][w], slide, drop, bob[0], side[w])
        behind = [A[w] for w in A if (f, w) in v.get('under', ())]; front = [A[w] for w in (far, near) if w in A and (f, w) not in v.get('under', ())]
        swung = sway(core, over(body, head) if v.get('beside_hair') else body, v['cloth'], f // 2) if 'cloth' in v else core
        out.append(over(*behind, down(lining, bob[0]), L[far], L[near], down(swung, bob[0]), *front, down(head, bob[1])))
        if 'hem' in v: mend(out[-1], down(core, bob[0]), v['hem'])
        rest = {w: move(legs[w], cells[w], [0], v['bend'][w][:2] if w == lifted else (), 0) for w in legs}
        out.append(over(lining, rest[far], rest[near], core, *arms.values(), head))
    own = set(dots(over(lining, core, *legs.values(), *arms.values(), head)))
    for pic in out:                                            # a single empty dot shut in by a move takes the colour below it;
        for y, x in dots(pic):                                 # the standing picture's own little gaps stay open
            if not own & {(y, x), (y - 1, x), (y - 2, x)}: pic[y, x] = pic[y + 1, x]
    return out

def tint(v, body):
    """Test clothes: her left arm and leg red, right ones blue."""
    a = body.astype(float)
    for w, c in (('left', (235, 60, 60)), ('right', (60, 100, 240))):
        m = (part(body, v['legs'][w])[..., 3] > 0) | (part(body, v['arms'].get(w, {}))[..., 3] > 0)
        for y, (x0, x1) in v.get('shorts', {}).items(): m[y, x0:x1 + 1] = False
        m &= body[..., :3].astype(int).sum(2) > 125
        a[m, :3] = a[m, :3] * .4 + np.array(c) * .6
    return a.round().astype(np.uint8)

def build(idle, out, views, bob=BOB):
    for d, v in views.items():
        body, head = load(idle / f'body-{d}.png'), load(idle / f'head-{d}.png')
        assert (over(body, head) == load(idle / f'idle-{d}.png')).all(), 'layers do not add up to the standing picture'
        for name, b in (('walk', body), ('test', tint(v, body))):
            f = frames(v, b, head, bob)
            Image.fromarray(np.hstack(f)).save(out / f'{name}-{d}.png')
            Image.fromarray(np.hstack([x[:, ::-1] for x in f])).save(out / f'{name}-{d[0]}w.png')
