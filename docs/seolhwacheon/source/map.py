"""Zone map of 설화천 for GAME_PLAN.md: a flat diagonal diagram, not game art. Writes ../map.png.
Grid 84x84, cut into 7x7 plots of 12x12: x runs to the lower right, z to the lower left, so (0,0) is the far top corner."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

N, PLOT = 84, 12
W, H, OX, OY = 6.5, 3.25, 560, 40
S = 2                                        # draw at 2x, then shrink for smooth edges
ZONES = [  # name, x, z, w, d, colour
    ('산비탈', 0, 0, 84, 12, '#cfd8e6'), ('여관 터', 0, 12, 48, 72, '#f1e3c8'), ('숲', 48, 12, 36, 72, '#c3d8c8')]
INDOOR = [(3, 1), (2, 2), (3, 2)]                    # plots open on the first day, column and row
YARD = [(3, 0), (2, 3), (2, 4), (2, 5), (2, 6)]
PLACES = [('샘', 40.5, 7.6, 5, 4, '#f0875f'), ('마을에서 오는 길', 29, 36, 4, 48, '#b4bfd1')]

def pt(x, z): return ((OX + (x - z) * W) * S, (OY + (x + z) * H) * S)
def quad(x, z, w, d): return [pt(x, z), pt(x + w, z), pt(x + w, z + d), pt(x, z + d)]
def font(n): return ImageFont.truetype('malgunbd.ttf', n * S)

def text(d, xy, s, n, fill='#2b2b33'):
    d.text(xy, s, font=font(n), fill=fill, anchor='mm', stroke_width=3 * S, stroke_fill='#ffffff')

def main():
    im = Image.new('RGB', (1120 * S, 610 * S), '#ffffff'); d = ImageDraw.Draw(im)
    for _, x, z, w, dd, c in ZONES:
        d.polygon(quad(x, z, w, dd), fill=c)
    for i in range(0, N + 1, 2):
        d.line([pt(i, 0), pt(i, N)], fill='#ffffff', width=1); d.line([pt(0, i), pt(N, i)], fill='#ffffff', width=1)
    for plots, c in ((INDOOR, '#e0a95f'), (YARD, '#ffffff')):
        for a, b in plots:
            d.polygon(quad(a * PLOT, b * PLOT, PLOT, PLOT), fill=c)
    for name, x, z, w, dd, c in PLACES:
        d.polygon(quad(x, z, w, dd), fill=c)
    for i in range(0, N + 1, PLOT):
        d.line([pt(i, 0), pt(i, N)], fill='#7b8194', width=S); d.line([pt(0, i), pt(N, i)], fill='#7b8194', width=S)
    for _, x, z, w, dd, _c in ZONES:
        q = quad(x, z, w, dd); d.line(q + [q[0]], fill='#3d4152', width=3 * S)
    for a, b in INDOOR:
        text(d, pt((a + .5) * PLOT, (b + .5) * PLOT), '실내', 12)
    for name, x, z, w, dd, c in PLACES:
        text(d, pt(x + w / 2, z + dd * (.5 if name == '샘' else .62)), name, 13)
    for s, x, z in (('산비탈 구역 7개', 66, 6), ('여관 터 구역 24개', 9, 56), ('숲 구역 18개', 66, 54)):
        text(d, pt(x, z), s, 17)
    im.resize((1120, 610), Image.LANCZOS).save(Path(__file__).resolve().parent.parent / 'map.png')

if __name__ == '__main__':
    main()
