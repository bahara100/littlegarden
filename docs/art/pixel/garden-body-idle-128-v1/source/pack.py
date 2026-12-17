"""128px idle base V1, steps 3-5.
  py pack.py prepare STAGE  - SW/NW mirrors of base, test and every layer; frames.json spec table
  py pack.py check STAGE    - after publish.gd: .pxo cels equal the staged layers, mirrors, alpha,
                              palette, soles; sources unchanged; sheet, joint comparison, verification."""
import json, sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1]
ART = OUT.parent
ROOT = ART.parents[2]
sys.path.insert(0, str(Path(__file__).parent))
DIRS = {'se': 'se', 'ne': 'ne', 'sw': 'se', 'nw': 'ne'}
SRC = {'se': ART / 'garden-body-base-v2' / 'base-idle-se.png',
       'ne': ART / 'garden-friends-base-walk-v2' / 'base-idle-ne.png'}
PLACE = json.loads((OUT / 'source' / 'placement.json').read_text(encoding='utf-8'))

def img(p): return Image.open(p).convert('RGBA')
def arr(p): return np.array(img(p))
def flip(im): return ImageOps.mirror(im)
def rel(p): return p.resolve().relative_to(ROOT).as_posix()

def centre(mask, row):
    xs = np.nonzero(mask[row])[0]
    return [int(round((xs.min() + xs.max()) / 2)), int(row)]

def spec():
    """Spec table (rule 2): character-side per limb, depth, root/tip, draw order, neck, soles."""
    from dress_idle import label
    frames = {}
    for d in ('se', 'ne'):
        base = arr(OUT / f'base-{d}.png')
        lab = label(base, d)
        parts = {}
        for name in ('왼팔', '오른팔', '왼다리', '오른다리'):
            m = lab == name
            ys = np.nonzero(m.any(1))[0]
            left = name.startswith('왼')
            parts[name] = {'screen': ('오른쪽' if d == 'se' else '왼쪽') if left else ('왼쪽' if d == 'se' else '오른쪽'),
                           'depth': '먼 쪽' if left else '가까운 쪽',
                           'root': centre(m, ys.min()), 'tip': centre(m, ys.max())}
        sole = base[..., 3] > 0
        lowest = int(np.nonzero(sole.any(1))[0].max())
        xs = np.nonzero(sole[lowest])[0]
        # neck: first row under the head where the skin narrows to the neck (<= 12px) at the walk's neck column
        from dress_idle import NECK_Y
        warm = (base[..., 0].astype(int) >= 200) & (base[..., 3] > 0)
        ny = NECK_Y[d] - 1
        frames[d] = {'phase': '서 있기', 'parts': parts,
                     'order': ['왼팔', '왼다리', '오른다리', '몸통·골반', '오른팔', '머리'],
                     'support': '양발', 'lowest': lowest, 'soleX': [int(xs.min()), int(xs.max())],
                     'neck': [{'se': 65, 'ne': 66}[d], ny], 'placement': PLACE[d],
                     'source': rel(SRC[d])}
    data = {'version': 1, 'status': '사용자 승인 전', 'size': [128, 128], 'frames': 1,
            'layers': ['베이스', '뒤쪽', '먼 팔다리 옷', '몸통 옷', '가까운 다리 옷', '가까운 팔 옷·장비', '머리', '앞쪽 가림'],
            'mirror': 'SW ← SE, NW ← NE. 전신과 기준점 x를 127−x로 반전한다. 화면 좌우만 바뀌며 캐릭터 기준 좌우, 가림 순서는 그대로다.',
            'coordinates': '왼쪽 위가 (0,0). root/tip은 그 팔다리 피부의 맨 위·맨 아래 행 가운데. 걷기 베이스 V2와 같은 배율(앞 115px, 뒤 몸 98px·뒤 머리 115px)과 같은 목 열(SE x65, NE x66), 발바닥 114행.',
            'directions': frames}
    (OUT / 'frames.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

def prepare(stage):
    spec()
    for d, s in DIRS.items():
        base, raw, test = img(OUT / f'base-{s}.png'), img(OUT / 'raw-scaled' / f'{s}.png'), img(OUT / f'test-{s}.png')
        if d != s:
            base, raw, test = flip(base), flip(raw), flip(test)
            base.save(OUT / f'base-{d}.png'); test.save(OUT / f'test-{d}.png')
            for i in range(1, 9):
                flip(img(stage / f'{s}-{i}.png')).save(stage / f'{d}-{i}.png')
        base.save(stage / f'base-{d}-1.png'); raw.save(stage / f'base-{d}-2.png')
    print('prepared')

def cels(pxo, count):
    with ZipFile(pxo) as z:
        return [np.frombuffer(z.read(f'image_data/frames/1/layer_{j + 1}'), np.uint8).reshape(128, 128, 4)
                for j in range(count)]

def check(stage):
    report = {'directions': {}}
    palette = {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in json.loads((ART / 'garden-body-walk-se-v20/palette.json').read_text())}
    palette |= {tuple(c[:3]) for c in np.array(img(SRC['se'])).reshape(-1, 4) if c[3]}
    for d, s in DIRS.items():
        base = arr(OUT / f'base-{d}.png')
        assert set(np.unique(base[..., 3])) <= {0, 255}
        src_cols = {tuple(c[:3]) for c in np.array(img(SRC[s])).reshape(-1, 4) if c[3]}
        cols = {tuple(c) for c in base[base[..., 3] > 0][:, :3]}
        assert cols <= src_cols, (d, 'colour not in its source')
        bc = cels(OUT / f'base-{d}.pxo', 2)
        assert (bc[0] == base).all() and (bc[1] == arr(stage / f'base-{d}-2.png')).all(), (d, 'base pxo')
        tc = cels(OUT / f'test-{d}.pxo', 8)
        comp = Image.new('RGBA', (128, 128))
        for i in range(8):
            assert (tc[i] == arr(stage / f'{d}-{i + 1}.png')).all(), (d, i, 'test pxo')
            comp.alpha_composite(Image.fromarray(tc[i]))
        assert (np.array(comp) == arr(OUT / f'test-{d}.png')).all(), (d, 'test composite')
        assert (tc[0] == base).all()
        if d != s:
            assert (base == arr(OUT / f'base-{s}.png')[:, ::-1]).all(), (d, 'mirror')
            assert (arr(OUT / f'test-{d}.png') == arr(OUT / f'test-{s}.png')[:, ::-1]).all(), (d, 'test mirror')
        lowest = int(np.nonzero(base[..., 3].any(1))[0].max())
        assert lowest == 114, (d, lowest)
        raw = arr(OUT / 'raw-scaled' / f'{s}.png')
        if d != s: raw = raw[:, ::-1]
        report['directions'][d] = {'lowest': lowest, 'opaque': int((base[..., 3] > 0).sum()),
                                   'changedFromRaw': int((base != raw).any(2).sum()), 'colours': len(cols)}
    # protected sources: the two 96px idles and the approved walk base V2 files
    protect = [SRC['se'], SRC['ne']] + sorted((ART / 'garden-body-walk-128-v2').glob('*.png')) + sorted((ART / 'garden-body-walk-128-v2').glob('*.pxo'))
    report['protected'] = {rel(p): sha256(p.read_bytes()).hexdigest() for p in protect}
    old = OUT / 'source' / 'protected-before.json'
    if not old.exists():
        old.write_text(json.dumps(report['protected'], indent=1) + '\n', encoding='utf-8')
    assert json.loads(old.read_text(encoding='utf-8')) == report['protected'], 'a protected source changed'
    sheet()
    joints()
    (OUT / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(report['directions']))

def sheet():
    s = Image.new('RGBA', (512, 256))
    for i, d in enumerate(('se', 'sw', 'ne', 'nw')):
        s.alpha_composite(img(OUT / f'base-{d}.png'), (i * 128, 0)); s.alpha_composite(img(OUT / f'test-{d}.png'), (i * 128, 128))
    s.save(OUT / 'idle-four.png')

def joints():
    """Rule 6: neck, shoulder, hip and thigh joints, 96px original vs 128px, 5x."""
    font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 16)
    Z, W, H = 5, 54, 46
    cells = []
    for s in ('se', 'ne'):
        size, (ox, oy) = PLACE[s]['size'], PLACE[s]['offset']
        x0, y0 = 38, 62
        v = img(OUT / f'base-{s}.png').crop((x0, y0, x0 + W, y0 + H))
        k = 96 / size
        box = tuple(int(round(t)) for t in ((x0 - ox) * k, (y0 - oy) * k, (x0 + W - ox) * k, (y0 + H - oy) * k))
        o = img(SRC[s]).crop(box)
        pair = Image.new('RGBA', (2 * W * Z + 20, H * Z + 26), (255, 255, 255, 255))
        ImageDraw.Draw(pair).text((4, 2), f'{s.upper()} 정지   96px 원본  /  128px', fill=(20, 40, 40), font=font)
        for i, im in enumerate((o, v)):
            bg = Image.new('RGBA', im.size, (214, 232, 214, 255)); bg.alpha_composite(im)
            pair.paste(bg.resize((W * Z, H * Z), Image.NEAREST), (i * (W * Z + 20), 24))
        cells.append(pair)
    w, h = cells[0].size
    out = Image.new('RGBA', (w, 2 * h + 10), (237, 242, 241, 255))
    for i, c in enumerate(cells):
        out.paste(c, (0, i * (h + 10)))
    out.save(OUT / 'joint-comparison.png')

if __name__ == '__main__':
    {'prepare': prepare, 'check': check}[sys.argv[1]](Path(sys.argv[2]))
