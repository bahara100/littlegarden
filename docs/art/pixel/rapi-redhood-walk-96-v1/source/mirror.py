"""SW = SE, NW = NE: flip every 128px frame left to right. No pixel is redrawn.
Also lays the four directions out in walk-four.png. Run after the SE/NE exports change."""
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
four = Image.new('RGBA', (512, 512))
for row, (d, src) in enumerate((('se', 'se'), ('sw', 'se'), ('ne', 'ne'), ('nw', 'ne'))):
    sheet = Image.new('RGBA', (512, 128))
    for n in range(1, 5):
        im = Image.open(ROOT / f'walk-{src}-{n}.png').convert('RGBA')
        if d != src:
            im = ImageOps.mirror(im)
            im.save(ROOT / f'walk-{d}-{n}.png')
        sheet.paste(im, (128 * (n - 1), 0))
    if d != src:
        sheet.save(ROOT / f'walk-{d}.png')
    four.paste(sheet, (0, 128 * row))
four.save(ROOT / 'walk-four.png')
