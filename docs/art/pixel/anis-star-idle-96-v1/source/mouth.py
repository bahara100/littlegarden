"""Anis: Star idle V1, step 6: a 2-pixel mouth like Scarlet's (user: “홍련처럼 간단하게라도 넣어줘”).
The Gemini picture has a small 4-pixel ω mouth under the eyes (sampled (25,70) (26,71) (30,71) (31,70)), but the vote shrink in build.py lost it: a 1-pixel mark in a field of skin never wins the vote
(only dark outlines, gold and white get extra weight). Scarlet's mouth is two pixels on one row between
the eyes, the lighter one towards the screen left, one skin row above her chin shadow; this puts the same
on the front head layer, in palette colours. The back view has no face, and pack.py prepare redoes the SW
mirror. Runs after clean.py; running it again changes nothing. Writes mouth.json.
Later the user asked for other mouths (“아니스 입모양 다른거 몇개 시도 해봐”), said the 2-pixel mouth sat too
low (“입 위치가 낮은거같아”), and from 28 tries picked no. 27 (“그냥 27번 하자”): one row higher, a small
open smile showing teeth: brown corners on row 70 with two white teeth between them, two dark pixels under
the teeth on row 71. OLD lists the first 2-pixel mouth, which this turns back into skin."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
OLD = [((60, 71), 'e2a997'), ((61, 71), 'bb887e')]
MOUTH = [((59, 70), 'bb887e'), ((60, 70), 'f9f5f5'), ((61, 70), 'f9f5f5'), ((62, 70), 'bb887e'),
         ((60, 71), '8e5948'), ((61, 71), '8e5948')]
SKIN = 'fde6d5'

def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def mouth():
    head = np.array(Image.open(OUT / 'head-se.png').convert('RGBA'))
    idle = np.array(Image.open(OUT / 'idle-se.png').convert('RGBA'))
    changed = 0
    hexat = lambda x, y: '%02x%02x%02x' % tuple(head[y, x, :3])
    new_at = dict(MOUTH)
    for (x, y), h in OLD:
        if (x, y) in new_at or hexat(x, y) != h: continue
        head[y, x, :3] = idle[y, x, :3] = rgb(SKIN); changed += 1
    for (x, y), h in MOUTH:
        assert head[y, x, 3] == 255 and idle[y, x, 3] == 255, (x, y)
        now = hexat(x, y)
        if now == h: continue
        assert now == SKIN or (x, y) in dict(OLD), (x, y, now)
        head[y, x, :3] = idle[y, x, :3] = rgb(h); changed += 1
    Image.fromarray(head).save(OUT / 'head-se.png')
    Image.fromarray(idle).save(OUT / 'idle-se.png')
    info = {'pixels': [{'x': x, 'y': y, 'colour': h} for (x, y), h in MOUTH],
            'old': [{'x': x, 'y': y, 'colour': h} for (x, y), h in OLD], 'skin': SKIN, 'changed': changed}
    (HERE / 'mouth.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__':
    mouth()
