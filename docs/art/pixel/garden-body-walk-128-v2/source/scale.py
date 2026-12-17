"""128px walk base V2, step 1: nearest-neighbour enlargement of the approved 96px walks
and automatic thinning of lines that the enlargement doubled. Writes raw-scaled/*.png (plain enlargement) and base-{se,ne}-N.png."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ART = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1]
# Same size and offset as the hidden reference of V1 (frames.json targets.*.ref): chosen there
# so the neck and the lowest sole land on the Snow White idle's neck and y114.
SOURCES = {
    'se': (115, (4, 8), [ART / f'garden-body-walk-se-v20/frame-{n}.png' for n in range(1, 5)]),
    'ne': (98, (16, 22), [ART / f'garden-body-walk-ne-v8/manual-edit-2026-10-18/user_000{n}.png' for n in range(4)]),
}
LINE = {0x27052d, 0x1d0126, 0x19011e, 0x3d173b, 0x593950}

def key(px):
    return (int(px[0]) << 16) | (int(px[1]) << 8) | int(px[2])

def index_map(src, size):
    """Source index of each destination row/column, as PIL's NEAREST resize uses."""
    return np.minimum(((np.arange(size) + 0.5) * src / size).astype(int), src - 1)

def is_line(a):
    k = (a[..., 0].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 2].astype(int)
    return np.isin(k, list(LINE)) & (a[..., 3] > 0)

def thin(src, dst, rows, cols):
    """For each doubled source row (and column), keep a thin line one pixel thick: the copy on the
    side of an opaque non-line neighbour takes that neighbour's colour. A copy is kept when removing
    it would split the line locally (diagonal steps)."""
    s_line = is_line(src)
    h, w = src.shape[:2]
    out = dst.copy()
    for axis, idx in ((0, rows), (1, cols)):
        for d in range(1, len(idx)):
            if idx[d] != idx[d - 1]:
                continue  # not a duplicated row/column
            r = idx[d]
            for t in range(dst.shape[1 - axis]):
                # position in the other axis -> source coordinate
                o = (cols if axis == 0 else rows)[t]
                sy, sx = (r, o) if axis == 0 else (o, r)
                if not s_line[sy, sx]:
                    continue
                def at(dy, dx):
                    y, x = sy + dy, sx + dx
                    if 0 <= y < h and 0 <= x < w: return src[y, x]
                    return np.zeros(4, np.uint8)
                before = at(-1, 0) if axis == 0 else at(0, -1)
                after = at(1, 0) if axis == 0 else at(0, 1)
                if key(before) == key(src[sy, sx]) and before[3] or key(after) == key(src[sy, sx]) and after[3]:
                    continue  # already a thick line in the source
                fill_after = after[3] > 0 and not is_line(after[None, None])[0, 0]
                fill_before = before[3] > 0 and not is_line(before[None, None])[0, 0]
                if fill_after:
                    pos, colour = d, after  # later copy takes the inside colour
                elif fill_before:
                    pos, colour = d - 1, before
                else:
                    continue
                yx = (pos, t) if axis == 0 else (t, pos)
                old = out[yx].copy()
                out[yx] = colour
                # keep the line connected: compare line components in a 5x5 window
                y0, x0 = max(yx[0] - 2, 0), max(yx[1] - 2, 0)
                win_new = is_line(out[y0:yx[0] + 3, x0:yx[1] + 3])
                win_old = win_new.copy(); win_old[yx[0] - y0, yx[1] - x0] = True
                eight = np.ones((3, 3))
                if ndi.label(win_new, eight)[1] > ndi.label(win_old, eight)[1]:
                    out[yx] = old
    return out

HEAD_SIZE = 115  # rear head uses the front's scale so both heads are the same size (user, 2026-12-17)

def rear_head(src, size, ox, oy, canvas):
    """The rear body is enlarged only 96->98, which left its head 46px wide against 57px in front.
    Cut the head off above its bottom outline (row 44, or 43 when the head bobs up), enlarge it
    96->115 with the same thinning, and hang it on the same neck point: the bottom of the head and
    the neck column keep their place, the head grows up and sideways."""
    top = int(np.nonzero(src[..., 3].any(1))[0].min())
    cut = 44 + (top - 2)
    head = src.copy(); head[cut + 1:] = 0
    assert ndi.label(head[..., 3] > 0, np.ones((3, 3)))[1] == 1, 'head above the cut must be one piece'
    body_rows = index_map(96, size)
    last_body_row = oy + int(np.nonzero(body_rows == cut)[0].max())
    neck_x = 16 + (49.5 * size / 96)  # neck column 49 in the 96px rear frames
    rows, cols = index_map(96, HEAD_SIZE), index_map(96, HEAD_SIZE)
    big = thin(head, head[rows][:, cols], rows, cols)
    hy = last_body_row - int(np.nonzero(rows == cut)[0].max())
    hx = int(round(neck_x - 49.5 * HEAD_SIZE / 96))
    out = canvas.copy()
    # remove the small head: destination pixels whose source row is at or above the cut
    small = np.zeros((128, 128), bool)
    small[oy:oy + size][body_rows <= cut] = True
    small[:, :ox] = False; small[:, ox + size:] = False
    out[small] = 0
    for y, x in np.argwhere(big[..., 3] > 0):
        assert 0 <= hy + y < 128 and 0 <= hx + x < 128, 'rear head leaves the canvas'
        out[hy + y, hx + x] = big[y, x]
    return out, cut, (hx, hy)

def build():
    report = {}
    for d, (size, (ox, oy), files) in SOURCES.items():
        for n, f in enumerate(files, 1):
            src = np.array(Image.open(f).convert('RGBA'))
            rows, cols = index_map(96, size), index_map(96, size)
            big = src[rows][:, cols]
            thinned = thin(src, big, rows, cols)
            canvas = np.zeros((128, 128, 4), np.uint8)
            canvas[oy:oy + size, ox:ox + size] = thinned
            if d == 'ne':
                canvas, cut, at = rear_head(src, size, ox, oy, canvas)
                report[f'{d}{n}head'] = [cut, at]
            raw = np.zeros((128, 128, 4), np.uint8)
            raw[oy:oy + size, ox:ox + size] = big
            (OUT / 'raw-scaled').mkdir(exist_ok=True)
            Image.fromarray(raw).save(OUT / 'raw-scaled' / f'{d}-{n}.png')
            Image.fromarray(canvas).save(OUT / f'base-{d}-{n}.png')
            if d == 'se':
                assert (canvas[..., 3] == raw[..., 3]).all()  # silhouette unchanged by thinning
            report[f'{d}{n}'] = int((canvas != raw).any(axis=2).sum())
    print(report)

if __name__ == '__main__':
    build()
