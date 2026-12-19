"""Ludmilla's simple walk at the game's walking pace (6 source pixels sideways per 1/6 s, 9 frames/s), the ground sliding past:
front and back large, all four directions at twice the size below. Writes ../preview.gif."""
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent
W, H, Z, TICKS, HOLD = 90, 100, 5, 24, 2      # one tick = 2 source pixels of ground, a drawing stays for two
VIEWS = {'se': (1, 1), 'ne': (1, -1), 'sw': (-1, 1), 'nw': (-1, -1)}
cut = {k: [Image.open(OUT / f'walk-{k}.png').convert('RGBA').crop((i * 128 + 19, 22, i * 128 + 19 + W, 22 + H)) for i in range(4)] for k in VIEWS}

def scene(k, t):
    y, x = np.mgrid[0:H, 0:W]; sx, sy = VIEWS[k]; u, v = x + sx * 2 * t, y + sy * t
    a, b = np.floor((u + 2 * v) / 24).astype(int), np.floor((u - 2 * v) / 24).astype(int)
    g = Image.fromarray(np.where(((a + b) % 2 == 0)[..., None], (214, 224, 234), (198, 211, 225)).astype(np.uint8)).convert('RGBA')
    g.alpha_composite(cut[k][t // HOLD % 4]); return g.convert('RGB')

pics = []
for t in range(TICKS):
    s = Image.new('RGB', (2 * W * Z, H * Z + H * 2 + 10), (235, 240, 245))
    for c, k in enumerate(('se', 'ne')): s.paste(scene(k, t).resize((W * Z, H * Z), 0), (c * W * Z, 0))
    for c, k in enumerate(VIEWS): s.paste(scene(k, t).resize((W * 2, H * 2), 0), (c * (W * 2 + 60), H * Z + 10))
    pics.append(s)
pal = pics[0].quantize(224, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
q = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in pics]
q[0].save(OUT / 'preview.gif', save_all=True, append_images=q[1:], duration=60, loop=0)
