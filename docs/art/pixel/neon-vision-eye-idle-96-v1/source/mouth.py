"""Neon: Vision Eye idle V1, step 6: a 2-pixel mouth like Scarlet's (the rule after Anis and Rapi: “새 캐릭터를
줄일 때는 입·볼터치 같은 1칸짜리 얼굴 표시가 남았는지 확인한다”, from the user's “홍련처럼 간단하게라도 넣어줘”).
The sheet has a faint smile under the glasses (quant-se rows 124-126, x 88-97, in dcafa8 and ac7775), but
the vote shrink in build.py lost it: a light 1-pixel mark in a field of skin never wins the vote. Mapped
through the head shrink it sits at canvas (69.6, 71.9). Scarlet's mouth is two pixels on one row between
the eyes, the lighter one towards the screen left, one skin row above her chin shadow; this puts the same
on the front head layer, in palette colours. The back view has no face, and pack.py prepare redoes the SW
mirror. Runs after clean.py; running it again changes nothing. Writes mouth.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
MOUTH = [((69, 72), 'dcafa8'), ((70, 72), 'ac7775')]
SKIN = 'fae5da'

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
    (HERE / 'mouth.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__':
    mouth()
