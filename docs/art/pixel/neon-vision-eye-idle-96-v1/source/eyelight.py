"""Neon: Vision Eye idle V1, step 7: a white catchlight in each eye (user: “아니스랑 네온 눈동자에 하얀점 하나 찍어서 눈에
생기가 돌게 해줘. 죽은 눈동자처럼 되있네 얘네는.”). The green iris (eyes.py) runs from a dark olive top row to a
light yellow bottom but has no white in it, so the eyes looked flat next to Scarlet's and Rapunzel's. Scarlet has
one white pixel in each iris, upper part, right of centre (light from the upper right). Three spots were shown on
the front head layer, one pixel per eye in the palette's lightest colour efe9f0: 1 on the iris's dark top row at
its rightmost dark pixel next to the glasses rim, 2 one row lower in the olive green, 3 upper left. Candidate 1
went in first; the user then picked “네온은 2번”: (63,63) and (77,63). OLD lists candidate 1, which this turns back
into the iris colour. The back view has no face, and pack.py prepare redoes the SW mirror. Runs after mouth.py;
running it again changes nothing. Writes eyelight.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WHITE = 'efe9f0'
LIGHTS = [((63, 63), '929e37'), ((77, 63), '929e37')]   # (x, y), the iris colour it replaces
OLD = [((63, 62), '2b3111'), ((77, 62), '2b3111')]      # candidate 1, back to its iris colour

def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def eyelight():
    head = np.array(Image.open(OUT / 'head-se.png').convert('RGBA'))
    idle = np.array(Image.open(OUT / 'idle-se.png').convert('RGBA'))
    changed = 0
    for (x, y), was in OLD:
        now = '%02x%02x%02x' % tuple(head[y, x, :3])
        if now == WHITE: head[y, x, :3] = idle[y, x, :3] = rgb(was); changed += 1
    for (x, y), old in LIGHTS:
        assert head[y, x, 3] == 255 and idle[y, x, 3] == 255, (x, y)
        now = '%02x%02x%02x' % tuple(head[y, x, :3])
        if now == WHITE: continue
        assert now == old, (x, y, now)
        head[y, x, :3] = idle[y, x, :3] = rgb(WHITE); changed += 1
    Image.fromarray(head).save(OUT / 'head-se.png')
    Image.fromarray(idle).save(OUT / 'idle-se.png')
    info = {'white': WHITE, 'pixels': [{'x': x, 'y': y, 'was': h} for (x, y), h in LIGHTS],
            'old': [{'x': x, 'y': y, 'restored': h} for (x, y), h in OLD], 'changed': changed}
    (HERE / 'eyelight.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__':
    eyelight()
