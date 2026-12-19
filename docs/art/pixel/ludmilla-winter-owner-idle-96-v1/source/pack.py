"""Ludmilla: Winter Owner idle on the 96px body, V1 packaging.
  py pack.py prepare STAGE  - SW/NW mirrors, idle-four.png and the layer PNGs for publish.gd (STAGE ends with /)
  py pack.py check          - after publish.gd: .pxo layer names, hidden base, cels equal the layer PNGs,
                              head and body disjoint and adding up to the idle, mirrors, alpha 0/255,
                              colours inside palette.json, soles on row 114, the bases unchanged."""
import json, sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image, ImageOps

OUT = Path(__file__).resolve().parents[1]
ART = OUT.parent
ROOT = ART.parents[2]
BASE = {'se': (ART / 'garden-body-head85-v1' / 'idle-se.png', (16, 24)),
        'ne': (ART / 'garden-body-head85-v1' / 'idle-ne.png', (16, 26))}
LAYERS = ['96px 정지 베이스 머리 0.85 (숨김·참고)', '몸', '머리']
PROTECT = [BASE['se'][0], BASE['ne'][0]]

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
        before.write_text(json.dumps({rel(p): digest(p) for p in PROTECT}, indent=1), encoding='utf8', newline='\n')
    for d in ('se', 'ne'):
        ImageOps.mirror(img(OUT / f'idle-{d}.png')).save(OUT / f"idle-{ {'se': 'sw', 'ne': 'nw'}[d] }.png")
        for i, im in enumerate([reference(d), img(OUT / f'body-{d}.png'), img(OUT / f'head-{d}.png')]):
            im.save(stage / f'{d}-{i + 1}.png')
    (stage / 'layers.json').write_text(json.dumps(LAYERS, ensure_ascii=False), encoding='utf8', newline='\n')
    sheet = Image.new('RGBA', (256, 256))
    for i, d in enumerate(('se', 'sw', 'ne', 'nw')):
        sheet.alpha_composite(img(OUT / f'idle-{d}.png'), ((i % 2) * 128, (i // 2) * 128))
    sheet.save(OUT / 'idle-four.png')
    print('prepared', stage)

def pxo_layers(path):
    with ZipFile(path) as z:
        meta = json.loads(z.read('data.json'))
        return meta, [np.frombuffer(z.read(f'image_data/frames/1/layer_{i + 1}'), np.uint8).reshape(128, 128, 4)
                      for i in range(len(meta['layers']))]

def check():
    pal = set(json.load(open(OUT / 'source' / 'palette.json'))['colours'])
    res, errors = {}, []
    for d in ('se', 'ne'):
        idle, head, body = arr(OUT / f'idle-{d}.png'), arr(OUT / f'head-{d}.png'), arr(OUT / f'body-{d}.png')
        meta, cels = pxo_layers(OUT / f'ludmilla-winter-owner-idle-96-{d}-v1.pxo')
        r = {}
        r['layerNames'] = [l['name'] for l in meta['layers']] == LAYERS
        r['referenceHidden'] = not meta['layers'][0]['visible']
        r['celsEqualLayers'] = all(np.array_equal(c, e) for c, e in zip(cels, [np.array(reference(d)), body, head]))
        r['disjoint'] = not ((head[..., 3] > 0) & (body[..., 3] > 0)).any()
        comp = body.copy(); m = head[..., 3] > 0; comp[m] = head[m]
        r['layersAddUp'] = np.array_equal(comp, idle)
        m2 = {'se': 'sw', 'ne': 'nw'}[d]
        r['mirror'] = np.array_equal(arr(OUT / f'idle-{m2}.png'), idle[:, ::-1])
        r['alpha01'] = set(np.unique(idle[..., 3])) <= {0, 255}
        used = {'%02x%02x%02x' % tuple(p[:3]) for p in idle[idle[..., 3] > 0]}
        r['colours'] = len(used); r['outsidePalette'] = sorted(used - pal)
        r['soleRow'] = int(np.nonzero((idle[..., 3] > 0).any(1))[0].max())
        res[d] = r
        for k, v in r.items():
            if v is False or (k == 'outsidePalette' and v) or (k == 'soleRow' and v != 114): errors.append(f'{d}.{k}')
    before = json.loads((OUT / 'source' / 'protected-before.json').read_text(encoding='utf-8'))
    changed = [p for p, h in before.items() if digest(ROOT / p) != h]
    res['protectedUnchanged'] = not changed
    if changed: errors.append('protected')
    (OUT / 'verification.json').write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf8', newline='\n')
    print('ok' if not errors else 'FAIL', errors)

if __name__ == '__main__':
    prepare(sys.argv[2]) if sys.argv[1] == 'prepare' else check()
