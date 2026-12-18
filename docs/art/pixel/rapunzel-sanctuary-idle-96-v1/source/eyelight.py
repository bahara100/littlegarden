"""Rapunzel: Sanctuary idle V1, step 5: a white catchlight in the left eye. After Anis and Neon (user: “아니스랑
네온 눈동자에 하얀점 하나 찍어서 눈에 생기가 돌게 해줘. 죽은 눈동자처럼 되있네 얘네는.”) the user asked for the same
here (“라푼젤하고 스노우화이트도 눈 반짝임 하자.”). The sheet's right eye already has a white dot at the upper left of
its iris (75,62); the left eye only has pale blue. Three spots were shown, one pixel per eye in the palette's white
f7f6f3: 1 upper right of the iris on the dark blue, 2 the left eye only at the right eye's spot, 3 top centre. The
user picked “1번으로 하되 둘다 왼쪽 눈에만 넣어보자”: candidate 1, left eye only, (62,62) on the dark blue 4a5482.
The back view has no face, and pack.py prepare redoes the SW mirror. Runs after mouth.py; running it again changes
nothing. Writes eyelight.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WHITE = 'f7f6f3'
LIGHTS = [((62, 62), '4a5482')]   # (x, y), the iris colour it replaces

def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def eyelight():
    head = np.array(Image.open(OUT / 'head-se.png').convert('RGBA'))
    idle = np.array(Image.open(OUT / 'idle-se.png').convert('RGBA'))
    changed = 0
    for (x, y), old in LIGHTS:
        assert head[y, x, 3] == 255 and idle[y, x, 3] == 255, (x, y)
        now = '%02x%02x%02x' % tuple(head[y, x, :3])
        if now == WHITE: continue
        assert now == old, (x, y, now)
        head[y, x, :3] = idle[y, x, :3] = rgb(WHITE); changed += 1
    Image.fromarray(head).save(OUT / 'head-se.png')
    Image.fromarray(idle).save(OUT / 'idle-se.png')
    info = {'white': WHITE, 'pixels': [{'x': x, 'y': y, 'was': h} for (x, y), h in LIGHTS], 'changed': changed}
    (HERE / 'eyelight.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__':
    eyelight()
