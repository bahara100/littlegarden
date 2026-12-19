"""Mica: Snow Buddy idle V1, step 5: close the outer outline where taking out rows and columns opened it, and make
the mouth readable at game size. The silhouette is not changed.
  Outline: where a diagonal outline loses a step, a lighter pixel behind it touches the outside. If it is one of the
  inner colours of the hair, the green cloth, the red sash or the bucket (LINE) and sits next to an inner pixel, it
  takes the outline colour the sheet draws around that material. The raised finger, the socks and the apron frill
  have light edges in the sheet itself and are left as drawn.
  Mouth: the sheet's small “ω” smile, same shape, one shade darker, as on the other characters.
Writes idle/head/body-{se,ne}.png back and clean.json."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
LINE = {'39222c': ('654c48', '614546', '624236', '906d65', '7f625a', '52383c', '442c32'),   # hair
        '282a2e': ('45564e', '5c7166', '759087'),                                          # green cloth
        '4f202b': ('a54040', '8c3539', '742c34'),                                          # red sash
        '553030': ('906449', 'b1845b', 'c89a69', 'dbac72', '9b754f', '7c543e')}            # bucket
MOUTH = {(67, 70): 'b47268', (72, 70): 'b47268', (68, 71): 'cf8c7e', (69, 71): 'dfa494', (71, 71): 'cf8c7e'}

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)
def hx(p): return '%02x%02x%02x' % tuple(int(v) for v in p[:3])

def clean(d):
    H, B = [np.array(Image.open(OUT / f'{n}-{d}.png').convert('RGBA')) for n in ('head', 'body')]
    pal = set(json.loads((HERE / 'palette.json').read_text(encoding='utf8'))['colours'])
    to = {c: line for line, cs in LINE.items() for c in cs}
    assert set(to) | set(LINE) | set(MOUTH.values()) <= pal, (set(to) | set(LINE) | set(MOUTH.values())) - pal
    m = (H[..., 3] > 0) | (B[..., 3] > 0)
    lab, _ = ndimage.label(~m); outside = lab == lab[0, 0]
    beside = ndimage.binary_dilation(m & ~ndimage.binary_dilation(~m))
    done = []
    for y, x in np.argwhere(m & ndimage.binary_dilation(outside) & beside):
        L = H if H[y, x, 3] else B; c = hx(L[y, x])
        if c in to: L[y, x, :3] = rgb(to[c]); done.append([int(x), int(y), c, to[c]])
    for (x, y), h in (MOUTH.items() if d == 'se' else ()):
        done.append([x, y, hx(H[y, x]), h]); H[y, x, :3] = rgb(h)
    idle = np.where(H[..., 3:] > 0, H, B)
    for n, im in (('idle', idle), ('head', H), ('body', B)): Image.fromarray(im).save(OUT / f'{n}-{d}.png')
    return done

if __name__ == '__main__':
    r = {d: clean(d) for d in ('se', 'ne')}
    (HERE / 'clean.json').write_text(json.dumps(r) + '\n', encoding='utf8', newline='\n')
    print({d: len(v) for d, v in r.items()})
