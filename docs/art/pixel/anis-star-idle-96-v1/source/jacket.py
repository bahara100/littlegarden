"""Anis: Star idle V1, step 2: put the back view's jacket on the same arms as the front.
Gemini drew the back jacket as a mirror of the front one: on the front the jacket has slipped off the
character's LEFT shoulder and the teal stripe, lilac patch and pink cuff are on the LEFT sleeve; on the
back they are on the character's RIGHT (screen right). The hair, ear, belt, shorts, pouch and legs are
already on the right sides, so only the jacket band is mirrored:
  - rows BAND_TOP..WAIST_ROW-1: every pixel that is not hair (hair = all of rows < HAIR_BOTTOM, plus the
    hair-strand outline in row HAIR_BOTTOM),
  - rows WAIST_ROW..BAND_BOTTOM: only the arms and hands outside the belt and shorts columns.
The mirror axis is the middle of the two shoulder straps (x = AXIS), which is the torso centre under the
neck; the arms are not symmetric about it, so the arm outline moves a little, as in a mirrored pose.
Reads sampled-ne.png, writes jacket-ne.png and jacket.json."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
AXIS = float(sys.argv[1]) if len(sys.argv) > 1 else 46.5
BAND_TOP, HAIR_BOTTOM, WAIST_ROW, BAND_BOTTOM = 76, 80, 110, 122
BELT = (28, 66)            # belt and shorts columns in rows WAIST_ROW..BAND_BOTTOM (kept)

def is_hair(c):
    r, g, b = (int(v) for v in c)
    return 150 <= r <= 235 and 100 <= g <= 190 and 60 <= b <= 150 and 45 <= r - b <= 110 and r - g < 60

def fix():
    s = np.array(Image.open(HERE / 'sampled-ne.png').convert('RGBA'))
    h, w = s.shape[:2]
    keep = np.zeros((h, w), bool)                      # pixels that stay where they are
    keep[:BAND_TOP] = True
    for y in range(BAND_TOP, HAIR_BOTTOM + 1):
        for x in range(w):
            if not s[y, x, 3]: continue
            c = s[y, x, :3]
            hairy = is_hair(c) or (int(c.astype(int).sum()) < 260 and y > 0 and keep[y - 1, x] and s[y - 1, x, 3])
            if y < HAIR_BOTTOM: keep[y, x] = hairy or y < BAND_TOP
            else: keep[y, x] = hairy and int(c.astype(int).sum()) < 260     # only the strand outline
    keep[BAND_BOTTOM:] = True
    move = np.zeros((h, w), bool)                      # pixels that get mirrored
    move[BAND_TOP:WAIST_ROW] = ~keep[BAND_TOP:WAIST_ROW]
    for y in range(WAIST_ROW, BAND_BOTTOM):
        for x in range(w):
            if x < BELT[0] or x > BELT[1]: move[y, x] = True
            else: keep[y, x] = True
    out = s.copy()
    out[move] = 0
    widen = 0
    for y in range(BAND_TOP, BAND_BOTTOM):
        for x in range(w):
            if not move[y, x] or not s[y, x, 3]: continue
            nx = int(round(2 * AXIS - x))
            if not 0 <= nx < w: widen += 1; continue
            if keep[y, nx] and out[y, nx, 3] and y < HAIR_BOTTOM + 1: continue   # hair stays on top
            if y >= WAIST_ROW and BELT[0] <= nx <= BELT[1] and out[y, nx, 3]:
                pass                                   # sleeve over the belt edge
            out[y, nx] = s[y, x]
    # The sleeve used to overlap the belt edge by a column; where the mirrored sleeve now stops one pixel
    # short of the belt, take that column from its mirror source too (opaque on both sides only).
    bridged = 0
    for y in range(WAIST_ROW, BAND_BOTTOM):
        for x in range(1, w - 1):
            sx = int(round(2 * AXIS - x))
            if out[y, x, 3] or not (out[y, x - 1, 3] and out[y, x + 1, 3]) or not 0 <= sx < w or not s[y, sx, 3]:
                continue
            out[y, x] = s[y, sx]; bridged += 1
    Image.fromarray(out).save(HERE / 'jacket-ne.png')
    info = {'axis': AXIS, 'bandRows': [BAND_TOP, BAND_BOTTOM - 1], 'waistRow': WAIST_ROW, 'beltColumns': list(BELT),
            'moved': int((move & (s[..., 3] > 0)).sum()), 'offCanvas': widen,
            'bridged': bridged, 'alphaChanged': int(((out[..., 3] > 0) != (s[..., 3] > 0)).sum())}
    (HERE / 'jacket.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__': fix()
