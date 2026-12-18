"""Snow White 96 V2 + a white catchlight in the left eye, for the game. After Anis and Neon (user: “아니스랑 네온
눈동자에 하얀점 하나 찍어서 눈에 생기가 돌게 해줘. 죽은 눈동자처럼 되있네 얘네는.”) the user asked for the same here
(“라푼젤하고 스노우화이트도 눈 반짝임 하자.”). Snow White's iris is small, brown on top and gold below; her white
pixels sit on the iris's left edge and read as the whites of the eyes. Three spots were shown (1 upper right of the
iris on the dark brown, 2 upper left, 3 one row lower on the right) and the user picked “1번으로 하되 둘다 왼쪽 눈에만
넣어보자”: candidate 1, the screen-left eye only, at (66,66) in the standing frame, in her white fffdfd.

The approved 96 V2 package (snow-white-{idle,walk,sit}-96-v2, by Codex) is locked by its own verify.py down to the
review boards and GIFs, so it stays as approved and this adds the dot on top: it reads the V2 front (SE) PNGs and
writes idle-se.png, walk-se.png (the 4-frame sheet) and sit-se.png here. The face in the walk and sit frames is the
standing face moved by a whole pixel, so the dot moves with it. tools/art/sync-snow-white-runtime.py copies these
three to the game and the back (NE) PNGs from V2; the game mirrors SE into SW. Each spot must still be the dark
brown 5c3b32, so a later change to the face stops this script instead of painting a dot in the wrong place. After
editing V2, run this, then the sync. Writes eyelight.json and before-after.png."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ART = HERE.parent
WHITE, WAS = 'fffdfd', '5c3b32'
DOT = (66, 66)                     # standing frame
# (V2 file, frame width, face shift per frame: walk 2 and 4 bob up one row)
POSES = {'idle-se.png': ('snow-white-idle-96-v2', [(0, 0)]),
         'walk-se.png': ('snow-white-walk-96-v2', [(0, 0), (0, -1), (0, 0), (0, -1)]),
         'sit-se.png': ('snow-white-sit-96-v2', [(0, 0)])}

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def hexat(a, x, y): return '%02x%02x%02x' % tuple(a[y, x, :3])

def eyelight():
    info = {'white': WHITE, 'was': WAS, 'standingDot': list(DOT), 'files': {}}
    shots = []
    for name, (folder, shifts) in POSES.items():
        src = np.array(Image.open(ART / folder / name).convert('RGBA'))
        assert src.shape == (128, 128 * len(shifts), 4), name
        out = src.copy(); dots = []
        for f, (dx, dy) in enumerate(shifts):
            x, y = 128 * f + DOT[0] + dx, DOT[1] + dy
            assert src[y, x, 3] == 255 and hexat(src, x, y) == WAS, (name, f, x, y, hexat(src, x, y))
            out[y, x, :3] = rgb(WHITE); dots.append([x, y])
        assert int((out != src).any(2).sum()) == len(shifts)
        Image.fromarray(out).save(HERE / name)
        info['files'][name] = {'source': f'docs/art/pixel/{folder}/{name}', 'dots': dots}
        shots.append((src[:, :128], out[:, :128]))
    # before/after of the standing face, 10x, on the review backdrop
    tiles = []
    for a in shots[0]:
        im = Image.fromarray(a).crop((54, 58, 86, 76))
        bg = Image.new('RGBA', im.size, (209, 221, 230, 255)); bg.alpha_composite(im)
        tiles.append(bg.resize((im.width * 10, im.height * 10), Image.NEAREST))
    board = Image.new('RGBA', (tiles[0].width * 2 + 10, tiles[0].height), (255, 255, 255, 255))
    board.paste(tiles[0], (0, 0)); board.paste(tiles[1], (tiles[0].width + 10, 0))
    board.save(HERE / 'before-after.png')
    (HERE / 'eyelight.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__':
    eyelight()
