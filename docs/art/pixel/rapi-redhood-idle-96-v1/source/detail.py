"""Rapi idle V1, detail pass R1 (user, 2026-12-18: “라피v1에서 옷의 디테일을 좀 더 살려봐”).
The Gemini pixel sheet itself was simple, so the missing details come from the Gemini SD illustration
(source-gemini-sd-reference.webp). Only the body layer changes, only at the listed pixels, and only with
colours already in palette.json; the head layer, the silhouette and every other pixel stay as approved
(the approved files are kept in before-detail-r1/).
  SE: black gloves on both hands, white stripe under the red left cuff, a red mark on the left sleeve,
      a black choker, a black strap under the bust, a dark belt with studs and a silver buckle, a red slit
      on the skirt front, laced boots (silver eyelets).
  NE: black gloves, white stripe under the visible red cuff, a red mark on the visible sleeve, laced heel
      line on the boots is not added (the back of the boots is plain in the illustration).
Gloves recolour the hand: light skin -> glove highlight, mid skin -> glove, skin outline -> dark outline.
Colours are named by the first 45-colour palette (palette-45.json). After the user's “최대 64색으로” the
idle uses the 61-colour palette.json: a pixel's kind is read by its nearest 45-palette colour and every
painted colour is the nearest 61-palette colour (Lab). Run after build.py: reads and rewrites
body-{se,ne}.png, writes idle-{se,ne}.png and source/detail.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
OLD = json.loads((HERE / 'palette-45.json').read_text(encoding='utf8'))['colours']
NEW = json.loads((HERE / 'palette.json').read_text(encoding='utf8'))['colours']
C = {ch: OLD[i] for i, ch in enumerate('0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHI')}

GLOVE = {'light': '352c34', 'mid': '221822', 'line': '181120'}   # R2: one step darker than the jacket
SKIN = {'light': set('3GfF'), 'mid': set('qwyeDAu'), 'line': set('hpkogd9na4')}
GLOVE_BOX = {   # (x0, x1, y0, y1) boxes holding a hand
    'se': [(52, 58, 93, 96), (54, 57, 97, 97), (77, 80, 89, 93)],
    'ne': [(55, 56, 88, 89), (76, 80, 92, 96), (76, 78, 97, 97)],
}
POINTS = {      # x, y, palette char
    'se': [
        *[(x, 92, 'z') for x in (53, 54, 55)],                         # white cuff stripe
        (56, 85, '7'), (55, 86, '7'), (56, 86, 'B'), (57, 86, '7'), (56, 87, '7'),   # sleeve mark
        *[(x, 74, '5') for x in range(64, 72)], (67, 74, 'c'),          # choker
        *[(x, 84, '2') for x in range(63, 69)], *[(x, 84, '2') for x in (72, 73, 74)],  # under-bust strap
        *[(x, 89, '5') for x in range(62, 76)], *[(x, 90, '5') for x in range(62, 76)],  # belt
        *[(x, 90, 'm') for x in (63, 65, 72, 74)],                      # studs
        (68, 89, 'z'), (69, 89, 'r'), (68, 90, 'r'), (69, 90, 'm'),     # buckle
        (65, 91, 'B'), (65, 92, 'B'), (65, 93, 's'), (65, 94, 's'), (65, 95, 'l'),   # skirt slit
    ],
    'ne': [
        *[(x, 92, 'z') for x in (76, 77, 78)],                         # white cuff stripe
        (74, 85, '7'), (73, 86, '7'), (74, 86, 'B'), (75, 86, '7'), (74, 87, '7'),   # sleeve mark
    ],
}

from palette import to_lab  # noqa: E402

# R2 (user: “상의, 하의, 신발쪽은 수정할꺼 없어?” then “모두 적용해 줘”), colours named in the 61 palette.
DARK, GREY, SILVER, RED, RED2, WHITE, BAND = '181120', '645b60', 'b0aeb1', 'cc3933', 'b02f31', 'ccc9d1', '3d2124'
BOOT_ROWS = {'se': (106, 112), 'ne': (105, 112)}
R2 = {
    'se': [
        (77, 87, RED), (78, 87, RED2), (77, 88, WHITE), (78, 88, WHITE),          # right cuff, like the left
        (77, 85, GREY), (77, 86, GREY),                                            # right sleeve fold
        *[(57, y, GREY) for y in (89, 90, 91, 92)],                                # jacket front edge vs skirt
        *[(60, y, DARK) for y in (91, 92, 93, 94)], (60, 95, SILVER),              # hanging strap, left
        *[(75, y, DARK) for y in (91, 92, 93)], (75, 94, SILVER),                  # hanging strap, right
        *[(x, 99, BAND) for x in range(59, 66)], *[(x, 99, BAND) for x in range(68, 74)],  # stocking tops level, dark band
        (60, 107, '8a8186'), (60, 109, '8a8186'), (69, 107, '8a8186'), (69, 109, '8a8186'),          # one lace line per boot
        *[(x, 113, GREY) for x in range(59, 65)], *[(x, 112, GREY) for x in range(69, 74)],  # soles
    ],
    'ne': [
        *[(x, 99, BAND) for x in range(58, 65)], *[(x, 99, BAND) for x in range(67, 73)],  # stocking tops level
        *[(x, 100, '55383b') for x in range(67, 74)],
        *[(x, 102, BAND) for x in range(57, 64)], (60, 102, SILVER),               # calf straps with buckles
        *[(x, 103, BAND) for x in range(67, 73)], (70, 103, SILVER),
        *[(x, 110, GREY) for x in range(57, 62)], *[(x, 113, GREY) for x in range(66, 71)],  # soles
    ],
}

def rgbs(cs): return np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in cs], float)
OLD_LAB, NEW_LAB = to_lab(rgbs(OLD)), to_lab(rgbs(NEW))
def rgb(ch):
    """Nearest 61-palette colour to the named 45-palette colour; a 6-digit hex is a 61-palette colour."""
    if len(ch) == 6:
        assert ch in NEW, ch
        return [int(ch[i:i + 2], 16) for i in (0, 2, 4)]
    i = int(np.linalg.norm(NEW_LAB - to_lab(rgbs([C[ch]]))[0], axis=1).argmin())
    return list(rgbs([NEW[i]])[0].astype(int))
def kind(px):
    """Palette char of the 45-palette colour nearest to this pixel."""
    i = int(np.linalg.norm(OLD_LAB - to_lab(px[None, :3].astype(float))[0], axis=1).argmin())
    return '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHI'[i]

def build():
    report = {}
    for d in ('se', 'ne'):
        body = np.array(Image.open(OUT / f'body-{d}.png').convert('RGBA'))
        head = np.array(Image.open(OUT / f'head-{d}.png').convert('RGBA'))
        before = body.copy(); changes = []
        for x0, x1, y0, y1 in GLOVE_BOX[d]:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if not body[y, x, 3]: continue
                    ch = kind(body[y, x])
                    for part, chars in SKIN.items():
                        if ch in chars: body[y, x, :3] = rgb(GLOVE[part]); break
        for x, y, ch in POINTS[d] + R2[d]:
            assert body[y, x, 3] and not head[y, x, 3], (d, x, y)
            body[y, x, :3] = rgb(ch)
        # R3 corset (user: “앞모습 가슴에 일자로 된 검은줄은 머야?”, then “검은 코르셋으로 고쳐 줘”): in
        # the SD art the white top stops under the bust and a wide black corset with red marks runs down to
        # the belt; the R1 strap was a misreading of its top edge. On SE the white and grey shirt pixels
        # below the strap row become the corset (lit on the left, darker bottom row), with two red marks and
        # the tie one pixel longer over it.
        if d == 'se':
            shirt = {'f2f0ef', 'ccc9d1', 'aea9ba', '918698', '777081', '8a8186', 'b0aeb1'}
            for y in range(85, 89):
                for x in range(63, 74):
                    if body[y, x, 3] and '%02x%02x%02x' % tuple(body[y, x, :3]) in shirt:
                        body[y, x, :3] = rgb('494247' if x in (64, 65) and y < 88 else '221822' if y == 88 else '352c34')
            for x, y, ch in ((66, 86, 'cc3933'), (73, 86, 'cc3933'), (70, 87, 'b02f31')):
                body[y, x, :3] = rgb(ch)
        # R2 boots: the Gemini boots have stray black dots inside that read as a checker pattern. Inside
        # the boot rows, a black pixel whose four neighbours are all opaque and at most one of them black
        # becomes the boot colour. The outline (pixels next to transparency) stays.
        y0, y1 = BOOT_ROWS[d]
        snap = body.copy()
        blk = (snap[..., :3] == rgb('221822')).all(2) & (snap[..., 3] > 0)
        for y in range(y0, y1 + 1):
            for x in range(1, 127):
                if not blk[y, x]: continue
                nb = [(y + a, x + b) for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0))]
                if all(snap[q][3] for q in nb) and sum(blk[q] for q in nb) <= 1:
                    body[y, x, :3] = rgb('352c34')
        ys, xs = np.nonzero((body != before).any(2))
        for x, y in zip(xs, ys):
            changes.append([int(x), int(y), '%02x%02x%02x' % tuple(before[y, x, :3]), '%02x%02x%02x' % tuple(body[y, x, :3])])
        assert (body[..., 3] == before[..., 3]).all()
        Image.fromarray(body).save(OUT / f'body-{d}.png')
        Image.fromarray(np.where(head[..., 3:] > 0, head, body)).save(OUT / f'idle-{d}.png')
        report[d] = {'changedPixels': len(changes), 'changes': changes}
        print(d, len(changes), 'pixels')
    (HERE / 'detail.json').write_text(json.dumps(report) + '\n', encoding='utf8')

if __name__ == '__main__': build()
