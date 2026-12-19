# ---------- land plots: the 84x84 map is 7x7 plots of 12x12 tiles, opened one by one ----------
lit = iso.img.copy()                                                       # the evening picture before any labels
PX, PZ, PLOT = -12, -4, 12                                                  # first corner of the plot grid in world tiles
INDOOR = {(c, r) for c in (1, 2, 3) for r in (1, 2)} | {(2, 3)}            # column, row
OPEN = INDOOR | {(3, 0), (4, 0), (2, 4), (2, 5), (2, 6), (3, 3), (3, 4), (4, 1), (4, 2), (5, 2)}
NEXT = {(c + a, r + b) for c, r in OPEN for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= c + a < 7 and 0 <= r + b < 7} - OPEN
PICKED = (1, 3)
def plot(c, r, s, m=0., face=False):
    """Corners of a plot in a picture scaled by s; m tiles of margin; face adds the rock wall under the mountain row."""
    x0, z0, x1, z1 = PX + c * PLOT + m, PZ + r * PLOT + m, PX + (c + 1) * PLOT - m, PZ + (r + 1) * PLOT - m; h = HILL if r == 0 else 0
    q = [P(x0, z0, h), P(x1, z0, h), P(x1, z1, h)] + ([P(x1, z1, 0), P(x0, z1, 0)] if face and r == 0 else []) + [P(x0, z1, h)]
    return [(x * s, y * s) for x, y in q]
def board(size):
    """The whole map as tiles: open plots bright, plots that can be opened now a little dim, the rest dark."""
    s = size[0] / W; a = np.asarray(lit.resize(size, Image.Resampling.LANCZOS)).astype(np.float32); t = np.full((*a.shape[:2], 3), (.36, .42, .62), np.float32)
    for c in range(7):
        for r in range(7):
            m = Image.new('L', size); ImageDraw.Draw(m).polygon(plot(c, r, s, face=True), fill=255); t[np.asarray(m) > 0] = (1, 1, 1) if (c, r) in OPEN else (.8, .82, .88) if (c, r) in NEXT else (.36, .42, .62)
    t[np.asarray(Image.fromarray(inside).resize(size)) > 0] = 1
    return Image.fromarray(np.clip(a * t, 0, 255).astype(np.uint8)), s
