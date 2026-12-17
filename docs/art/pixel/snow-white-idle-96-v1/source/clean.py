"""Snow White idle on the 96px body, V1 step 3: crisp pixel edges (user: “픽셀 경계가 칼같이 떨어지게
해 줘”). Only pixels that came from the shrunk body are touched; the head keeps its original approved
pixels, and the hair hanging below the neck only gets rules 3 and 4 on its outer edge. Rules, applied in order:
  1. Near glove over hair tips: in the original the near arm covers the ends of the left hair. After the
     head move the hair tips landed on the shrunk glove, so shrunk glove pixels below the shoulder are
     drawn back over the hair (front layer), as in the original.
  2. (Off since 2026-12-18: it erased 1px diagonal outlines and small costume details.) Lone pixels: a body pixel whose colour matches none of its 4 neighbours takes the most common
     colour of its 8 neighbours (gold/yellow accents and transparent pixels are left alone).
  3. Silhouette: body pixels with a single opaque 4-neighbour are removed; transparent pixels with
     3 or 4 opaque 4-neighbours are filled with the darkest neighbour (no 1px spikes or notches).
  4. Outline: every body pixel touching transparency becomes an outline colour: skin takes the
     original thigh outline brown 835032, everything else the original dark 2c2837.
  5. Head outline: the outermost edge of the head and its hanging hair is a closed dark line (user
     request); light edge pixels there take a neighbouring dark outline colour.
Writes idle-{se,ne}.png and a per-rule count."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from shrink import PLAN, shrink, OUT
from fit import head_mask

FRONT = {'se': (86, 44, 60), 'ne': (90, 44, 62)}  # (from row, x from, x to): near glove drawn over the hair
SKIN_EDGE, DARK_EDGE = (0x83, 0x50, 0x32), (0x2c, 0x28, 0x37)
N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))

def is_accent(c): return c[0] > 180 and c[1] > 120 and c[2] < 110  # gold / yellow
def is_skin(c): return c[0] >= 220 and c[0] - c[2] >= 25 and c[1] >= 150
def key(c): return tuple(int(v) for v in c[:3])

def tidy(out, head, neck_row, lone=False):
    """Rules 2-5 on one frame, in place. head = pixels that keep the original head art; the hair
    below neck_row may only get its silhouette edge tidied. Returns the per-rule counts and the
    rule-5 points [x, y, before, after]."""
    editable = ~head
    edge_ok = editable.copy(); edge_ok[neck_row:] |= head[neck_row:]
    # 2. lone pixels
    n2 = 0
    snap = out.copy()
    for y in range(1, 127):
        for x in range(1, 127):
            if not lone or not editable[y, x] or snap[y, x, 3] == 0 or is_accent(snap[y, x]): continue
            c = key(snap[y, x])
            if any(snap[y + a, x + b, 3] and key(snap[y + a, x + b]) == c for a, b in N4): continue
            votes = {}
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if (a or b) and snap[y + a, x + b, 3]:
                        k = key(snap[y + a, x + b]); votes[k] = votes.get(k, 0) + 1
            if votes:
                out[y, x, :3] = max(votes, key=votes.get); n2 += 1
    # 3. spikes and notches on the silhouette
    n3 = 0
    for _ in range(2):
        snap = out.copy()
        op = snap[..., 3] > 0
        for y in range(1, 127):
            for x in range(1, 127):
                if not edge_ok[y, x]: continue
                cnt = sum(op[y + a, x + b] for a, b in N4)
                if op[y, x] and cnt <= 1:
                    out[y, x] = 0; n3 += 1
                elif not op[y, x] and cnt >= 3:
                    nb = [snap[y + a, x + b] for a, b in N4 if op[y + a, x + b]]
                    out[y, x] = min(nb, key=lambda c: int(c[:3].astype(int).sum())); n3 += 1
    # 4. outline on the silhouette
    n4 = 0
    op = out[..., 3] > 0
    for y in range(128):
        for x in range(128):
            if not (edge_ok[y, x] and op[y, x]): continue
            edge = any(not (0 <= y + a < 128 and 0 <= x + b < 128) or not op[y + a, x + b] for a, b in N4)
            if not edge: continue
            c = key(out[y, x])
            if sum(c) < 200 or c == SKIN_EDGE or (0x5c, 0x3b, 0x32) == c: continue
            out[y, x, :3] = SKIN_EDGE if is_skin(c) else DARK_EDGE; n4 += 1
    # 5. head outline (user: “머리부분의 제일 바깥 경계선이 검은 선으로 안이어진 부분들 메꿔 줘”):
    # outer-edge pixels of the head and its hanging hair that are not dark take the most common
    # dark colour among their dark 8-neighbours (default 2c2837).
    n5, fixed = 0, []
    op = out[..., 3] > 0
    snap = out.copy()
    for y in range(128):
        for x in range(128):
            if not (head[y, x] and op[y, x]) or sum(key(snap[y, x])) < 200: continue
            if not any(not (0 <= y + a < 128 and 0 <= x + b < 128) or not op[y + a, x + b] for a, b in N4): continue
            votes = {}
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if (a or b) and 0 <= y + a < 128 and 0 <= x + b < 128 and op[y + a, x + b]:
                        k = key(snap[y + a, x + b])
                        if sum(k) < 200: votes[k] = votes.get(k, 0) + 1
            c = max(votes, key=votes.get) if votes else DARK_EDGE
            fixed.append([x, y, '%02x%02x%02x' % key(snap[y, x]), '%02x%02x%02x' % c])
            out[y, x, :3] = c; n5 += 1
    return n2, n3, n4, n5, fixed

def build():
    fitinfo = json.loads((OUT / 'source' / 'fit.json').read_text(encoding='utf-8'))
    sizes = json.loads((OUT / 'source' / 'shrink.json').read_text(encoding='utf-8'))
    report = {}
    for d, p in PLAN.items():
        src = np.array(Image.open(p['src']).convert('RGBA'))
        out = np.array(Image.open(OUT / f'fit-{d}.png').convert('RGBA'))
        dx, dy = fitinfo[d]['headOffset']
        head = np.zeros((128, 128), bool)
        ys, xs = np.nonzero(head_mask(src, d, p['neck'][1]))
        head[ys + dy, xs + dx] = True
        s = sizes[d]
        # 1. body-only shrink, glove over hair tips
        body_src = src.copy(); body_src[head_mask(src, d, p['neck'][1])] = 0
        body = shrink(body_src, s['scale'], (p['neck'][0] + 0.5, p['neck'][1]), (s['baseNeck'][0] + 0.5, s['baseNeck'][1]), detail=True)
        y0, x0, x1 = FRONT[d]
        front = np.zeros_like(head); front[y0:, x0:x1 + 1] = body[y0:, x0:x1 + 1, 3] > 0
        front &= body[..., :3].astype(int).sum(2) < 200
        out[front] = body[front]; head &= ~front
        n1 = int(front.sum())
        n2, n3, n4, n5, fixed = tidy(out, head, s['baseNeck'][1], lone=False)
        Image.fromarray(out).save(OUT / f'idle-{d}.png')
        # editing layers: the head (original pixels moved to the neck) and everything else
        keep = out[..., 3] > 0
        Image.fromarray(np.where((head & keep)[..., None], out, 0).astype(np.uint8)).save(OUT / f'head-{d}.png')
        Image.fromarray(np.where((~head & keep)[..., None], out, 0).astype(np.uint8)).save(OUT / f'body-{d}.png')
        report[d] = {'gloveOverHair': n1, 'lonePixels': n2, 'spikesNotches': n3, 'outline': n4, 'headOutline': n5, 'headOutlinePixels': fixed}
    (OUT / 'source' / 'clean.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(report)

if __name__ == '__main__':
    build()
