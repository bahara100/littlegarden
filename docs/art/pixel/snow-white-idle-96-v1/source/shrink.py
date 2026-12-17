"""Snow White idle at the 96px body size, step 1: shrink the approved 128px idle (snow-white-idle-v1)
so its neck-to-sole height matches the 96px idle base, placed where Scarlet's 128px canvas holds that
base (16,24 front; 16,26 back). Each new pixel takes the colour that covers most of its source
footprint; dark outline colours count 1.6x so 1px lines survive. Writes shrunk-{se,ne}.png for cleanup."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1]
# neck point and sole row: Snow White 128px idle (walk/idle 128 frames.json targets) -> 96px base in Scarlet's canvas
PLAN = {
    'se': {'src': ART / 'snow-white-idle-v1/idle-se.png', 'neck': (65, 67), 'sole': 114,
           'base': ART / 'garden-body-base-v2/base-idle-se.png', 'pad': (16, 24), 'baseNeck': (51, 52)},
    'ne': {'src': ART / 'snow-white-idle-v1/idle-ne.png', 'neck': (66, 70), 'sole': 114,
           'base': ART / 'garden-friends-base-walk-v2/base-idle-ne.png', 'pad': (16, 26), 'baseNeck': (49, 50)},
}
DARK = 200  # rgb sum below this counts as outline

def detail_weight(c):
    """Detail-keeping vote weight (user: “먼가 옷의 디테일이 많이 죽어버렸네”): outlines 1.6x,
    gold accents 2.5x, white highlights 1.4x, so small costume details win more often."""
    s = sum(c)
    if s < DARK: return 1.6
    if c[0] > 180 and c[1] > 120 and c[2] < 110: return 2.5
    if s > 690: return 1.4
    return 1.0

def shrink(src, scale, s_anchor, d_anchor, detail=False):
    h, w = src.shape[:2]
    out = np.zeros((128, 128, 4), np.uint8)
    k = 1 / scale
    for y in range(128):
        for x in range(128):
            sx0 = s_anchor[0] + (x - d_anchor[0]) * k
            sy0 = s_anchor[1] + (y - d_anchor[1]) * k
            votes = {}
            clear = 0.0
            for yy in range(int(np.floor(sy0)), int(np.ceil(sy0 + k))):
                for xx in range(int(np.floor(sx0)), int(np.ceil(sx0 + k))):
                    ov = max(0, min(xx + 1, sx0 + k) - max(xx, sx0)) * max(0, min(yy + 1, sy0 + k) - max(yy, sy0))
                    if ov <= 0: continue
                    if not (0 <= xx < w and 0 <= yy < h) or src[yy, xx, 3] == 0:
                        clear += ov; continue
                    c = tuple(int(v) for v in src[yy, xx, :3])
                    votes[c] = votes.get(c, 0) + ov * (detail_weight(c) if detail else (1.6 if sum(c) < DARK else 1.0))
            total = clear + sum(votes.values())
            if not votes or clear > 0.55 * k * k:
                continue
            c = max(votes, key=votes.get)
            out[y, x] = (*c, 255)
    return out

def build():
    report = {}
    for d, p in PLAN.items():
        src = np.array(Image.open(p['src']).convert('RGBA'))
        base_sole = p['pad'][1] + int(np.nonzero((np.array(Image.open(p['base']).convert('RGBA'))[..., 3] > 0).any(1))[0].max())
        base_neck = (p['pad'][0] + p['baseNeck'][0], p['pad'][1] + p['baseNeck'][1])
        scale = (base_sole - base_neck[1]) / (p['sole'] - p['neck'][1])
        out = shrink(src, scale, (p['neck'][0] + 0.5, p['neck'][1]), (base_neck[0] + 0.5, base_neck[1]))
        Image.fromarray(out).save(OUT / f'shrunk-{d}.png')
        ys, xs = np.nonzero(out[..., 3])
        report[d] = {'scale': round(scale, 4), 'baseNeck': base_neck, 'baseSole': base_sole,
                     'bbox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]}
    (OUT / 'source' / 'shrink.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(report)

if __name__ == '__main__':
    build()
