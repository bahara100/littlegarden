"""Rapi: Red Hood idle V3, step after clean: a 2-pixel mouth like Scarlet's (user: “홍련처럼 간단하게라도 넣어줘”).
The Gemini picture has a faint 3-pixel mouth under the eyes (sampled (54,71) (55,72) (58,72)), but the vote shrink in build.py lost it: a 1-pixel mark in a field of skin never wins the vote
(only dark outlines, gold and white get extra weight). Scarlet's mouth is two pixels on one row between
the eyes, the lighter one towards the screen left, one skin row above her chin shadow; this puts the same
on the front head layer, in palette colours. The back view has no face, and pack.py prepare redoes the SW
mirror. Runs after clean.py; running it again changes nothing. Writes mouth.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
MOUTH = [((69, 71), 'd8988f'), ((70, 71), 'c18b7a')]
SKIN = 'fee1ce'

def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def mouth():
    head = np.array(Image.open(OUT / 'head-se.png').convert('RGBA'))
    idle = np.array(Image.open(OUT / 'idle-se.png').convert('RGBA'))
    changed = 0
    for (x, y), h in MOUTH:
        assert head[y, x, 3] == 255 and idle[y, x, 3] == 255, (x, y)
        now = '%02x%02x%02x' % tuple(head[y, x, :3])
        if now == h: continue
        assert now == SKIN, (x, y, now)
        head[y, x, :3] = idle[y, x, :3] = rgb(h); changed += 1
    Image.fromarray(head).save(OUT / 'head-se.png')
    Image.fromarray(idle).save(OUT / 'idle-se.png')
    info = {'pixels': [{'x': x, 'y': y, 'colour': h} for (x, y), h in MOUTH], 'skin': SKIN, 'changed': changed}
    (HERE / 'mouth.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8')
    print(info)

if __name__ == '__main__':
    mouth()
