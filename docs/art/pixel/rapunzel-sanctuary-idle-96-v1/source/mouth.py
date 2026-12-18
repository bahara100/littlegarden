"""Rapunzel: Sanctuary idle V1, step 5: put back the 1-pixel face marks the 0.77 shrink lost (the rule after
Anis and Rapi: “새 캐릭터를 줄일 때는 입·볼터치 같은 1칸짜리 얼굴 표시가 남았는지 확인한다”).
  Mouth: the sheet draws a small cat smile, an “ω” six cells wide (quant-se row 61: b67770 at x45 and
  c39783 at x50; row 62: f4c5b5 at x47 and x49). The vote shrink turned it all into skin. Mapped through
  build.py (anchor 46.5,67 -> 64,74, scale 0.7692, dx 4) it sits at x67-71, rows 69-70, between the eyes
  (inner ends x63 and x74) and halfway from the eyes (row 65) to the chin (row 74), as MOUTH_SHAPES.md asks.
  Same shape, one shade darker (in the sheet's own faint colours it is nearly invisible at game size):
        d . . . d       row 69: b67770 at x67 and x71
        . l . l .       row 70: c39783 at x68 and x70
  Tried next to it: the sheet's own colours, a 4-pixel cup smile and Scarlet's 2-dot mouth
  (mouth-candidates.png); the darker ω keeps the sheet's look and still reads.
  Blush: the sheet has one f6ab9b dot on the left cheek and two on the right; after the shrink the left one
  was gone and the right kept one. Both are put back where they map: (61,67) and (77,66).
Front head layer only (the back view has no face); pack.py prepare redoes the SW mirror. Runs after
clean.py; running it again changes nothing. Writes mouth.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
MARKS = [((67, 69), 'b67770'), ((71, 69), 'b67770'), ((68, 70), 'c39783'), ((70, 70), 'c39783'),
         ((61, 67), 'f6ab9b'), ((77, 66), 'f6ab9b')]
SKIN = {'fbe6d4', 'f4c5b5'}

def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def mouth():
    head = np.array(Image.open(OUT / 'head-se.png').convert('RGBA'))
    idle = np.array(Image.open(OUT / 'idle-se.png').convert('RGBA'))
    changed = 0
    for (x, y), h in MARKS:
        assert head[y, x, 3] == 255 and idle[y, x, 3] == 255, (x, y)
        now = '%02x%02x%02x' % tuple(head[y, x, :3])
        if now == h: continue
        assert now in SKIN, (x, y, now)
        head[y, x, :3] = idle[y, x, :3] = rgb(h); changed += 1
    Image.fromarray(head).save(OUT / 'head-se.png')
    Image.fromarray(idle).save(OUT / 'idle-se.png')
    info = {'pixels': [{'x': x, 'y': y, 'colour': h} for (x, y), h in MARKS], 'skin': sorted(SKIN), 'changed': changed}
    (HERE / 'mouth.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__':
    mouth()
