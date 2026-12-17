"""Snow White idle on the 96px body, V1 step 2 (replaces the all-over shrink after the user said
“홍련이나 모모보다 넘 작은데”). Snow White's head was drawn small for her body: at 128px her head is
49px wide while the 128px base head is 58px. Shrinking everything to the 96px body therefore left a
40px head, far smaller than Momo (55-60px) and the 96px base head (49px).
Now the head and the hair hanging from it keep their original pixels (no scaling), and only the body
below the neck is shrunk to the 96px base (shrink.py). The head is moved by an integer offset so the
neck lands on the 96px base neck (rule 4). The hair below the neck is cut by hand-chosen boxes, checked
on 11x zooms: SE left hair x<=52 to row 79 and x<=44 to row 88 (the near glove is below/right of that),
SE right lock x>=71 to row 76; NE back hair x<=69 to row 83 and x<=48 to row 90."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from shrink import PLAN, shrink, OUT

HAIR = {  # (x_min, x_max, y_max) boxes below the neck row that belong to the head
    'se': [(0, 52, 79), (0, 44, 88), (71, 127, 76)],
    'ne': [(0, 69, 83), (0, 48, 90)],
}

def head_mask(src, d, neck_y):
    a = src[..., 3] > 0
    m = np.zeros_like(a)
    m[:neck_y] = a[:neck_y]
    for x0, x1, y1 in HAIR[d]:
        m[neck_y:y1 + 1, x0:x1 + 1] |= a[neck_y:y1 + 1, x0:x1 + 1]
    return m

def build():
    report = {}
    sizes = json.loads((OUT / 'source' / 'shrink.json').read_text(encoding='utf-8'))
    for d, p in PLAN.items():
        src = np.array(Image.open(p['src']).convert('RGBA'))
        s = sizes[d]
        body = shrink(src, s['scale'], (p['neck'][0] + 0.5, p['neck'][1]), (s['baseNeck'][0] + 0.5, s['baseNeck'][1]), detail=True)
        hm = head_mask(src, d, p['neck'][1])
        dx, dy = s['baseNeck'][0] - p['neck'][0], s['baseNeck'][1] - p['neck'][1]
        out = body.copy()
        ys, xs = np.nonzero(hm)
        out[ys + dy, xs + dx] = src[ys, xs]
        Image.fromarray(out).save(OUT / f'fit-{d}.png')
        a = out[..., 3] > 0
        yy, xx = np.nonzero(a)
        report[d] = {'headOffset': [int(dx), int(dy)], 'bodyScale': s['scale'], 'bbox': [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())]}
    (OUT / 'source' / 'fit.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(report)

if __name__ == '__main__':
    build()
