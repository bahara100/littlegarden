"""Blanc: Baekmyo simple walk, from her approved standing picture only (blanc-baekmyo-idle-96-v1). The method is in
garden-body-walk-simple-v1/source/simple_walk.py; here are only the cells. Both legs show, so they slide row by row like
Noir's; the long sleeves swing against them up to two columns, the tassel of the fan one. Fan, brush and hands stay with the body.
Writes walk-{se,ne,sw,nw}.png (4 x 128x128) and test-*.png (her left sleeve and leg red, right blue)."""
import sys
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OUT.parent / 'garden-body-walk-simple-v1' / 'source')); sys.dont_write_bytecode = True
from simple_walk import build, rows

neg = lambda s: [-x for x in s]
SWING = [0, 0, 1, 1, 1, 1, 1, 1, 2]                                 # how far each row of a sleeve swings, from the elbow down
SE = {
    'near': 'right', 'free_arms': True,
    'legs': {'right': {**rows(98, 99, 58, 62), **rows(100, 101, 58, 63), 102: (57, 63), 103: (57, 65), 104: (56, 64), **rows(105, 108, 56, 63),
                       **rows(109, 110, 56, 62), **rows(111, 112, 56, 63), 113: (57, 63), 114: (60, 63)},
             'left': {100: (74, 76), 101: (71, 76), 102: (69, 75), **rows(103, 104, 68, 75), **rows(105, 107, 68, 74), **rows(108, 110, 69, 74),
                      **rows(111, 112, 69, 76), 113: (72, 76)}},
    'bend': {'right': (106, 107, 105), 'left': (106, 107, 105)},
    'arms': {'right': {**rows(92, 93, 44, 54), 94: (43, 54), 95: (43, 53), 96: (42, 53), **rows(97, 99, 41, 53), **rows(100, 109, 40, 53)},
             'left': {**rows(92, 93, 79, 87), **rows(94, 95, 80, 88), **rows(96, 99, 80, 89), **rows(100, 107, 80, 90)}},
    'under': {(1, 'left')},
    'cloth': [(rows(86, 95, 37, 41), [1], [-1])],
    'steps': [{'left': ([0, 0, 0, 1, 1, 1, 2, 2, 2, 3], False), 'right': ([0, 0, 0, 0, -1, -1, -2, -2, -3], True),
               'arm-right': (SWING, ()), 'arm-left': (neg(SWING), ())},
              {'left': ([0, 0, -1, -1, -2, -2, -3], True), 'right': ([0] * 4 + [1, 1, 1, 2, 2, 2, 2, 3], False),
               'arm-right': (neg(SWING), ()), 'arm-left': (SWING, ())}],
    'hem': (62, 77),
}
NE = {
    'near': 'right', 'free_arms': True,
    'legs': {'right': {99: (69, 74), 100: (69, 73), **rows(101, 102, 68, 73), **rows(103, 105, 65, 72), **rows(106, 107, 65, 71),
                       **rows(108, 109, 66, 71), 110: (65, 71), 111: (65, 73), **rows(112, 113, 66, 73), 114: (66, 67)},
             'left': {100: (57, 59), 101: (57, 60), 102: (57, 62), **rows(103, 104, 56, 62), **rows(105, 106, 56, 61), 107: (56, 60),
                      **rows(108, 109, 55, 60), 110: (55, 61), 111: (56, 62), 112: (56, 61)}},
    'bend': {'right': (104, 105, 103), 'left': (104, 106, 103)},
    'arms': {'right': {**rows(92, 93, 75, 86), **rows(94, 96, 76, 87), **rows(97, 99, 76, 88), **rows(100, 101, 76, 89), **rows(102, 109, 76, 90)},
             'left': {**rows(92, 94, 42, 53), **rows(95, 96, 41, 52), **rows(97, 99, 40, 52), **rows(100, 107, 39, 51)}},
    'under': {(3, 'left')},
    'cloth': [(rows(86, 95, 89, 93), [1], [0])],
    'steps': [{'left': ([0, 0, 1, 2, 2, 3], True), 'right': ([0] * 4 + [-1, -1, -1, -2, -2, -2, -3], False),
               'arm-right': (SWING, ()), 'arm-left': (neg(SWING), ())},
              {'left': ([0, 0, 0, -1, -1, -1, -2, -2, -3], False), 'right': ([0, 0, 0, 1, 1, 2, 2, 3], True),
               'arm-right': (neg(SWING), ()), 'arm-left': (SWING, ())}],
    'hem': (58, 73),
}

if __name__ == '__main__': build(OUT.parent / 'blanc-baekmyo-idle-96-v1', OUT, {'se': SE, 'ne': NE})
