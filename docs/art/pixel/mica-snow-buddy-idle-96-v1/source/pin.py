"""Mica: Snow Buddy idle V1, step 6: the round gold pin on the back view (asked for by the user, 2026-12-19).
The sheet draws the pin on the character's right side of the headband in the front view and leaves it out of the
back view, where that side is in sight too. The front pin's own pixels (gold and dark rim, ROW: first and last
column of each row) are copied unchanged onto the headband of the back view: same size, same rows, moved DX columns so
that it sits on the band. Nothing else changes and the silhouette stays. Writes head-ne.png, idle-ne.png, pin.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
DX = 27
ROW = {39: (51, 55), 40: (49, 57), 41: (48, 58), 42: (48, 58), 43: (47, 58), 44: (47, 58), 45: (47, 58), 46: (47, 58),
       47: (47, 58), 48: (48, 57), 49: (49, 55), 50: (50, 54)}

def load(n): return np.array(Image.open(OUT / f'{n}.png').convert('RGBA'))

def main():
    front, head, idle = load('head-se'), load('head-ne'), load('idle-ne')
    for y, (a, b) in ROW.items():
        src = front[y, a:b + 1]; at = slice(a + DX, b + DX + 1)
        assert (src[:, 3] == 255).all() and (head[y, at, 3] == 255).all()
        head[y, at] = src; idle[y, at] = src
    for n, a in (('head-ne', head), ('idle-ne', idle)): Image.fromarray(a).save(OUT / f'{n}.png')
    n = sum(b - a + 1 for a, b in ROW.values())
    (HERE / 'pin.json').write_text(json.dumps({'from': 'head-se', 'dx': DX, 'rows': ROW, 'pixels': n}) + '\n', encoding='utf8', newline='\n')
    print(n, 'pixels')

if __name__ == '__main__': main()
