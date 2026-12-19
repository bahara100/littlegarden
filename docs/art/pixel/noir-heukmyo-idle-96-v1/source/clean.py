"""Noir: Heukmyo idle V1, step 5: close the outer outline where taking out rows and columns opened it, and redraw the
heart mark. The silhouette is not changed.
  - Outline: a lighter pixel that touches the outside and sits next to an inner pixel takes the outline colour the
    sheet draws around that part (hair, peony, leaves, gold pins, fan, hands, stockings, white sleeve and collar).
    The gold pattern that runs to the edge of the sleeves stays.
  - SPOTS: two face and hair cells that the shared palette gave an odd hue, and one lone white cell beside the jaw.
  - Heart: the sheet draws the thigh's heart outline finer than its own dots, so its cells come out as a smear. The
    smear is painted back to skin and a 3x3 heart is put in the same place (HEART, canvas x, y of its top left).
Writes idle/head/body-{se,ne}.png back and clean.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
SKIN = ('e6a984', 'e3927b', 'db8575', 'c48367', 'b36c56')
GOLD = ('fae591', 'fade7e', 'f7dc9a', 'f5d47d', 'e9c16e', 'deb162', 'dbba95', 'dab877', 'ca9852', 'c5a46d', 'db864b', 'b48247')
WHITE = ('f4eae3', 'f8ead9', 'd9c9cc', 'd9baae', 'c7b2b9', 'ab97a1')
HEAD = {'3e2127': ('754e47', '98695b', '603e3b', '513234'),        # hair
        '711229': ('dc5549', 'be3439', '9e2132'),                  # peony
        '333e3c': ('6f9466', '4a6351'),                            # leaves
        '845731': GOLD,                                            # comb, pins
        '6a3130': SKIN}
BODY = {'3e2127': ('754e47', '603e3b', '98695b'),                  # stockings
        '6a3130': SKIN,                                            # hands
        '836c77': WHITE}                                           # white sleeve and collar
FAN = {'845731': GOLD}
FAN_BOX = {'se': (28, 62, 54, 84), 'ne': (78, 62, 104, 84)}        # canvas x0, y0, x1, y1
SPOTS = {'se': {(59, 60): 'e6a984', (57, 68): '754e47', (57, 72): '3e2127'}, 'ne': {}}
HEART = (57, 95); HEART_INK = '73492e'
HEART_DOTS = ('#.#', '###', '.#.')

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def hx(p): return '%02x%02x%02x' % tuple(int(v) for v in p[:3])

def clean(d):
    H, B = [np.array(Image.open(OUT / f'{n}-{d}.png').convert('RGBA')) for n in ('head', 'body')]
    pal = set(json.loads((HERE / 'palette.json').read_text(encoding='utf8'))['colours'])
    inv = lambda t: {c: line for line, cs in t.items() for c in cs}
    hmap, bmap, fmap = inv(HEAD), inv(BODY), inv(FAN)
    fx0, fy0, fx1, fy1 = FAN_BOX[d]
    used = set(hmap) | set(HEAD) | set(bmap) | set(BODY) | {HEART_INK}; assert used <= pal, used - pal
    m = (H[..., 3] > 0) | (B[..., 3] > 0)
    out = ~m
    beside = ndimage.binary_dilation(m & ~ndimage.binary_dilation(out))
    done = []
    for y, x in np.argwhere(m & ndimage.binary_dilation(out) & beside):
        L, to = (H, hmap) if H[y, x, 3] else (B, bmap | fmap if fx0 <= x <= fx1 and fy0 <= y <= fy1 else bmap)
        c = hx(L[y, x])
        if c in to: L[y, x, :3] = rgb(to[c]); done.append([int(x), int(y), c, to[c]])
    for (x, y), c in SPOTS[d].items():
        L = H if H[y, x, 3] else B
        assert L[y, x, 3] and c in pal; done.append([x, y, hx(L[y, x]), c]); L[y, x, :3] = rgb(c)
    heart = []
    if d == 'se':
        x0, y0 = HEART
        for y in range(y0 - 1, y0 + 5):
            for x in range(x0 - 1, x0 + 4):
                c = hx(B[y, x])
                if c in ('9b5b4b', '7b4328', '98695b'): B[y, x, :3] = rgb(SKIN[0]); heart.append([x, y, c, SKIN[0]])
        for j, line in enumerate(HEART_DOTS):
            for i, k in enumerate(line):
                if k == '#':
                    assert hx(B[y0 + j, x0 + i]) in SKIN, (x0 + i, y0 + j, hx(B[y0 + j, x0 + i]))
                    B[y0 + j, x0 + i, :3] = rgb(HEART_INK); heart.append([x0 + i, y0 + j, 'heart', HEART_INK])
    idle = np.where(H[..., 3:] > 0, H, B)
    for n, im in (('idle', idle), ('head', H), ('body', B)): Image.fromarray(im).save(OUT / f'{n}-{d}.png')
    return {'outline': done, 'heart': heart}

if __name__ == '__main__':
    r = {d: clean(d) for d in ('se', 'ne')}
    (HERE / 'clean.json').write_text(json.dumps(r) + '\n', encoding='utf8', newline='\n')
    print({d: (len(v['outline']), len(v['heart'])) for d, v in r.items()})
