"""Lay out existing Pixelorama exports for review. No sprite edits."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT.parent / 'rapi-redhood-walk-96-v1' / 'guide'
INFO = json.loads((GUIDE / 'frames.json').read_text(encoding='utf-8'))['frames']['ne']
PAPER, TILE, INK = '#f3f5f8', '#d6e0e8', '#29384d'


def caption(canvas, x, y, label, size=14):
    font = ImageFont.truetype('malgunbd.ttf', size)
    ImageDraw.Draw(canvas).text((x, y), label, font=font, fill=INK, anchor='mm')


def pair(i):
    return (Image.open(GUIDE / f'base-ne-{i}.png').convert('RGBA'),
            Image.open(ROOT / f'walk-ne-{i}.png').convert('RGBA'))


def put(board, xy, pic, scale):
    tile = Image.new('RGB', pic.size, TILE)
    tile.paste(pic, mask=pic.getchannel('A'))
    board.paste(tile.resize(tuple(n * scale for n in pic.size), Image.Resampling.NEAREST), xy)


def review():
    loop = []
    joints = Image.new('RGB', (1100, 580), PAPER)
    for i, info in enumerate(INFO, 1):
        frame = Image.new('RGB', (668, 282), PAPER)
        u, v = (i-1) % 2 * 544, (i-1) // 2 * 286
        caption(joints, u+274, v+20, f"{i}   {info['phase']}    ·    좌우 표시   /   아니스", 16)
        for j, pic in enumerate(pair(i)):
            label = ('베이스', '아니스')[j]
            caption(frame, 64 + 108*j, 82, '1×  ' + label)
            caption(frame, 338 + 212*j, 18, '2×  ' + label)
            put(frame, (12+108*j, 98), pic.crop((12, 0, 116, 120)), 1)
            put(frame, (234+212*j, 34), pic.crop((12, 0, 116, 120)), 2)
            if j == 0:
                pic = Image.open(GUIDE / f'limbs-ne-{i}.png').convert('RGBA')
            put(joints, (12+266*j+u, 38+v), pic.crop((40, 69, 92, 117)), 5)
        loop.append(frame)
    # 4 frames in 67 hundredths of a second. Preserve all original RGB swatches.
    colors = sorted({rgb for im in loop for _, rgb in im.getcolors(1 << 20)})
    table = Image.new('P', (1, 1))
    # Quantize the antialiased caption colors separately from sprite colors.
    solid = sorted({rgb for im in loop for _, rgb in im.crop((234,34,658,274)).getcolors(256)})
    labels = [rgb for rgb in colors if rgb not in solid]
    palette = solid + labels[::max(1, (len(labels) + 255 - len(solid)) // (256 - len(solid)))]
    table.putpalette([ch for rgb in palette for ch in rgb])
    # Direct indexing keeps close shades distinct, including the sole shading.
    lut = {rgb: i for i, rgb in enumerate(palette)}
    for rgb in colors:
        if rgb not in lut:
            lut[rgb] = min(range(len(palette)), key=lambda k: sum((a-b)**2 for a,b in zip(rgb,palette[k])))
    indexed = []
    for im in loop:
        dst = Image.new('P', im.size)
        dst.putpalette(table.getpalette())
        dst.putdata([lut[im.getpixel((x,y))] for y in range(im.height) for x in range(im.width)])
        indexed.append(dst)
    indexed[0].save(ROOT / 'walk-ne.gif', save_all=True, append_images=indexed[1:],
                    duration=[170, 160, 170, 170], loop=0, optimize=False, disposal=1)
    joints.save(ROOT / 'joints-ne-5x.png')


if __name__ == '__main__':
    review()
