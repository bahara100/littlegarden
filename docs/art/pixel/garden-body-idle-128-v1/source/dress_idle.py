"""128px idle base V1, step 2: the red/blue test outfit (rule 3), same colours and layer slots as the
walk base V2 test outfit. Character-left limbs red, character-right limbs blue; character-left is the far
side (screen-right in SE, screen-left in NE), as in the walk base. No test hair (see build()). Skin islands come from limbs.json;
the SE near hand touches the near thigh without an outline, so that island is split by in_hand(). Warm shade pixels the skin test misses (the leg
crease, darker skin) take the label of the nearest labelled pixel within 2px.
Usage: py dress_idle.py STAGE"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = Path(__file__).resolve().parents[1]
WALK = OUT.parent / 'garden-body-walk-128-v2'
sys.path.insert(0, str(WALK / 'source'))
from dress_test import skin_mask, shade, RAMP, LAYERS

STAGE = Path(sys.argv[1]) if len(sys.argv) > 1 else None
LIMBS = json.loads((Path(__file__).with_name('limbs.json')).read_text(encoding='utf-8'))
NECK_Y = {'se': 68, 'ne': 71}
# island shared by the SE near hand and thigh (listed once as 오른팔): the hand is x<=54 down to row 96,
# and x<=57 down to row 91; the rest is the thigh (checked on the 16x label map)
def in_hand(x, y): return (y <= 96 and x <= 54) or (y <= 91 and x <= 57)
SPLIT = {'se': ('오른팔', '오른다리', in_hand)}

def warm(a):
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    return (a[..., 3] > 0) & (r >= 200) & (r - b >= 30)

def label(a, d):
    comp, _ = ndi.label(skin_mask(a))
    lab = np.full(a.shape[:2], '', dtype=object)
    for limb, pts in LIMBS[d].items():
        for x, y in pts:
            assert comp[y, x], (d, limb, x, y)
            lab[comp == comp[y, x]] = limb
    if d in SPLIT:
        arm, leg, hand = SPLIT[d]
        ys, xs = np.nonzero(lab == arm)
        for y, x in zip(ys, xs):
            if not hand(x, y):
                lab[y, x] = leg
    known = lab != ''
    dist, (iy, ix) = ndi.distance_transform_edt(~known, return_indices=True)
    extra = warm(a) & ~known & (dist <= 2)
    extra[:NECK_Y[d]] = False
    lab[extra] = lab[iy[extra], ix[extra]]
    return lab

def build():
    STAGE.mkdir(parents=True, exist_ok=True)
    report = {}
    for d in ('se', 'ne'):
        base = np.array(Image.open(OUT / f'base-{d}.png').convert('RGBA'))
        # Limbs only: the V1 test hair was drawn for the smaller V1 heads and leaves the scaled head's
        # crown showing, so the hair and back slots stay empty here.
        layers = [base] + [np.zeros_like(base) for _ in range(7)]
        lab = label(base, d)
        counts = {}
        for name in ('왼팔', '오른팔', '왼다리', '오른다리'):
            colour = 'red' if name.startswith('왼') else 'blue'
            far = name.startswith('왼')  # character-left is the far side in both directions
            target = 2 if far else (5 if '팔' in name else 4)
            ys, xs = np.nonzero(lab == name)
            for y, x in zip(ys, xs):
                layers[target][y, x] = (*RAMP[colour][shade(base[y, x])], 255)
            counts[name] = int(len(ys))
        comp = Image.new('RGBA', (128, 128))
        for i, layer in enumerate(layers):
            Image.fromarray(layer).save(STAGE / f'{d}-{i + 1}.png')
            comp.alpha_composite(Image.fromarray(layer))
        comp.save(OUT / f'test-{d}.png')
        report[d] = {'limbs': counts}
    (STAGE / 'layers.json').write_text(json.dumps(LAYERS, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))
    return report

if __name__ == '__main__':
    build()
