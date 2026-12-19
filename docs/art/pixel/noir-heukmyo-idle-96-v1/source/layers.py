"""Noir: Heukmyo idle V1, step 3: which sheet cells belong to the head layer.
Head = everything above the chin line (hair, bun, peony, comb, hairpins, face), plus the chin line itself and the
tips of the side locks that hang below it. The fan reaches above the chin and the back collar starts just above it,
so these are split with boxes (sheet cells x0, y0, x1, y1, inclusive):
  BODY - all cells inside stay in the body (the fan away from the face)
  CUT  - cells that are neither hair nor skin coloured inside these boxes stay in the body (fan, white collar)
  ADD  - cells of the named colours (hair or skin) inside these boxes below the chin line join the head.
The back figure starts 3 rows lower on the sheet than the front; both are padded to start on row TOP."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TOP = 12                  # first sheet row of the taller (front) figure
NECK = 73                 # sheet row of the chin line on both views: rows above it are head
HAIR = {'754e47', '98695b', '603e3b', '513234', '3e2127', '301920', '5a2f2d', '643523', '6a3130', '5e1426'}   # the hair and its outline
SKIN = {'e6a984', 'e3927b', 'db8575', 'c48367', 'b36c56', '9b5b4b', '6a3130', '5a2f2d', '3e2127', '301920', '73492e'}
DARK = HAIR | {'463c3e', '362c33', '241b22'}   # darker outline cells at the tips of the locks
JAW = {'613827', '7b4328'}                     # outline of jaw and cheek, also used by the fan
BODY = {'se': [(34, 62, 54, 72)], 'ne': [(203, 62, 222, 72)]}
CUT = {'se': [(55, 62, 66, 72), (67, 70, 80, 72), (86, 70, 96, 72)], 'ne': [(199, 62, 222, 72), (163, 69, 191, 72)]}
ADD = {'se': [(HAIR, 64, 73, 71, 79), (DARK, 94, 73, 103, 77), (DARK, 94, 78, 100, 80), (SKIN | JAW, 74, 73, 91, 73), (JAW, 67, 69, 74, 72), (JAW, 89, 69, 96, 72)],
       'ne': [(DARK, 157, 73, 163, 79), (HAIR, 192, 73, 199, 80), (SKIN, 188, 73, 193, 73), (JAW, 199, 60, 201, 69)]}

def head(d):
    a = np.array(Image.open(HERE / f'quant-{d}.png').convert('RGBA'))
    xa, ya, _, _ = json.loads((HERE / 'sample.json').read_text(encoding='utf8'))[d]['cells']
    a = np.pad(a, ((ya - TOP, 0), (0, 0), (0, 0))); ya = TOP
    op = a[..., 3] > 0
    hexes = np.array(['%02x%02x%02x' % tuple(p) for p in a[..., :3].reshape(-1, 3)]).reshape(op.shape)
    row, col = np.mgrid[:op.shape[0], :op.shape[1]]; row += ya; col += xa
    box = lambda x0, y0, x1, y1: (col >= x0) & (col <= x1) & (row >= y0) & (row <= y1)
    m = op & (row < NECK)
    for b in BODY[d]: m &= ~box(*b)
    for b in CUT[d]: m &= ~(box(*b) & ~np.isin(hexes, list(HAIR | SKIN)))
    for names, *b in ADD[d]: m |= op & box(*b) & np.isin(hexes, list(names))
    return a, m, (xa, ya)
