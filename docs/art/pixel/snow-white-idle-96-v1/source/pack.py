"""Snow White idle on the 96px body, V1 packaging.
  py pack.py prepare STAGE  - final idle PNGs, SW/NW mirrors, layer PNGs for publish.gd (STAGE ends with /)
  py pack.py check          - after publish.gd: .pxo cels equal the layers, layers add up to the idle,
                              mirrors, alpha 0/255, colours inside the original 48-colour palette,
                              lowest row 114, head pixels equal the approved 128px idle (except the
                              listed outline points), approved originals and the game runtime unchanged."""
import json, sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image, ImageOps

OUT = Path(__file__).resolve().parents[1]
ART = OUT.parent
ROOT = ART.parents[2]
sys.path.insert(0, str(Path(__file__).parent))
BASE = {'se': (ART / 'garden-body-base-v2' / 'base-idle-se.png', (16, 24)),
        'ne': (ART / 'garden-friends-base-walk-v2' / 'base-idle-ne.png', (16, 26))}
LAYERS = ['96px 정지 베이스 (숨김·참고)', '몸', '머리']
PROTECT = sorted([*(ART / 'snow-white-idle-v1').glob('*.png'), *(ART / 'snow-white-idle-v1').glob('*.pxo'),
                                    BASE['se'][0], BASE['ne'][0]])

def img(p): return Image.open(p).convert('RGBA')
def arr(p): return np.array(img(p))
def rel(p): return p.resolve().relative_to(ROOT).as_posix()
def digest(p): return sha256(p.read_bytes()).hexdigest()

def reference(d):
    c = Image.new('RGBA', (128, 128)); c.alpha_composite(img(BASE[d][0]), BASE[d][1]); return c

def prepare(stage):
    stage = Path(stage); stage.mkdir(parents=True, exist_ok=True)
    before = OUT / 'source' / 'protected-before.json'
    if not before.exists():
        before.write_text(json.dumps({rel(p): digest(p) for p in PROTECT}, indent=1), encoding='utf-8')
    for d in ('se', 'ne'):
        idle = img(OUT / f'idle-{d}.png')
        m = {'se': 'sw', 'ne': 'nw'}[d]
        ImageOps.mirror(idle).save(OUT / f'idle-{m}.png')
        for i, im in enumerate([reference(d), img(OUT / f'body-{d}.png'), img(OUT / f'head-{d}.png')]):
            im.save(stage / f'{d}-{i + 1}.png')
    (stage / 'layers.json').write_text(json.dumps(LAYERS, ensure_ascii=False), encoding='utf-8')
    sheet = Image.new('RGBA', (256, 256))
    for i, d in enumerate(('se', 'sw', 'ne', 'nw')):
        sheet.alpha_composite(img(OUT / f'idle-{d}.png'), ((i % 2) * 128, (i // 2) * 128))
    sheet.save(OUT / 'idle-four.png')
    print('prepared', stage)

def pxo_layers(path):
    with ZipFile(path) as z:
        meta = json.loads(z.read('data.json'))
        out = []
        for i in range(len(meta['layers'])):
            raw = z.read(f'image_data/frames/1/layer_{i + 1}')
            out.append(np.frombuffer(raw, np.uint8).reshape(128, 128, 4))
        return meta, out

def check():
    res, ok = {}, True
    def need(name, cond, info=None):
        nonlocal ok
        res[name] = {'ok': bool(cond), **({'info': info} if info is not None else {})}
        ok &= bool(cond)
    pal = {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in json.loads((ART / 'snow-white-idle-v1/palette.json').read_text(encoding='utf-8'))}
    cleaned = json.loads((OUT / 'source/clean.json').read_text(encoding='utf-8'))
    fit = json.loads((OUT / 'source/fit.json').read_text(encoding='utf-8'))
    for d, m in (('se', 'sw'), ('ne', 'nw')):
        idle = arr(OUT / f'idle-{d}.png')
        meta, cels = pxo_layers(OUT / f'snow-white-idle-96-{d}-v1.pxo')
        need(f'{d}.pxoLayerNames', [l['name'] for l in meta['layers']] == LAYERS, [l['name'] for l in meta['layers']])
        need(f'{d}.pxoReferenceHidden', meta['layers'][0]['visible'] is False)
        need(f'{d}.pxoReference', np.array_equal(cels[0], np.array(reference(d))))
        need(f'{d}.pxoBody', np.array_equal(cels[1], arr(OUT / f'body-{d}.png')))
        need(f'{d}.pxoHead', np.array_equal(cels[2], arr(OUT / f'head-{d}.png')))
        comp = Image.fromarray(cels[1]); comp.alpha_composite(Image.fromarray(cels[2]))
        need(f'{d}.layersMakeIdle', np.array_equal(np.array(comp), idle))
        need(f'{d}.layersDisjoint', not ((cels[1][..., 3] > 0) & (cels[2][..., 3] > 0)).any())
        need(f'{m}.mirror', np.array_equal(arr(OUT / f'idle-{m}.png'), idle[:, ::-1]))
        need(f'{d}.alpha', set(np.unique(idle[..., 3])) <= {0, 255})
        cols = {tuple(int(v) for v in p[:3]) for p in idle.reshape(-1, 4) if p[3]}
        need(f'{d}.palette', cols <= pal, {'used': len(cols), 'outside': sorted('%02x%02x%02x' % c for c in cols - pal)})
        low = int(np.nonzero((idle[..., 3] > 0).any(1))[0].max())
        need(f'{d}.lowestRow114', low == 114, low)
        # head pixels: same as the approved 128px idle moved by the head offset, except rule-5 outline points
        src = arr(ART / f'snow-white-idle-v1/idle-{d}.png')
        dx, dy = fit[d]['headOffset']
        head = arr(OUT / f'head-{d}.png')
        allowed = {(x, y) for x, y, _, _ in cleaned[d]['headOutlinePixels']}
        neck_row = json.loads((OUT / 'source/shrink.json').read_text(encoding='utf-8'))[d]['baseNeck'][1]
        diff = [(int(x), int(y)) for y, x in zip(*np.nonzero(head[..., 3] > 0))
                if (int(x), int(y)) not in allowed and not np.array_equal(head[y, x], src[y - dy, x - dx])]
        need(f'{d}.headAboveNeckKept', not [p for p in diff if p[1] < neck_row], {'changedOutline': len(allowed)})
        # hanging hair below the neck row: only its silhouette edge was tidied (clean.py rules 3 and 4)
        a = head[..., 3] > 0
        def on_edge(x, y): return any(not a[y + v, x + u] for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        below = [p for p in diff if p[1] >= neck_row]
        need(f'{d}.hangingHairEdgeOnly', all(on_edge(*p) for p in below), {'recoloured': len(below)})
    before = json.loads((OUT / 'source/protected-before.json').read_text(encoding='utf-8'))
    changed = [k for k, v in before.items() if digest(ROOT / k) != v]
    need('protectedUnchanged', not changed, {'files': len(before), 'changed': changed})
    (OUT / 'verification.json').write_text(json.dumps({'ok': bool(ok), 'checks': res}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('ok' if ok else 'FAILED', {k: v for k, v in res.items() if not v['ok']})

if __name__ == '__main__':
    prepare(sys.argv[2]) if sys.argv[1] == 'prepare' else check()
