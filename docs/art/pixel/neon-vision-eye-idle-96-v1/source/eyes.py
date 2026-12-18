"""Neon: Vision Eye idle V1, step 2: eye colour on the front, before the palette.
The sheet draws purple eyes; the official illustration has yellow-green ones (user: “눈색이 다르네 네가
수정 가능해?”, then “이 색으로 진행해 줘”). Inside an ellipse on each iris, cells in the purple-pink iris
range (hue 255..346, saturation > .08) become a 6-step olive -> yellow-green -> pale yellow ramp read off
the illustration, keeping each cell's brightness order. The red frame, lashes, the white of the eye, the
white highlights, hair and skin are left alone.
The back view is used as sampled: the blue ribbon stays where the sheet draws it (user: “리본 위치는 왜
고치는거야? 원상복귀해”), on the character's right in front and her left at the back.
Writes fixed-se.png and eyes.json."""
import colorsys
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# sampled-se crop coordinates (sheet cell minus the crop origin in sample.json): centre x, y, radius x, y
EYES = [(73.2, 107.5, 7.6, 9.2), (110.6, 107.5, 5.7, 9.2)]
RAMP = np.array([(28, 32, 12), (62, 70, 22), (104, 118, 38), (156, 168, 58), (202, 206, 100), (234, 232, 158)], float)
STOPS = np.array([0.0, 0.16, 0.36, 0.56, 0.78, 1.0])

def hsv(c):
    h, s, v = colorsys.rgb_to_hsv(*(np.asarray(c[:3], float) / 255)); return h * 360, s, v

def eyes():
    a = np.array(Image.open(HERE / 'sampled-se.png').convert('RGBA'))
    n = 0
    for cx, cy, rx, ry in EYES:
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 > 1 or a[y, x, 3] == 0: continue
                h, s, v = hsv(a[y, x])
                if not (255 <= h <= 346 and s > 0.08 and v > 0.1): continue
                if h > 336 and (s > 0.36 or v < 0.4): continue           # red glasses frame, dark lashes
                t = min(1, max(0, (v - 0.12) / 0.84))
                a[y, x, :3] = [round(np.interp(t, STOPS, RAMP[:, k])) for k in range(3)]; n += 1
    Image.fromarray(a).save(HERE / 'fixed-se.png')
    info = {'eyeCells': n, 'ramp': ['%02x%02x%02x' % tuple(int(v) for v in c) for c in RAMP]}
    (HERE / 'eyes.json').write_text(json.dumps(info, indent=1) + '\n', encoding='utf8', newline='\n')
    print(info)

if __name__ == '__main__': eyes()
