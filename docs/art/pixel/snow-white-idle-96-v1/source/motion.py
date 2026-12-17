"""Snow White sit and walk on the 96px body (user: “일단 스노우화이트 만들어진거 전부 96px로 맞춰봐”).
Every frame gets exactly the transform of the approved 96px idle (snow-white-idle-96-v1):
  - the head layer of the frame keeps its original pixels and moves by the idle head offset
    (SE +2,+9; NE -1,+6). The walk's 1px head bob (frames 2 and 4) is kept because the frame's own
    head position is moved, not the idle's.
  - everything else is shrunk with the idle body scale (SE 0.8085, NE 0.8636) about the neck point,
    which moves with the bob: source (65,67+bob)/(66,70+bob) -> (67,76+bob)/(65,76+bob).
  - walk SE layer 3 (the bent hand drawn over the hair) is shrunk on its own and kept in front.
  - sit: the head layer stops at row 67 and the hanging hair is in the body layer, so hair below the
    cut is picked inside hand-chosen boxes (11x zooms) by colour: light lavender/white pixels that are
    not skin or gold, plus dark outline pixels on the silhouette next to them.
  - the shrink uses detail weights (outline, gold, white highlight) and then clean.tidy() rules 3-5
    (1px spikes/notches, silhouette outline, closed head outline); the lone-pixel rule is off.
Writes snow-white-sit-96-v1/ and snow-white-walk-96-v1/ frames, layers and motion.json."""
import json, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
from shrink import PLAN, shrink, ART
from clean import tidy, is_skin, is_accent, key

IDLE = Path(__file__).resolve().parents[1]
SIZES = json.loads((IDLE / 'source/shrink.json').read_text(encoding='utf-8'))
FIT = json.loads((IDLE / 'source/fit.json').read_text(encoding='utf-8'))
SIT_HAIR = {'se': [(0, 49, 87), (71, 127, 77)], 'ne': [(0, 69, 86)]}
N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))

def pxo(path):
    z = zipfile.ZipFile(path); m = json.loads(z.read('data.json'))
    return [[np.frombuffer(z.read(f'image_data/frames/{f + 1}/layer_{l + 1}'), np.uint8).reshape(128, 128, 4).copy()
             for l in range(len(m['layers']))] for f in range(len(m['frames']))]

def compose(layers):
    im = Image.fromarray(layers[0])
    for l in layers[1:]: im.alpha_composite(Image.fromarray(l))
    return np.array(im)

def hairish(c):
    c = key(c)
    return sum(c) >= 200 and not is_skin(np.array(c)) and not is_accent(np.array(c)) and c[2] >= c[0] - 8

def sit_head(layers, d):
    head = layers[1][..., 3] > 0
    full = compose(layers); op = full[..., 3] > 0
    cut = int(np.nonzero(head.any(1))[0].max()) + 1
    hair = np.zeros_like(head)
    for x0, x1, y1 in SIT_HAIR[d]:
        for y in range(cut, y1 + 1):
            for x in range(x0, min(x1, 127) + 1):
                if op[y, x] and hairish(full[y, x]): hair[y, x] = True
    outline = np.zeros_like(head)
    for x0, x1, y1 in SIT_HAIR[d]:
        for y in range(cut, y1 + 1):
            for x in range(max(x0, 1), min(x1, 126) + 1):
                if not op[y, x] or sum(key(full[y, x])) >= 200: continue
                if not any(not op[y + a, x + b] for a, b in N4): continue
                if hair[y - 1:y + 2, x - 1:x + 2].any(): outline[y, x] = True
    return head | hair | outline, cut

def convert(full, head_src, front_src, d, bob):
    p, s = PLAN[d], SIZES[d]
    hx, hy = FIT[d]['headOffset']
    sa = (p['neck'][0] + 0.5, p['neck'][1] + bob)
    da = (s['baseNeck'][0] + 0.5, s['baseNeck'][1] + bob)
    body_src = full.copy(); body_src[head_src] = 0
    out = shrink(body_src, s['scale'], sa, da, detail=True)
    head = np.zeros((128, 128), bool)
    ys, xs = np.nonzero(head_src)
    assert (ys + hy).max() < 128 and (xs + hx).min() >= 0 and (xs + hx).max() < 128
    out[ys + hy, xs + hx] = full[ys, xs]; head[ys + hy, xs + hx] = True
    nfront = 0
    if front_src is not None and front_src.any():
        fr = full.copy(); fr[~front_src] = 0
        F = shrink(fr, s['scale'], sa, da, detail=True); m = F[..., 3] > 0
        out[m] = F[m]; head &= ~m; nfront = int(m.sum())
    n2, n3, n4, n5, fixed = tidy(out, head, s['baseNeck'][1] + bob)
    rep = {'bob': bob, 'frontOverHair': nfront, 'lonePixels': n2, 'spikesNotches': n3, 'outline': n4,
           'headOutline': n5, 'headOutlinePixels': fixed}
    return out, head, rep

def save_layers(folder, name, out, head, front=None):
    keep = out[..., 3] > 0
    Image.fromarray(out).save(folder / f'{name}.png')
    Image.fromarray(np.where((head & keep)[..., None], out, 0).astype(np.uint8)).save(folder / 'layers' / f'head-{name}.png')
    Image.fromarray(np.where((~head & keep)[..., None], out, 0).astype(np.uint8)).save(folder / 'layers' / f'body-{name}.png')

def build():
    report = {}
    sit = ART / 'snow-white-sit-96-v1'; walk = ART / 'snow-white-walk-96-v1'
    for f in (sit, walk): (f / 'layers').mkdir(parents=True, exist_ok=True)
    for d in ('se', 'ne'):
        # sit: one frame, layers [body, head]
        L = pxo(ART / f'snow-white-sit-v1/snow-white-sit-{d}-v1.pxo')[0]
        full = compose(L)
        assert np.array_equal(full, np.array(Image.open(ART / f'snow-white-sit-v1/sit-{d}.png').convert('RGBA')))
        hm, cut = sit_head(L, d)
        out, head, rep = convert(full, hm, None, d, 0)
        rep['hairBelowCut'] = int((hm & ~(L[1][..., 3] > 0)).sum()); rep['headLayerCut'] = cut
        save_layers(sit, f'sit-{d}', out, head)
        report[f'sit-{d}'] = rep
        # walk: four frames, layers [body, head(, front hand)]
        frames = pxo(ART / f'snow-white-walk-v1/snow-white-walk-{d}-v1.pxo')
        sheet = np.array(Image.open(ART / f'snow-white-walk-v1/walk-{d}.png').convert('RGBA'))
        outs = []
        for i, L in enumerate(frames):
            full = compose(L)
            assert np.array_equal(full, sheet[:, i * 128:(i + 1) * 128]), f'walk {d} {i + 1} differs from sheet'
            front = L[2][..., 3] > 0 if len(L) > 2 else None
            head_src = (L[1][..., 3] > 0) & (~front if front is not None else True)
            bob = -1 if i in (1, 3) else 0
            out, head, rep = convert(full, head_src, front, d, bob)
            save_layers(walk, f'walk-{d}-{i + 1}', out, head)
            outs.append(out); report[f'walk-{d}-{i + 1}'] = rep
        Image.fromarray(np.concatenate(outs, 1)).save(walk / f'walk-{d}.png')
    (IDLE / 'source/motion.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print({k: {a: b for a, b in v.items() if a != 'headOutlinePixels'} for k, v in report.items()})

if __name__ == '__main__':
    build()
