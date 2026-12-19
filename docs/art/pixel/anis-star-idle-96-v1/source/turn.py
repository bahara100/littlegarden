"""Anis: Star idle V1, step 8: the front drawing really faces the lower RIGHT (user: “정지가 바라보는 자세는 SW인데
걷기 방향은 SE라서 방향이 안맞는 상태에서 만들었잖아”). The Gemini front view looks to the screen left (SW), but the
steps before this one saved it as idle-se, so the game showed her looking away from where she walked. Nothing is
redrawn: the front head, body and idle are mirrored (x -> 127 - x) and moved DX columns, where the legs overlap
the 96px base legs best (0.736; 0.723 before the turn). pack.py prepare then makes SW from it. The back view
already faces the upper right (NE). As with every mirrored view, one-sided things change sides: facing SE the
striped sleeve, pouch, side ponytail and earring are on her right, the hair clip on her left.
Which way a front drawing faces: the middle of the face is on that side of the middle of the hair. Running this
again changes nothing. Also puts the turned layers in the front .pxo (cels 2 and 3 and the preview)."""
import io, json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
DX = 3

def arr(name): return np.array(Image.open(OUT / name).convert('RGBA'))
def facing(a):
    """Columns between the middle of the face and the middle of the hair; above 0 = looks to the screen right."""
    r, g, b, al = (a[..., i].astype(int) for i in range(4))
    skin = (al > 0) & (r > 235) & (g > 195) & (b > 170) & (r - b > 15) & (r - b < 70)
    hair = np.nonzero((al > 0)[40:72])[1]
    return float(np.median(np.nonzero(skin[:75])[1]) - (hair.min() + hair.max()) / 2)

def turn():
    before = facing(arr('idle-se.png'))
    if before < 0:
        for n in ('idle', 'head', 'body'):
            a = arr(f'{n}-se.png')[:, ::-1]
            assert not a[:, 128 - DX:, 3].any()
            Image.fromarray(np.roll(a, DX, 1)).save(OUT / f'{n}-se.png')
    body, head = arr('body-se.png'), arr('head-se.png')
    path = OUT / 'anis-star-idle-96-se-v1.pxo'
    with ZipFile(path) as z: items = [(i, z.read(i)) for i in z.infolist()]
    shown = Image.fromarray(body); shown.alpha_composite(Image.fromarray(head))
    new = {'image_data/frames/1/layer_2': body.tobytes(), 'image_data/frames/1/layer_3': head.tobytes()}
    with ZipFile(path, 'w') as z:
        for i, data in items:
            if i.filename == 'preview.png':
                size = Image.open(io.BytesIO(data)).size; buf = io.BytesIO()
                shown.resize(size, Image.NEAREST).save(buf, 'PNG'); data = buf.getvalue()
            z.writestr(i, new.get(i.filename, data))
    info = {'turned': before < 0, 'dx': DX, 'faceFromHairCentre': {'before': before, 'now': facing(arr('idle-se.png'))}}
    if before < 0: (HERE / 'turn.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__':
    turn()
