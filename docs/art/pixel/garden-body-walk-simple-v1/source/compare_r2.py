"""Round 2 beside round 1 at the game's walking pace (6 source pixels sideways per 1/6 s), the ground sliding past below.
Writes ../compare-r2.gif."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent; ART = OUT.parent
font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17)
W, H, Z, TICKS = 96, 104, 3, 24          # 24 ticks of 2 source pixels = one loop of everything
COLS = [('아니스: 지금 걷기', 'anis-star-walk-96-v1', 3), ('아니스: 다듬기 전', 'anis-star-walk-simple-96-v1/before-r2', 2),
        ('아니스: 다듬은 뒤', 'anis-star-walk-simple-96-v1', 2), ('누아르: 다듬기 전', 'noir-heukmyo-walk-simple-96-v1/before-r2', 2),
        ('누아르: 다듬은 뒤', 'noir-heukmyo-walk-simple-96-v1', 2)]
cut = lambda p, i: Image.open(p).convert('RGBA').crop((i * 128 + 16, 14, i * 128 + 16 + W, 14 + H))

def ground(dx, dy):
    y, x = np.mgrid[0:H, 0:W]; u, v = x - dx, y - dy
    a, b = np.floor((u + 2 * v) / 24).astype(int), np.floor((u - 2 * v) / 24).astype(int)
    return np.where(((a + b) % 2 == 0)[..., None], (150, 186, 132), (139, 175, 122)).astype(np.uint8)

pics = []
for t in range(TICKS):
    s = Image.new('RGB', (len(COLS) * W * Z, 2 * H * Z + 28), (235, 240, 230)); d = ImageDraw.Draw(s)
    for c, (name, folder, hold) in enumerate(COLS):
        d.text((c * W * Z + 10, 2), name, fill='black', font=font)
        for r, k in enumerate(('se', 'ne')):
            g = Image.fromarray(ground(-2 * t, (-1 if k == 'se' else 1) * t)).convert('RGBA')
            g.alpha_composite(cut(ART / folder / f'walk-{k}.png', t // hold % 4))
            s.paste(g.convert('RGB').resize((W * Z, H * Z), 0), (c * W * Z, 28 + r * H * Z))
    pics.append(s)
pal = pics[0].quantize(192, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
q = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in pics]
q[0].save(OUT / 'compare-r2.gif', save_all=True, append_images=q[1:], duration=60, loop=0)
