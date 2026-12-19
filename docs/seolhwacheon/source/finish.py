for _, fn in sorted(todo, key=lambda t: t[0]):
    fn()
# ---------- evening light: blue outside, warm inside ----------
yy, xx = np.mgrid[0:HGT, 0:W].astype(np.float32)
m = Image.new('L', (W, HGT)); ImageDraw.Draw(m).polygon([P(X0, Z1, WALL + 8), P(X0, Z0, WALL + 8), P(27, Z0, WALL + 8), P(27, Z0, HILL), P(X1, Z0, HILL), P(X1, Z0), P(X1, Z1), P(X0, Z1)], fill=255); ImageDraw.Draw(m).polygon([P(HX0, HZ1, WALL + 8), P(HX0, Z1, WALL + 8), P(HX1, Z1), P(HX1, HZ1), P(HX0, HZ1)], fill=255); inside = np.asarray(m) > 0
glowmap = np.zeros((HGT, W), np.float32)
for x, y, r, k in GLOW + [(*P(31, 5.5, HILL), 190, .35), (*P(48, 24.8), 330, .5), (*P(18.9, 44), 250, .7), (*P(36, 26.5), 170, .6)]:
    w = (slice(max(0, int(y - r)), max(0, int(y + r))), slice(max(0, int(x - r * 1.35)), max(0, int(x + r * 1.35)))); c = np.clip(1 - np.hypot((xx[w] - x) / 1.35, yy[w] - y) / r, 0, 1) * k
    glowmap[w] = np.maximum(glowmap[w], c) + c * .25
dither = np.array([[0, 2], [3, 1]])[yy.astype(int) // 2 % 2, xx.astype(int) // 2 % 2] / 4 - .375
glowmap = np.clip(np.round(glowmap * 7 + dither * .55) / 7, 0, 1.1)[..., None]
a = np.asarray(iso.img).astype(np.float32) * (np.where(inside[..., None], (.98, .92, .85), (.665, .765, .925)) + glowmap * np.where(inside[..., None], (.20, .13, .02), (.42, .25, -.04)))
a = np.clip(a, 0, 255)
# ---------- steam in 2px blocks ----------
h2, w2 = HGT // 2, W // 2; fog = np.zeros((h2, w2))
for i, (x, y, r, k) in enumerate(STEAM):
    for j in range(5):
        cx, cy, rr = (x + (rnd(i, j, 1) - .5) * r * 1.3) / 2, (y - j * r * .34) / 2, r * (.5 + .34 * rnd(i, j, 2)) / 2; R = int(rr * 1.3) + 2
        ya, yb, xa, xb = max(0, int(cy) - R), min(h2, int(cy) + R), max(0, int(cx) - R), min(w2, int(cx) + R)
        if yb > ya and xb > xa:
            y2, x2 = np.mgrid[ya:yb, xa:xb]; fog[ya:yb, xa:xb] = np.maximum(fog[ya:yb, xa:xb], k * (1 - .11 * j) * np.clip(1.25 - np.hypot(x2 - cx, (y2 - cy) * 1.25) / rr, 0, 1))
y2, x2 = np.mgrid[0:h2, 0:w2]; fog = np.floor(np.clip(fog + (rnd(x2 // 2, y2 // 2) - .5) * .12 * (fog > 0), 0, 1) * 4) / 4 * .42
fog = np.repeat(np.repeat(fog, 2, 0), 2, 1)[..., None]; a = a * (1 - fog) + np.array((246, 250, 255)) * fog
# ---------- falling snow (kept off the open rooms) ----------
for i in range(3900):
    x, y, s = int(rnd(i, 1, 9) * W), int(rnd(i, 2, 9) * HGT), 2 + (rnd(i, 3, 9) > .72)
    if not inside[min(y, HGT - 1), min(x, W - 1)]:
        a[y:y + s, x:x + s] = a[y:y + s, x:x + s] * .15 + np.array((255, 255, 255)) * .85
iso.img.paste(Image.fromarray(a.astype(np.uint8)))
