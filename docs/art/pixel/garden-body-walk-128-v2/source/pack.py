"""128px walk base V2, step 3 and 5.
  py pack.py prepare STAGE  - SW/NW mirrors of base, test and every layer; layer PNGs for publish.gd
  py pack.py check STAGE    - after publish.gd: .pxo cels equal the staged layers, mirrors, alpha,
                              palette, soles and neck; protected sources unchanged; sheets, GIFs,
                              joint comparison."""
import json, sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1]
ART = OUT.parent
V1 = ART / 'garden-body-walk-128-v1'
SPEC = json.loads((OUT / 'frames.json').read_text(encoding='utf-8'))
DIRS = {'se': 'se', 'ne': 'ne', 'sw': 'se', 'nw': 'ne'}
SRC = {'se': [ART / f'garden-body-walk-se-v20/frame-{n}.png' for n in range(1, 5)],
       'ne': [ART / f'garden-body-walk-ne-v8/manual-edit-2026-10-18/user_000{n}.png' for n in range(4)]}

def img(p): return Image.open(p).convert('RGBA')
def arr(p): return np.array(img(p))
def flip(im): return ImageOps.mirror(im)

def prepare(stage):
    for d, s in DIRS.items():
        for n in range(1, 5):
            base = img(OUT / f'base-{s}-{n}.png')
            raw = img(OUT / 'raw-scaled' / f'{s}-{n}.png')
            test = img(OUT / f'test-{s}-{n}.png')
            if d != s:
                base, raw, test = flip(base), flip(raw), flip(test)
                base.save(OUT / f'base-{d}-{n}.png'); test.save(OUT / f'test-{d}-{n}.png')
                for i in range(1, 9):
                    flip(img(stage / f'{s}-{n}-{i}.png')).save(stage / f'{d}-{n}-{i}.png')
            base.save(stage / f'base-{d}-{n}-1.png'); raw.save(stage / f'base-{d}-{n}-2.png')
    print('prepared')

def cels(pxo, n, count):
    with ZipFile(pxo) as z:
        return [np.frombuffer(z.read(f'image_data/frames/{n}/layer_{j + 1}'), np.uint8).reshape(128, 128, 4)
                for j in range(count)]

def sheet(frames, path):
    s = Image.new('RGBA', (512, 128)); [s.alpha_composite(f, (i * 128, 0)) for i, f in enumerate(frames)]; s.save(path)

def gif(frames, path):
    pal = []
    for f in frames:
        bg = Image.new('RGBA', f.size, (0, 0, 0, 0)); bg.alpha_composite(f)
        q = bg.convert('RGB').quantize(255, dither=Image.Dither.NONE)
        p = Image.new('P', f.size, 255); p.putpalette(q.getpalette()[:765] + [0, 0, 0])
        p.paste(q, mask=Image.fromarray((np.array(f)[..., 3] > 0).astype(np.uint8) * 255))
        pal.append(p)
    pal[0].save(path, save_all=True, append_images=pal[1:], loop=0, transparency=255, disposal=2,
                duration=[170, 160, 170, 170])

def check(stage):
    report = {'frames': {}}
    palette = {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in json.loads((ART / 'garden-body-walk-se-v20/palette.json').read_text())}
    for d, s in DIRS.items():
        b = cels(OUT / f'base-{d}.pxo', 1, 2)  # frame 1 exists check below per frame
        for n in range(1, 5):
            base = arr(OUT / f'base-{d}-{n}.png')
            assert set(np.unique(base[..., 3])) <= {0, 255}
            cols = {tuple(c) for c in base[base[..., 3] > 0][:, :3]}
            assert cols <= palette, (d, n, cols - palette)
            bc = cels(OUT / f'base-{d}.pxo', n, 2)
            assert (bc[0] == base).all() and (bc[1] == arr(stage / f'base-{d}-{n}-2.png')).all(), (d, n, 'base pxo')
            tc = cels(OUT / f'test-{d}.pxo', n, 8)
            comp = Image.new('RGBA', (128, 128))
            for i in range(8):
                assert (tc[i] == arr(stage / f'{d}-{n}-{i + 1}.png')).all(), (d, n, i, 'test pxo')
                comp.alpha_composite(Image.fromarray(tc[i]))
            assert (np.array(comp) == arr(OUT / f'test-{d}-{n}.png')).all(), (d, n, 'test composite')
            assert (tc[0] == base).all()
            if d != s:
                assert (base == arr(OUT / f'base-{s}-{n}.png')[:, ::-1]).all(), (d, n, 'mirror')
            f = SPEC['frames'][s][n - 1]
            lowest = int(np.nonzero(base[..., 3].any(1))[0].max())
            assert lowest == f['lowest'], (d, n, lowest)
            src = np.array(img(SRC[s][n - 1]))
            report['frames'][f'{d}{n}'] = {'lowest': lowest, 'opaque': int((base[..., 3] > 0).sum()),
                                           'thinnedFromRaw': int((base != (arr(OUT / 'raw-scaled' / f'{s}-{n}.png') if d == s else arr(OUT / 'raw-scaled' / f'{s}-{n}.png')[:, ::-1])).any(2).sum())}
    pres = json.loads((V1 / 'preserved.json').read_text(encoding='utf-8'))
    items = pres['files'] if isinstance(pres, dict) and 'files' in pres else pres
    changed = []
    root = ART.parents[2]
    for rel, digest in (items.items() if isinstance(items, dict) else [(i['path'], i['sha256']) for i in items]):
        p = root / rel
        if sha256(p.read_bytes()).hexdigest() != digest: changed.append(rel)
    assert not changed, changed[:5]
    report['preservedUnchanged'] = len(items)
    for d in DIRS:
        for kind in ('base', 'test'):
            frames = [img(OUT / f'{kind}-{d}-{n}.png') for n in range(1, 5)]
            sheet(frames, OUT / f'{kind}-{d}.png'); gif(frames, OUT / f'{kind}-{d}.gif')
    joints()
    (OUT / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(report)[:300])

def joints():
    """Rule 6: neck, shoulder, hip and thigh joints, same frame, 96px original vs V2, 5x."""
    font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 16)
    Z = 5
    cells = []
    for s in ('se', 'ne'):
        size, (ox, oy) = (115, (4, 8)) if s == 'se' else (98, (16, 22))
        for n in range(1, 5):
            v2 = img(OUT / f'base-{s}-{n}.png').crop((38, 62, 92, 102))
            # same window in source pixels, drawn at the same on-screen size
            k = 96 / size
            box = tuple(int(round(v)) for v in ((38 - ox) * k, (62 - oy) * k, (92 - ox) * k, (102 - oy) * k))
            o = img(SRC[s][n - 1]).crop(box)
            pair = Image.new('RGBA', (2 * 54 * Z + 20, 40 * Z + 26), (255, 255, 255, 255))
            dr = ImageDraw.Draw(pair)
            dr.text((4, 2), f'{s.upper()} {n}   96px 원본  /  128px V2', fill=(20, 40, 40), font=font)
            for i, im in enumerate((o, v2)):
                bg = Image.new('RGBA', im.size, (214, 232, 214, 255)); bg.alpha_composite(im)
                pair.paste(bg.resize((54 * Z, 40 * Z), Image.NEAREST), (i * (54 * Z + 20), 24))
            cells.append(pair)
    w, h = cells[0].size
    sheet = Image.new('RGBA', (2 * w + 20, 4 * h + 30), (237, 242, 241, 255))
    for i, c in enumerate(cells):
        sheet.paste(c, ((i // 4) * (w + 20), (i % 4) * (h + 10)))
    sheet.save(OUT / 'joint-comparison.png')

if __name__ == '__main__':
    stage = Path(sys.argv[2])
    {'prepare': prepare, 'check': check}[sys.argv[1]](stage)
