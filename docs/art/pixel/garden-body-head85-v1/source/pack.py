"""0.85x-head 96px bases: packaging and checks.
  py pack.py prepare STAGE  - SW/NW mirrors (each frame mirrored), comparison sheets, layer PNGs for publish.gd
  py pack.py check          - .pxo cels equal the layers; layers add up; below the neck every pixel equals the
                              approved base; head colours come from that base; alpha 0/255; mirrors; the
                              approved bases unchanged."""
import json, sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ART = OUT.parent
ROOT = ART.parents[2]
INFO = json.loads((HERE / 'build.json').read_text(encoding='utf8'))
LAYERS = ['몸', '머리']
MIRROR = {'se': 'sw', 'ne': 'nw'}

def arr(p): return np.array(Image.open(p).convert('RGBA'))
def size(name): return 128 if name.startswith('fishing') else 96
def frames(a, s): return [a[:, i * s:(i + 1) * s] for i in range(a.shape[1] // s)]
def digest(p): return sha256(p.read_bytes()).hexdigest()

def prepare(stage):
    stage = Path(stage); stage.mkdir(parents=True, exist_ok=True)
    before = HERE / 'protected-before.json'
    if not before.exists():
        before.write_text(json.dumps({v['source']: digest(ART / v['source']) for v in INFO.values()}, indent=1), encoding='utf8')
    for name in INFO:
        s = size(name); motion, d = name.rsplit('-', 1)
        a = arr(OUT / f'{name}.png')
        Image.fromarray(np.concatenate([f[:, ::-1] for f in frames(a, s)], 1)).save(OUT / f'{motion}-{MIRROR[d]}.png')
        for li, layer in enumerate(('body', 'head')):
            for fi, f in enumerate(frames(arr(HERE / f'layer-{name}-{layer}.png'), s)):
                Image.fromarray(f).save(stage / f'{name}-{fi + 1}-{li + 1}.png')
    (stage / 'layers.json').write_text(json.dumps(LAYERS, ensure_ascii=False), encoding='utf8')
    (stage / 'motions.json').write_text(json.dumps({n: [size(n), len(v['frames'])] for n, v in INFO.items()}), encoding='utf8')
    print('prepared', stage)

def check():
    res, errors = {}, []
    for name, v in INFO.items():
        s = size(name); motion, d = name.rsplit('-', 1)
        new, old = arr(OUT / f'{name}.png'), arr(ART / v['source'])
        heads, bodies = frames(arr(HERE / f'layer-{name}-head.png'), s), frames(arr(HERE / f'layer-{name}-body.png'), s)
        with ZipFile(OUT / f'garden-body-head85-{name}-v1.pxo') as z:
            meta = json.loads(z.read('data.json'))
            cels = lambda f, l: np.frombuffer(z.read(f'image_data/frames/{f + 1}/layer_{l + 1}'), np.uint8).reshape(s, s, 4)
            r = {'layerNames': [l['name'] for l in meta['layers']] == LAYERS, 'frames': len(meta['frames']) == len(v['frames'])}
            r['celsEqualLayers'] = all(np.array_equal(cels(fi, 0), bodies[fi]) and np.array_equal(cels(fi, 1), heads[fi]) for fi in range(len(v['frames'])))
        r['layersAddUp'] = all(np.array_equal(np.where(h[..., 3:] > 0, h, b), f) for h, b, f in zip(heads, bodies, frames(new, s)))
        r['belowNeckUnchanged'] = all(np.array_equal(nf[fr['neckRow']:], of[fr['neckRow']:]) for nf, of, fr in zip(frames(new, s), frames(old, s), v['frames']))
        oc = {tuple(p) for p in old[old[..., 3] > 0][:, :3]}
        r['headColoursFromBase'] = {tuple(p) for p in new[new[..., 3] > 0][:, :3]} <= oc
        r['alpha01'] = set(np.unique(new[..., 3])) <= {0, 255}
        r['mirror'] = all(np.array_equal(m, f[:, ::-1]) for m, f in zip(frames(arr(OUT / f'{motion}-{MIRROR[d]}.png'), s), frames(new, s)))
        r['headWidth'] = [f['headWidth'] for f in v['frames']]
        res[name] = r
        errors += [f'{name}.{k}' for k, val in r.items() if val is False]
    before = json.loads((HERE / 'protected-before.json').read_text(encoding='utf8'))
    changed = [p for p, h in before.items() if digest(ART / p) != h]
    res['approvedBasesUnchanged'] = not changed
    if changed: errors.append('approvedBases')
    (OUT / 'verification.json').write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf8')
    print('ok' if not errors else 'FAIL', errors)

if __name__ == '__main__':
    prepare(sys.argv[2]) if sys.argv[1] == 'prepare' else check()
