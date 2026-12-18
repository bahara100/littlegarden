"""Anis: Star idle V1, step 7: a white catchlight in each eye (user: “아니스랑 네온 눈동자에 하얀점 하나 찍어서 눈에
생기가 돌게 해줘. 죽은 눈동자처럼 되있네 얘네는.”). The shrink kept the brown and gold iris but no white in it,
so the eyes looked flat next to Scarlet's and Rapunzel's. Scarlet has one white pixel in each iris, upper part,
right of centre (light from the upper right). Three spots were shown on the front head layer, one pixel per
eye in the palette's white f9f5f5 (the whites of the eyes): 1 upper right of the iris, 2 one row higher, 3 upper
left. Candidate 1 went in first; the user then picked “아니스는 3번”: the second iris row, the iris's 2nd column,
(54,63) and (67,63). OLD lists candidate 1, which this turns back into the iris colour. The back view has no
face, and pack.py prepare redoes the SW mirror. Runs after mouth.py; running it again changes nothing. Writes
eyelight.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WHITE = 'f9f5f5'
LIGHTS = [((54, 63), 'b97a3d'), ((67, 63), '774331')]   # (x, y), the iris colour it replaces
OLD = [((55, 63), '774331'), ((69, 63), 'b97a3d')]      # candidate 1, back to its iris colour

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
