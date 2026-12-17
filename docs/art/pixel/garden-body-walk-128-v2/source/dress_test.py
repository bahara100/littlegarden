"""128px walk base V2, step 2: the red/blue test outfit (rule 3 of BASE_DRESSING_RULES.md).
Character-left limbs red, character-right limbs blue. Each skin island (split by the
original outlines) is assigned to a limb in limbs.json. Skirt and hair are the V1 test layers, which sit on the same
neck points and bob. Writes layer PNGs into the folder given as argv[1] and
test-{se,ne}-N.png composites here."""
import json, sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = Path(__file__).resolve().parents[1]
V1 = OUT.parent / 'garden-body-walk-128-v1'
STAGE = Path(sys.argv[1]) if len(sys.argv) > 1 else None
SPEC = json.loads((OUT / 'frames.json').read_text(encoding='utf-8'))
LAYERS = SPEC['layers']  # 베이스, 뒤쪽, 먼 팔다리 옷, 몸통 옷, 가까운 다리 옷, 가까운 팔 옷·장비, 머리, 앞쪽 가림
RAMP = {'red': [(0xf6, 0x7a, 0x86), (0xee, 0x3c, 0x51), (0xb3, 0x22, 0x3a)],
        'blue': [(0x6c, 0xa8, 0xf4), (0x24, 0x79, 0xec), (0x1a, 0x52, 0xa8)]}

def skin_mask(a):
    r, g, b, al = [a[..., i].astype(int) for i in range(4)]
    return (al > 0) & (r >= 240) & (g >= 160) & (g <= 235) & (b >= 120) & (b <= 205)

def shade(px):
    s = int(px[0]) + int(px[1]) + int(px[2])
    return 0 if s > 660 else (2 if s < 635 else 1)

# Which limb each skin island belongs to, by character side, one pixel per island. Chosen by
# hand from the pose notes in frames.json (V1 README "자세 판단 근거"): crossing legs in SE3/NE3
# and the raised knees are separated by the original outlines, so each island is one limb.
LIMBS = json.loads((Path(__file__).with_name('limbs.json')).read_text(encoding='utf-8'))

def label(skin, key, neck_y):
    comp, k = ndi.label(skin)
    lab = np.full(skin.shape, '', dtype=object)
    for limb, (x, y) in LIMBS[key]:
        i = comp[y, x]
        assert i, (key, limb, x, y)
        lab[comp == i] = limb
    for i in range(1, k + 1):
        ys, xs = np.nonzero(comp == i)
        if ys.min() >= neck_y:  # every island below the neck must belong to a limb
            assert lab[ys[0], xs[0]] != '', (key, 'unassigned island', int(xs[0]), int(ys[0]))
    return lab

def v1_layers(d, n):
    with ZipFile(V1 / 'before-torso-r2' / f'test-{d}.pxo') as z:
        return [np.frombuffer(z.read(f'image_data/frames/{n}/layer_{j + 1}'), np.uint8).reshape(128, 128, 4).copy()
                for j in range(8)]

def build():
    STAGE.mkdir(parents=True, exist_ok=True)
    report = {}
    for d in ('se', 'ne'):
        for n in range(1, 5):
            f = SPEC['frames'][d][n - 1]
            base = np.array(Image.open(OUT / f'base-{d}-{n}.png').convert('RGBA'))
            skin = skin_mask(base)
            lab = label(skin, f'{d}{n}', f['neck'][1])
            old = v1_layers(d, n)
            skirt = old[3]
            layers = [base, old[1], np.zeros_like(base), skirt, np.zeros_like(base),
                      np.zeros_like(base), old[6], np.zeros_like(base)]
            counts = {}
            for name, part in f['parts'].items():
                colour = 'red' if name.startswith('왼') else 'blue'
                far = part['depth'] == '먼 쪽'
                arm = '팔' in name
                target = 2 if far else (5 if arm else 4)
                ys, xs = np.nonzero(lab == name)
                for y, x in zip(ys, xs):
                    if target == 4 and skirt[y, x, 3]:
                        continue  # the near leg starts under the skirt
                    layers[target][y, x] = (*RAMP[colour][shade(base[y, x])], 255)
                counts[name] = int(len(ys))
            comp = Image.new('RGBA', (128, 128))
            for i, layer in enumerate(layers):
                Image.fromarray(layer).save(STAGE / f'{d}-{n}-{i + 1}.png')
                comp.alpha_composite(Image.fromarray(layer))
            comp.save(OUT / f'test-{d}-{n}.png')
            report[f'{d}{n}'] = counts
    (STAGE / 'layers.json').write_text(json.dumps(LAYERS, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))

if __name__ == '__main__':
    build()
