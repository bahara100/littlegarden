"""Mica: Snow Buddy simple walk, from her approved standing picture only (mica-snow-buddy-idle-96-v1). The method is in
garden-body-walk-simple-v1/source/simple_walk.py; here are only the cells. Like Ludmilla's, her legs come out from under a
skirt: socks and shoes slide and go up behind the hem, the hem sways one column with the feet, the basket one column and the
long sleeve of the raised arm up to two columns against them.
Writes walk-{se,ne,sw,nw}.png (4 x 128x128) and test-*.png (her left leg red, right blue)."""
import sys
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OUT.parent / 'garden-body-walk-simple-v1' / 'source')); sys.dont_write_bytecode = True
from simple_walk import build, rows

neg = lambda s: [-x for x in s]
SLEEVE = [1, 1, 1, 1, 1, 2]
SE = {
    'near': 'right', 'arms': {},
    'legs': {'right': {105: (56, 57), **rows(106, 109, 56, 62), 110: (56, 63), **rows(111, 112, 56, 64), 113: (57, 64), 114: (59, 63)},
             'left': {**rows(106, 109, 68, 74), **rows(110, 111, 68, 75), 112: (69, 75), 113: (70, 74)}},
    'tuck': {'right': (106, 5), 'left': (106, 5)}, 'bend': {'right': (101, 102), 'left': (101, 102)},
    'cloth': [({101: (50, 80), 102: (51, 80), 103: (53, 79), 104: (54, 78), 105: (58, 75)}, [1], [-1]),
              ({**rows(88, 92, 41, 61), **rows(93, 95, 42, 61), 96: (44, 58), 97: (46, 57)}, [1], [-1]),
              ({92: (81, 93), 93: (82, 93), 94: (83, 92), 95: (85, 92), **rows(96, 97, 88, 92), 98: (89, 92), 99: (90, 92), 100: (91, 92)},
               neg(SLEEVE), SLEEVE)],
    'steps': [{'left': ([1, 1, 1, 2, 2, 2, 2, 3], False), 'right': ([-1, -1, -2, -2, -2, -3], True)},
              {'left': ([-1, -1, -2, -2, -2, -3], True), 'right': ([1, 1, 1, 2, 2, 2, 2, 3], False)}],
}
NE = {
    'near': 'right', 'arms': {}, 'beside_hair': True,
    'legs': {'right': {106: (67, 73), **rows(107, 108, 67, 72), 109: (67, 73), 110: (67, 74), **rows(111, 113, 67, 75), 114: (68, 74)},
             'left': {105: (56, 57), **rows(106, 107, 56, 61), 108: (55, 61), 109: (55, 62), **rows(110, 111, 55, 63), 112: (56, 62)}},
    'tuck': {'right': (106, 5), 'left': (106, 5)}, 'bend': {'right': (101, 102), 'left': (101, 102)},
    'cloth': [({**rows(101, 102, 51, 79), 103: (52, 79), 104: (54, 78), 105: (58, 75)}, [-1], [1]),
              ({87: (43, 44), 88: (43, 46), 89: (44, 47), 90: (42, 47), **rows(91, 92, 42, 53), 93: (43, 52), 94: (45, 52), 95: (48, 52)}, [-1], [1]),
              ({**rows(93, 94, 82, 95), 95: (86, 94), 96: (87, 93), **rows(97, 98, 88, 93), 99: (89, 93), 100: (91, 93)}, SLEEVE, neg(SLEEVE))],
    'steps': [{'left': ([1, 1, 2, 2, 2, 3], True), 'right': ([-1, -1, -1, -2, -2, -2, -2, -3], False)},
              {'left': ([-1, -1, -1, -2, -2, -2, -2, -3], False), 'right': ([1, 1, 2, 2, 2, 3], True)}],
}

if __name__ == '__main__': build(OUT.parent / 'mica-snow-buddy-idle-96-v1', OUT, {'se': SE, 'ne': NE})
