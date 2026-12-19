"""Moving comparison at the game's walking pace (6 source pixels sideways per 1/6 s), the ground sliding past below:
Rapi's walk in the present style, Noir's simple walk at the same 6 frames/s, the simple walk at 9 frames/s. Writes ../compare.gif."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent
OLD = OUT.parent / 'rapi-redhood-walk-96-v1'
font = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 19)
cut = lambda p: [Image.open(p).convert('RGBA').crop((i * 128 + 14, 14, i * 128 + 114, 118)) for i in range(4)]
W, H, Z, TICKS = 100, 104, 4, 24         # 24 ticks of 2 source pixels = one loop of everything
COLS = [('라피: 지금 방식 (1초 6장)', OLD, 3), ('누아르: 간단한 방식 (1초 6장)', OUT, 3), ('누아르: 간단한 방식 (1초 9장)', OUT, 2)]

def ground(dx, dy):
    y, x = np.mgrid[0:H, 0:W]; u, v = x - dx, y - dy
    a, b = np.floor((u + 2 * v) / 24).astype(int), np.floor((u - 2 * v) / 24).astype(int)
    return np.where(((a + b) % 2 == 0)[..., None], (150, 186, 132), (139, 175, 122)).astype(np.uint8)

pics = []
for t in range(TICKS):
    s = Image.new('RGB', (len(COLS) * W * Z, 2 * H * Z + 30), (235, 240, 230)); d = ImageDraw.Draw(s)
    for c, (name, folder, hold) in enumerate(COLS):
        d.text((c * W * Z + 10, 2), name, fill='black', font=font)
        for r, k in enumerate(('se', 'ne')):
            g = Image.fromarray(ground(-2 * t, (-1 if k == 'se' else 1) * t)).convert('RGBA')
            f = cut(folder / f'walk-{k}.png')[t // hold % 4]
            g.alpha_composite(f)
            s.paste(g.convert('RGB').resize((W * Z, H * Z), 0), (c * W * Z, 30 + r * H * Z))
    pics.append(s)
pal = pics[0].quantize(128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
q = [p.quantize(palette=pal, dither=Image.Dither.NONE) for p in pics]
q[0].save(OUT / 'compare.gif', save_all=True, append_images=q[1:], duration=60, loop=0)
