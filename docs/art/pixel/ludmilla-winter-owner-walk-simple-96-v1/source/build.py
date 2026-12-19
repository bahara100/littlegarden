"""Ludmilla: Winter Owner simple walk, from her approved standing picture only (ludmilla-winter-owner-idle-96-v1). The method
is in garden-body-walk-simple-v1/source/simple_walk.py; here are only the cells. First character with a long skirt:
her left leg (and both legs from behind) comes out from under the hem, so the shoe slides and the hem sways one column with it.
Her long sleeves, the lantern and its tassel sway one or two columns against the legs.
Writes walk-{se,ne,sw,nw}.png (4 x 128x128) and test-*.png (her left leg red, right blue)."""
import sys
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OUT.parent / 'garden-body-walk-simple-v1' / 'source')); sys.dont_write_bytecode = True
from simple_walk import build, rows

neg = lambda s: [-x for x in s]
LANTERN = [1] * 18 + [2]                                            # rows 90-107 one column, the end of the tassel two
SE = {
    'near': 'right', 'arms': {},
    'legs': {'right': {98: (59, 63), **rows(99, 101, 57, 65), 102: (57, 64), **rows(103, 104, 56, 64), 105: (56, 63), **rows(106, 109, 56, 62),
                       110: (56, 63), **rows(111, 112, 56, 64), 113: (57, 64), 114: (59, 63)},
             'left': {108: (68, 73), **rows(109, 111, 68, 74), 112: (69, 74), 113: (70, 73)}},
    'tuck': {'left': (108, 4)}, 'lining': {**rows(99, 101, 55, 65), **rows(102, 105, 55, 65), 106: (55, 63)},
    'bend': {'right': (104, 108, 102), 'left': (104, 105)},
    'cloth': [({**rows(101, 103, 66, 76), **rows(104, 105, 66, 77), 106: (67, 76), 107: (67, 73)}, [1], [-1]),
              ({**rows(90, 95, 37, 55), **rows(96, 98, 37, 55), **rows(99, 101, 37, 54), **rows(102, 111, 37, 54)}, LANTERN, neg(LANTERN)),
              ({**rows(91, 95, 78, 86), **rows(96, 103, 77, 86), **rows(104, 107, 79, 86)}, [-1], [1])],
    'steps': [{'left': ([1, 1, 1, 2, 2, 3], False), 'right': ([0, 0, 0, -1, -1, -1, -2, -2, -3], True)},
              {'left': ([-1, -2, -3], True), 'right': ([0] * 5 + [1, 1, 1, 2, 2, 2, 3], False)}],
}
NE = {
    'near': 'right', 'arms': {},
    'legs': {'right': {109: (66, 73), 110: (66, 74), **rows(111, 113, 66, 75), 114: (67, 74)},
             'left': {107: (55, 59), 108: (54, 60), 109: (54, 61), **rows(110, 111, 54, 62), 112: (55, 61)}},
    'tuck': {'right': (109, 4), 'left': (107, 4)}, 'bend': {'right': (105, 106), 'left': (103, 104)},
    'cloth': [({102: (54, 74), **rows(103, 104, 53, 75), 105: (52, 75), 106: (55, 75), 107: (60, 75), 108: (64, 73)}, [-1], [1]),
              ({**rows(90, 98, 74, 93), **rows(99, 102, 75, 93), **rows(103, 106, 76, 93), **rows(107, 111, 78, 93)}, LANTERN, neg(LANTERN)),
              ({88: (47, 48), 89: (47, 48), 90: (47, 48), 91: (45, 49), 92: (45, 50), 93: (46, 50), **rows(94, 98, 50, 53), 99: (49, 53),
                **rows(100, 101, 48, 52), 102: (48, 53), 103: (50, 52), 104: (49, 52), 105: (49, 50), 106: (48, 50)}, [-1], [1])],
    'steps': [{'left': ([1, 2, 3], True), 'right': ([-1, -1, -2, -2, -3], False)},
              {'left': ([-1, -1, -2, -2, -3], False), 'right': ([1, 2, 3], True)}],
}

if __name__ == '__main__': build(OUT.parent / 'ludmilla-winter-owner-idle-96-v1', OUT, {'se': SE, 'ne': NE})
