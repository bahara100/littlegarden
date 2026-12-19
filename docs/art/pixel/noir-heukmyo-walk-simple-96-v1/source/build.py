"""Noir: Heukmyo simple walk, round 2, from her approved standing picture only (noir-heukmyo-idle-96-v1). The method is in
garden-body-walk-simple-v1/source/simple_walk.py; here are only the cells of her legs, sleeves and fan.
The fan and the hand holding it go with the head; of the arms only the long sleeves swing.
Writes walk-{se,ne,sw,nw}.png (4 x 128x128) and test-*.png (her left sleeve and leg red, right blue)."""
import sys
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OUT.parent / 'garden-body-walk-simple-v1' / 'source')); sys.dont_write_bytecode = True
from simple_walk import build, rows

neg = lambda s: [-x for x in s]
SWING = [0, 0, 1, 1, 1, 1, 1, 1, 2]                                 # how far each row of a sleeve swings, from the elbow down; inward swings are set
                                                                    # so that the hem's edge stays smooth
SE = {
    'near': 'right', 'free_arms': True,
    'legs': {'right': {93: (56, 60), **rows(94, 96, 55, 61), **rows(97, 100, 55, 62), **rows(101, 104, 55, 65), **rows(105, 115, 55, 66)},
             'left': {97: (72, 75), 98: (71, 75), 99: (70, 75), 100: (68, 75), **rows(101, 115, 67, 75)}},
    'bend': {'right': (99, 102, 103), 'left': (98, 102, 103)},
    'arms': {'right': {93: (40, 54), **rows(94, 110, 40, 53)},
             'left': {**rows(91, 95, 75, 90), **rows(96, 109, 76, 90)}},
    'under': {(1, 'left')},
    'steps': [{'left': ([0, 0, 0, 1, 1, 2, 2, 3], False), 'right': ([0] * 6 + [-1, -1, -2, -3], True),
               'arm-right': ([0, 0, 1, 1, 2], ()), 'arm-left': ([0] * 5 + [-1] * 4 + [-2], ())},
              {'left': ([0, 0, -1, -1, -2, -3], True), 'right': ([0] * 8 + [1, 1, 1, 2], False),
               'arm-right': (neg(SWING), ()), 'arm-left': (SWING, ())}],
    'hem': (60, 73),
    'with_head': {**{y: [(30, 57)] for y in range(64, 80)}, 80: [(30, 55)], 81: [(30, 51)], **{y: [(30, 45)] for y in range(82, 86)}},
}
for y in (71, 72, 73, 74): SE['with_head'][y] += [(58, 78)]
NE = {
    'near': 'right', 'free_arms': True,
    'legs': {'right': {**rows(95, 96, 72, 76), **rows(97, 99, 71, 76), 100: (71, 75), **rows(101, 115, 65, 75)},
             'left': {98: (57, 61), 99: (57, 63), 100: (56, 64), **rows(101, 115, 55, 64)}},
    'bend': {'right': (98, 102, 103), 'left': (99, 101, 102)},
    'arms': {'right': rows(93, 110, 77, 95), 'left': rows(93, 108, 42, 54)},
    'under': {(3, 'left')},
    'steps': [{'left': ([0, 1, 2, 3], True), 'right': ([0] * 7 + [-1, -1, -1, -2], False),
               'arm-right': (SWING, ()), 'arm-left': (neg(SWING), ())},
              {'left': ([0, 0, -1, -1, -2, -2, -3], False), 'right': ([0, 0, 0, 0, 0, 1, 2, 2, 3], True),
               'arm-right': (neg(SWING), ()), 'arm-left': ([0, 0, 1, 1, 1, 1, 1, 2], ())}],
    'hem': (62, 73),
    'with_head': {**{y: [(82, 101)] for y in range(64, 80)}, 80: [(81, 101)], 81: [(80, 101)], 82: [(87, 101)], 83: [(88, 101)],
                  84: [(89, 101)], 85: [(89, 101)]},
}

if __name__ == '__main__': build(OUT.parent / 'noir-heukmyo-idle-96-v1', OUT, {'se': SE, 'ne': NE})
