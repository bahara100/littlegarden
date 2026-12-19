"""Mica and Blanc from the front and the back, large, and below all four new friends with the simple walk side by side, at the
game's walking pace (6 source pixels sideways per 1/6 s, 9 frames/s), the ground sliding past. Writes ../together.gif."""
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent
ART = OUT.parent
NEW = ['ludmilla-winter-owner', 'mica-snow-buddy', 'blanc-baekmyo', 'noir-heukmyo']
W, H, TICKS, HOLD = 92, 98, 24, 2
cut = {(n, k): [Image.open(ART / f'{n}-walk-simple-96-v1/walk-{k}.png').convert('RGBA').crop((i * 128 + x0, 20, i * 128 + x0 + W, 20 + H)) for i in range(4)]
       for n in NEW for k, x0 in (('se', 17), ('ne', 19))}

def strip(cells, t, sy, zoom):
    w = W * len(cells); y, x = np.mgrid[0:H, 0:w]; u, v = x + 2 * t, y + sy * t
    a, b = np.floor((u + 2 * v) / 24).astype(int), np.floor((u - 2 * v) / 24).astype(int)
    g = Image.fromarray(np.where(((a + b) % 2 == 0)[..., None], (214, 224, 234), (198, 211, 225)).astype(np.uint8)).convert('RGBA')
    for c, key in enumerate(cells): g.alpha_composite(cut[key][t // HOLD % 4], (c * W, 0))
    return g.convert('RGB').resize((w * zoom, H * zoom), 0)

pics = []
for t in range(TICKS):
    s = Image.new('RGB', (W * 16, H * 8 + 8), (235, 240, 245))
    for r, (k, sy) in enumerate((('se', 1), ('ne', -1))):
        s.paste(strip([(NEW[1], k), (NEW[2], k)], t, sy, 4), (r * W * 8, 0))
        s.paste(strip([(n, k) for n in NEW], t, sy, 2), (r * W * 8, H * 4 + 8))
    pics.append(s.crop((0, 0, W * 16, H * 6 + 8)))
pal = pics[0].quantize(240, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
q = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in pics]
q[0].save(OUT / 'together.gif', save_all=True, append_images=q[1:], duration=60, loop=0)
