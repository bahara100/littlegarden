"""Draws the stage-3 inn on the 84x84 map: ../mockup-screen.png (the game view) ../mockup-map.png (zoomed out) and ../mockup-expand.png (opening land). Run here: py mockup.py"""
import scene
from scene import *
from iso import HGT, W

A = lambda p: SPR + p
ground(-70, -70, 140, 140, snow)
ground(-70, -80, 140, 8, snow, HILL); faceZ(-70, 140, 8, 0, HILL, cliff)
ground(-70, -90, 140, -4, snow, PEAK); faceZ(-70, 140, -4, HILL, PEAK, cliff)
ground(17, 45.5, 21.4, 130, stones)                               # front path
ground(21.4, 46, 30.5, 48, stones); ground(28.5, 40, 30.5, 46, stones)                                  # side path to the yard pond
ground(36, 25, 42.6, 28, stones)                                # back path to the open-air bath
ground(X0, Z0, X1, Z1, planks); ground(HX0, Z1, HX1, HZ1, planks); ground(21, Z0, X1, Z1, slate)   # rooms and the wet area round the baths
line(P(21, Z0), P(21, Z1), '#4b2f25', 3); line(P(21, Z1), P(HX1, Z1), '#4b2f25', 3)
faceX(Z0, Z1, X0, 0, WALL, inn_wall); faceZ(X0, 27, Z0, 0, WALL, inn_wall); faceZ(27, X1, Z0, 0, HILL, cliff)   # the spring side is bare mountain rock
for a, b in ((P(X0, Z0, WALL + 6), P(X0, Z1, WALL + 6)), (P(X0, Z0, WALL + 6), P(27, Z0, WALL + 6))):
    line(a, b, '#8f6248', 4); line((a[0], a[1] - 5), (b[0], b[1] - 5), '#f3f7fd', 7); line((a[0], a[1] + 3), (b[0], b[1] + 3), '#38231d', 2)
for part in ('layout', 'people', 'finish', 'plots', 'ui', 'expand'):
    exec(open(part + '.py', encoding='utf8').read())
