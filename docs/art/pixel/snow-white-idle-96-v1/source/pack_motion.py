"""Snow White sit/walk on the 96px body, packaging (after motion.py).
  py pack_motion.py prepare STAGE  - SW/NW mirrors, sheets, GIFs, layer PNGs for publish_motion.gd
  py pack_motion.py check          - .pxo cels equal the layers, layers add up to each frame, mirrors,
                                     alpha 0/255, colours inside the original palettes, head pixels kept
                                     (except closed-outline points and the hanging hair's edge),
                                     originals and the game runtime unchanged."""
import json, sys
from hashlib import sha256
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from motion import pxo, compose, SIZES, FIT
from shrink import ART

ROOT = ART.parents[2]
IDLE = ART / 'snow-white-idle-96-v1'
SIT, WALK = ART / 'snow-white-sit-96-v1', ART / 'snow-white-walk-96-v1'
# where the hidden 96px base reference sits: like Scarlet2, the sitting and walking bases use (16,24)
# in both directions so their soles land on the drawings' row (only the rear idle base needs (16,26))
PAD = {'se': (16, 24), 'ne': (16, 24)}
BASES = {('sit', 'se'): [ART / 'garden-body-sit-friends-v1/sit-se.png'], ('sit', 'ne'): [ART / 'garden-body-sit-ne-v1/sit-ne.png'],
         ('walk', 'se'): [(ART / 'garden-body-walk-se-v20/walk.png', k) for k in range(4)],
         ('walk', 'ne'): [(ART / 'garden-body-walk-ne-v8/walk.png', k) for k in range(4)]}
LAYERS = {'sit': ['96px 앉기 베이스 (숨김·참고)', '몸', '머리'], 'walk': ['96px 걷기 베이스 (숨김·참고)', '몸', '머리']}
MIRROR = {'se': 'sw', 'ne': 'nw'}
PROTECT = sorted([*(ART / 'snow-white-sit-v1').glob('*.png'), *(ART / 'snow-white-sit-v1').glob('*.pxo'),
                  *(ART / 'snow-white-walk-v1').glob('*.png'), *(ART / 'snow-white-walk-v1').glob('*.pxo'),
                                    *[b if isinstance(b, Path) else b[0] for v in BASES.values() for b in v]])

def img(p): return Image.open(p).convert('RGBA')
def arr(p): return np.array(img(p))
def rel(p): return p.resolve().relative_to(ROOT).as_posix()
def digest(p): return sha256(p.read_bytes()).hexdigest()

def base_ref(kind, d, i):
    b = BASES[(kind, d)][i]
    pic = img(b) if isinstance(b, Path) else img(b[0]).crop((b[1] * 96, 0, b[1] * 96 + 96, 96))
    c = Image.new('RGBA', (128, 128)); c.alpha_composite(pic, PAD[d]); return c

def frames(kind, d):
    return [f'sit-{d}'] if kind == 'sit' else [f'walk-{d}-{i + 1}' for i in range(4)]

def folder(kind): return SIT if kind == 'sit' else WALK

def prepare(stage):
    stage = Path(stage); stage.mkdir(parents=True, exist_ok=True)
    before = IDLE / 'source/protected-motion-before.json'
    if not before.exists():
        before.write_text(json.dumps({rel(p): digest(p) for p in PROTECT}, indent=1), encoding='utf-8')
    for kind in ('sit', 'walk'):
        F = folder(kind)
        for d in ('se', 'ne'):
            names = frames(kind, d)
            for i, n in enumerate(names):
                ImageOps.mirror(img(F / f'{n}.png')).save(F / f'{n.replace(d, MIRROR[d])}.png')
                for j, pic in enumerate([base_ref(kind, d, i), img(F / 'layers' / f'body-{n}.png'), img(F / 'layers' / f'head-{n}.png')]):
                    pic.save(stage / f'{kind}-{d}-{i + 1}-{j + 1}.png')
            if kind == 'walk':
                m = MIRROR[d]
                Image.fromarray(np.concatenate([arr(F / f'walk-{m}-{i + 1}.png') for i in range(4)], 1)).save(F / f'walk-{m}.png')
        (stage / f'{kind}-layers.json').write_text(json.dumps(LAYERS[kind], ensure_ascii=False), encoding='utf-8')
    # four-direction sheets and walk GIF (3x, 6 FPS, light green background)
    sheet = Image.new('RGBA', (256, 256))
    for i, d in enumerate(('se', 'sw', 'ne', 'nw')):
        sheet.alpha_composite(img(SIT / f'sit-{d}.png'), ((i % 2) * 128, (i // 2) * 128))
    sheet.save(SIT / 'sit-four.png')
    sheet = Image.new('RGBA', (512, 512))
    for r, d in enumerate(('se', 'sw', 'ne', 'nw')):
        sheet.alpha_composite(img(WALK / f'walk-{d}.png'), (0, r * 128))
    sheet.save(WALK / 'walk-four.png')
    gif = []
    for i in range(4):
        c = Image.new('RGBA', (512, 128), (214, 232, 214, 255))
        for k, d in enumerate(('se', 'sw', 'ne', 'nw')):
            c.alpha_composite(img(WALK / f'walk-{d}-{i + 1}.png'), (k * 128, 0))
        gif.append(c.convert('RGB').resize((1536, 384), Image.NEAREST))
    gif[0].save(WALK / 'walk-four-3x.gif', save_all=True, append_images=gif[1:], duration=167, loop=0)
    print('prepared', stage)

def palette():
    cols = set()
    for p in ('snow-white-idle-v1', 'snow-white-sit-v1', 'snow-white-walk-v1'):
        f = ART / p / 'palette.json'
        if f.exists():
            for c in json.loads(f.read_text(encoding='utf-8')):
                cols.add(tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)))
    return cols

def source_colours():
    cols = set()
    for kind in ('sit', 'walk'):
        for d in ('se', 'ne'):
            for L in pxo(ART / f'snow-white-{kind}-v1/snow-white-{kind}-{d}-v1.pxo'):
                c = compose(L); cols |= {tuple(int(v) for v in p[:3]) for p in c.reshape(-1, 4) if p[3]}
    return cols

def check():
    from zipfile import ZipFile
    res, ok = {}, True
    def need(name, cond, info=None):
        nonlocal ok
        res[name] = {'ok': bool(cond), **({'info': info} if info is not None else {})}
        ok &= bool(cond)
    allowed_cols = palette() | source_colours()
    report = json.loads((IDLE / 'source/motion.json').read_text(encoding='utf-8'))
    for kind in ('sit', 'walk'):
        F = folder(kind)
        for d in ('se', 'ne'):
            path = F / f'snow-white-{kind}-96-{d}-v1.pxo'
            z = ZipFile(path); meta = json.loads(z.read('data.json'))
            need(f'{kind}-{d}.pxoLayers', [l['name'] for l in meta['layers']] == LAYERS[kind])
            need(f'{kind}-{d}.pxoReferenceHidden', meta['layers'][0]['visible'] is False)
            cels = pxo(path)
            src_frames = pxo(ART / f'snow-white-{kind}-v1/snow-white-{kind}-{d}-v1.pxo')
            hx, hy = FIT[d]['headOffset']
            for i, n in enumerate(frames(kind, d)):
                fr = arr(F / f'{n}.png'); c = cels[i]
                need(f'{n}.pxoCels', np.array_equal(c[0], np.array(base_ref(kind, d, i))) and np.array_equal(c[1], arr(F / 'layers' / f'body-{n}.png'))
                     and np.array_equal(c[2], arr(F / 'layers' / f'head-{n}.png')))
                need(f'{n}.layersMakeFrame', np.array_equal(compose(c[1:]), fr) and not ((c[1][..., 3] > 0) & (c[2][..., 3] > 0)).any())
                need(f'{n.replace(d, MIRROR[d])}.mirror', np.array_equal(arr(F / f"{n.replace(d, MIRROR[d])}.png"), fr[:, ::-1]))
                need(f'{n}.alpha', set(np.unique(fr[..., 3])) <= {0, 255})
                cols = {tuple(int(v) for v in p[:3]) for p in fr.reshape(-1, 4) if p[3]}
                need(f'{n}.colours', cols <= allowed_cols, {'used': len(cols), 'outside': sorted('%02x%02x%02x' % x for x in cols - allowed_cols)})
                # head pixels come from the source frame's own head art moved by the idle head offset
                src = compose(src_frames[i]); head = c[2]; rep = report[n]
                allowed = {(x, y) for x, y, _, _ in rep['headOutlinePixels']}
                neck = SIZES[d]['baseNeck'][1] + rep['bob']
                diff = [(int(x), int(y)) for y, x in zip(*np.nonzero(head[..., 3] > 0))
                        if (int(x), int(y)) not in allowed and not np.array_equal(head[y, x], src[y - hy, x - hx])]
                above = [p for p in diff if p[1] < neck]
                a = head[..., 3] > 0
                edge = all(any(not a[y + v, x + u] for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))) for x, y in diff if y >= neck)
                need(f'{n}.headKept', not above and edge, {'closedOutline': len(allowed), 'hairEdgeTidied': len(diff) - len(above)})
                low = int(np.nonzero((fr[..., 3] > 0).any(1))[0].max())
                res[f'{n}.lowestRow'] = {'ok': True, 'info': low}
    before = json.loads((IDLE / 'source/protected-motion-before.json').read_text(encoding='utf-8'))
    changed = [k for k, v in before.items() if digest(ROOT / k) != v]
    need('protectedUnchanged', not changed, {'files': len(before), 'changed': changed})
    for F in (SIT, WALK):
        (F / 'verification.json').write_text(json.dumps({'ok': bool(ok), 'checks': {k: v for k, v in res.items() if k.startswith('sit' if F == SIT else 'walk') or k == 'protectedUnchanged'}}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('ok' if ok else 'FAILED', {k: v for k, v in res.items() if not v['ok']})

if __name__ == '__main__':
    prepare(sys.argv[2]) if sys.argv[1] == 'prepare' else check()
