# Positions are tiles of the 84x84 map; plots of 12x12 start at x = -12 and z = -4. Big things are drawn by depth (x + z).
ROOMS = ((6, 'snow', '#5f83b8', '#87a8d4'), (11, 'camellia', '#b04a55', '#d0737a'), (16, 'plum', '#b5708f', '#dba0b8'))
# ---------- spring and water: open channel loses 1 degree every 2 tiles, roofed every 4 ----------
def spring_base():
    ground(27.6, 3.4, 34.4, 8, slate, HILL)
add(31.5, spring_base)
def hill_pool():
    pts = [(x, z) for x, z in ring(28.6, 3.9, 33.6, 7.3, 1.5, .03, 4)]
    iso.paint([P(x, z, HILL) for x, z in pts], '#39435a'); iso.paint([P(31.1 + (x - 31.1) * .95, 5.6 + (z - 5.6) * .95, HILL) for x, z in pts], at_level(water('#4fb9b4', '#74d2c6', '#a5e7d7', '#f2fffa'), HILL))
add(33, hill_pool)
last = (0, 0)
for i, (x, z) in enumerate(ring(28.6, 3.9, 33.6, 7.3, 1.5, .03, 4, .1)):
    if math.hypot(x - last[0], z - last[1]) > .95 and not (28.8 < x < 30.4 and z > 6.6) and not (x > 33 and 4.6 < z < 6.2):
        last = (x, z)
        add(33.2 + (x + z) / 100 if x + z < 37 else 37 + (x + z) / 1000, lambda x=x, z=z, i=i: blob(P(x, z, HILL)[0], P(x, z, HILL)[1] + 8, 46 + int(26 * rnd(i, 3)), 32 + int(16 * rnd(i, 4)), GREYROCK, i, .4))
add(37.2, lambda: [STEAM.append((*P(31 + dx, 5.6, HILL + 16), 66, 1.)) for dx in (-1.2, .2, 1.4)] and TAGS.append((P(31.2, 5.6, HILL), 48, 1)))
add(37.4, lambda: channel(29, 7, 0, HILL))
def fall():
    faceZ(29.15, 29.85, 8, 4, HILL + 5, lambda u, h: pick(['#52b5c2', '#7fd0d4', '#c9f3f2', '#ffffff'], rnd(np.floor(u * 14), np.floor(h / 9)) * 4)); box(28.9, 7.9, 30.1, 8.25, HILL - 6, HILL + 4, '#8f6041', '#6d4533', '#5a3826', '#38231d')
    for dx in (0, .4):
        STEAM.append((*P(29.3 + dx, 8.5, 10), 30, .9))
add(37.8, fall)
for i in range(18):
    n = i + 2; add(29 + 8 + i + .9, lambda i=i, n=n: channel(29, 8 + i, math.ceil(48 - n / 2) if n % 2 == 0 else 0))
def bridge(z):
    box(28.6, z, 30.4, z + 1.6, 9, 14, lambda x, v: planks(v, x), '#74492f', '#5f3a27', '#3b241b', '#cf9b70')
add(29.5 + 15.4 + .8, lambda: bridge(15)); add(29.5 + 22.2 + .8, lambda: bridge(21.6))
for n in range(1, 27):                                                                                  # 26 roofed tiles to the open-air bath
    x, z = (33 + n, 5) if n <= 12 else (45, n - 7); up = z < 8
    add(x + z + (.3 if up else 1), lambda x=x, z=z, n=n, up=up: roofed(x, z, math.ceil(48 - n / 4) if n % 5 == 2 else 0, HILL if up else 0, 'x' if n <= 12 else 'z', n in (12, 14, 26)))
def fall2():
    faceZ(45.15, 45.85, 8, 6, HILL + 3, lambda u, h: pick(['#52b5c2', '#7fd0d4', '#c9f3f2', '#ffffff'], rnd(np.floor(u * 14), np.floor(h / 9)) * 4)); STEAM.append((*P(45.5, 8.6, 10), 30, .8))
add(53.6, fall2)
# ---------- guest rooms ----------
for x, mark, a, b in ROOMS:
    add(x + 10, lambda x=x, mark=mark, a=a, b=b: room(x, 8, mark, a, b)); add(x + 5 + 10.4, lambda x=x: partition(x + 5, 8)); add(x + 15.4, lambda x=x, mark=mark: door(x, 13, mark))
# ---------- baths ----------
def steam_over(x0, z0, x1, z1, n, seed):
    for k in range(n):
        STEAM.append((*P(x0 + 1 + rnd(k, seed) * (x1 - x0 - 2), z0 + .8 + rnd(k, seed, 2) * (z1 - z0 - 2), 20), 40 + int(26 * rnd(k, seed, 3)), .6 + .25 * float(rnd(k, seed, 4))))
def label(x, z, name, t, h=0):
    LABELS.append((P(x, z, h), name, t))
LABELS = []
rock_bath(21.6, 8.9, 28.5, 15, HOT, BASALT, 3, 1.8, 0, 1.05); add(38.9, lambda: spout(29.1, 10.6)); steam_over(21.6, 8.9, 28.5, 15, 9, 1); label(22.4, 14.9, '온설탕', 46)
tub(23.2, 17.4, 28.7, 21.6, WARM); add(47.4, lambda: spout(29.1, 18.6, 40)); steam_over(23.2, 17.4, 28.7, 21.6, 5, 2); label(24.6, 21.6, '나무탕', 42, 12)
tub(30.9, 16.2, 35, 21.4, WARM); steam_over(30.9, 16.2, 35, 21.4, 4, 3); label(35.2, 17.3, '나무탕', 42, 30)
rock_bath(21.6, 24, 28.5, 30.3, MILD, PALEROCK, 5, 2.6, 0, .9); add(54.4, lambda: spout(29.1, 25.5)); steam_over(21.6, 24, 28.5, 30.3, 6, 4); label(22.4, 30.2, '치유의 탕', 39)
rock_bath(42, 20, 54, 30.2, WARM, GREYROCK, 7, 4., .44, 1.35, .8); steam_over(42, 20, 54, 30.2, 11, 5); label(43.4, 29.2, '유키노유', 42)
for dx, (w, hh, sd) in zip((0, .9, -.8), ((96, 62, 21), (58, 36, 22), (50, 32, 23))):                    # islet with a little pine and a lantern
    add(48.6 + 24 + dx * .3, lambda dx=dx, w=w, hh=hh, sd=sd: blob(P(48.6 + dx, 24 - dx * .4)[0], P(48.6 + dx, 24)[1] + 10, w, hh, GREYROCK, sd, .46))
add(73, lambda: pine(*P(48.3, 23.7, 34), .62, 5)); add(73.4, lambda: stone_lantern(49, 23))
for i, (a, b) in enumerate(((23.4, 12.1), (26.2, 25.6), (24.2, 27.8), (27, 28.2), (23.2, 26))):                          # yuzu floating in the healing bath
    if i:
        add(a + b, lambda a=a, b=b: (lambda s, d: (d.ellipse([s[0] - 6, s[1] - 8, s[0] + 5, s[1] + 2], fill='#f0b43a', outline='#b9772a'), d.rectangle([s[0] - 3, s[1] - 6, s[0] - 1, s[1] - 5], fill='#ffe39a')))(P(a, b), ImageDraw.Draw(img)))
# screens, washing places, small things in the wet area
add(42.6, lambda: screen(22.4, 16.5, 5.6)); add(45.2, lambda: screen(22.4, 23.1, 5.6)); add(47, lambda: screen(31, 14.9, 4.2))
def wash(x, z, n):
    for i in range(n):
        a = z + i * 1.5; box(x, a, x + .55, a + .55, 0, 13, planks, '#93603c', '#78492f', '#3b241b', '#e0b487'); bucket(x - .55, a + .5)
add(45.4, lambda: wash(34.6, 9.4, 4)); add(43.4, lambda: (bucket(33.4, 9.2, 3), bucket(32.8, 9.2, 2)))
def wash_wall():
    for i in range(4):
        s = P(35.9, 9.8 + i * 1.5, 0)
add(43, lambda: box(31.3, 8.2, 34.4, 8.9, 0, 52, '#8f6041', lambda u, h: np.where((h % 17 < 2)[:, None], rgb('#a8734a'), rgb('#4b2f25')), '#5a3826', '#38231d', '#b98256'))
def towels():
    d = ImageDraw.Draw(img)
    for i in range(5):
        for k in range(3):
            s = P(31.6 + i * .58, 8.9, 5 + k * 17); d.rectangle([s[0] - 6, s[1] - 9, s[0] + 6, s[1]], fill=['#f5efe2', '#8fb7d9', '#e7a3ad'][(i + k) % 3]); d.line([s[0] - 6, s[1] - 5, s[0] + 6, s[1] - 5], fill='#ffffff')
add(43.1, towels)
# ---------- kitchen, dining ----------
TILE = lambda u, h: pick(['#c9d2da', '#e3e9ee', '#f0f4f6'], np.where((u * 3 % 1 < .07) | (h % 9 < 1), 0, 1 + (rnd(np.floor(u * 3), np.floor(h / 9)) > .6)))
def kitchen():
    ground(12, 16.4, 18, 20.6, lambda x, z: pick(['#8d97a6', '#a9b3c0', '#b8c1cc'], np.where((x * 1.5 % 1 < .05) | (z * 1.5 % 1 < .05), 0, 1 + (np.floor(x * 1.5) + np.floor(z * 1.5)) % 2)))
    box(12, 16.4, 17.9, 17.6, 0, 32, '#8a94a4', TILE, TILE, '#39414f', '#f4f7fa'); d = ImageDraw.Draw(img)
    for i, c in enumerate(('#3f4656', '#8d4a3a', '#3f4656', '#4c6f7d')):
        x = 12.8 + i * 1.4; s = P(x, 17, 34); d.ellipse([s[0] - 19, s[1] - 16, s[0] + 18, s[1] + 4], fill=c); d.rectangle([s[0] - 19, s[1] - 24, s[0] + 18, s[1] - 6], fill=c); d.rectangle([s[0] - 19, s[1] - 24, s[0] - 16, s[1] - 6], fill='#aab3c4'); d.ellipse([s[0] - 19, s[1] - 33, s[0] + 18, s[1] - 14], fill=['#6d778a', '#e9d8a8', '#f4efe2', '#d98b5a'][i], outline='#262b38')
        STEAM.append((s[0], s[1] - 38, 26, .8)); f = P(x, 17.6, 9); d.rectangle([f[0] - 8, f[1] - 8, f[0] + 7, f[1]], fill='#ff9b3d'); d.rectangle([f[0] - 4, f[1] - 6, f[0] + 3, f[1]], fill='#ffe07a')
    GLOW.append((*P(15, 18, 12), 150, .8))
add(30.5, kitchen)
def crates():
    for i, (x, z, c) in enumerate(((18.35, 16.6, '#e08a4a'), (18.35, 17.7, '#7dbd74'), (18.35, 18.8, '#e7d27a'))):
        box(x, z, x + .95, z + .95, 0, 18, '#5a3826', '#a8734a', '#8b5a39', '#3b241b', '#d6a479'); s = P(x + .48, z + .48, 18); d = ImageDraw.Draw(img)
        for k in range(7):
            a, b = s[0] - 16 + int(rnd(i, k) * 26), s[1] - 9 + int(rnd(i, k, 2) * 9); d.ellipse([a, b - 4, a + 9, b + 4], fill=c, outline='#4a2d20')
add(36, crates)
def counter():
    box(12, 20, 18, 20.9, 0, 30, planks, wood_wall, wood_wall, '#3b241b', '#cf9b70')
    for x, f in ((12.6, '#f0c56a'), (13.5, '#e8eef2'), (14.6, '#d98b5a'), (16.1, '#f0c56a'), (17.2, '#e8eef2')):
        bowl(x, 20.45, 30, f)
    d = ImageDraw.Draw(img)
    for x in (12.05, 17.95):
        s = P(x, 20.8, 30); d.rectangle([s[0] - 3, s[1] - 84, s[0] + 2, s[1]], fill='#4b2f25'); d.line([s[0] - 3, s[1] - 84, s[0] - 3, s[1]], fill='#7a513c')
    line(P(12, 20.8, 114), P(18, 20.8, 114), '#4b2f25', 6)
    for i in range(8):
        faceZ(12.1 + i * .73, 12.76 + i * .73, 20.8, 88, 111, lambda u, h: pick(['#2f4a7c', '#3b5a93'], (h + u * 3) % 9 < 2))
add(35.4, counter); add(36.4, lambda: [cushion(12.6 + i * 1.25, 21.3, '#b8443f', 12) for i in range(4)])
def low_table(x, z, w, d_, food=()):
    table(x, z, w, d_, 10, 15)
    for a, b, f in food:
        bowl(x + a, z + b, 25, f)
FOOD = ((.4, .45, '#f0c56a'), (1.1, .6, '#e8eef2'), (1.8, .45, '#d98b5a'), (2.4, 1., '#f0c56a'), (.7, 1.15, '#d98b5a'))
def tea_house():                                                                                        # 9x8 tatami hall for 16
    box(10.6, 22.8, 20, 31, 0, 10, tatami, '#8b5d3d', '#75492f', '#4b2f25')
add(33.4 + .1, tea_house)
SEATS = []
for x, z in ((11.6, 24.3), (16, 24.3), (11.6, 28), (16, 28)):
    for i in range(2):
        SEATS += [(x + .75 + i * 1.5, z - .35), (x + .75 + i * 1.5, z + 2.1)]
        add(x + i * 1.5 + z - .6, lambda x=x, z=z, i=i: cushion(x + .4 + i * 1.5, z - .75, '#5c6fa8')); add(x + i * 1.5 + z + 2.3, lambda x=x, z=z, i=i: cushion(x + .4 + i * 1.5, z + 1.75, '#5c6fa8'))
    add(x + z + 2.1, lambda x=x, z=z: low_table(x, z, 2.9, 1.6, FOOD if (x, z) != (16, 28) else ()))
def barrels():
    d = ImageDraw.Draw(img)
    for i, (x, h) in enumerate(((18.9, 10), (18.9, 46), (19.2, 10))[:2]):
        s = P(x + .4, 23.6, h); d.rectangle([s[0] - 20, s[1] - 34, s[0] + 19, s[1]], fill='#efe6d2', outline='#8a6d4c'); d.ellipse([s[0] - 20, s[1] - 41, s[0] + 19, s[1] - 25], fill='#d9b27a', outline='#8a6d4c'); d.rectangle([s[0] - 20, s[1] - 6, s[0] + 19, s[1] - 3], fill='#b98a4f'); d.rectangle([s[0] - 20, s[1] - 24, s[0] + 19, s[1] - 22], fill='#b98a4f'); emblem(s[0] - 8, s[1] - 21, 'camellia')
add(43, barrels)
# ---------- lounge ----------
def lounge():
    box(.1, 8.3, 5.9, 14.2, 0, 10, tatami, '#8b5d3d', '#75492f', '#4b2f25')
    for x, z, c in ((1.6, 9.4, '#c8674f'), (3.2, 9.4, '#d9a441'), (.9, 11, '#d9a441')):
        cushion(x, z, c)
    box(1.9, 10.3, 4.6, 12.6, 10, 24, lambda u, v: pick(['#b5434a', '#c95a5a', '#e7c9a0'], np.where((u * 2 % 1 < .1) | (v * 2 % 1 < .1), 2, (np.floor(u * 2) + np.floor(v * 2)) % 2)), '#a23b44', '#8c313c', '#54202c')
    box(2.2, 10.6, 4.3, 12.3, 24, 29, planks, '#74492f', '#5f3a27', '#3b241b', '#cf9b70'); s = P(3.2, 11.4, 29); d = ImageDraw.Draw(img); d.ellipse([s[0] - 17, s[1] - 10, s[0] + 16, s[1] + 4], fill='#7a513c')
    for dx, dy in ((-9, -11), (0, -13), (6, -9), (-3, -19)):
        d.ellipse([s[0] + dx - 6, s[1] + dy, s[0] + dx + 6, s[1] + dy + 10], fill='#f0953a', outline='#b9662a'); d.rectangle([s[0] + dx - 2, s[1] + dy + 2, s[0] + dx - 1, s[1] + dy + 3], fill='#ffd08a')
add(14, lounge); add(15.9, lambda: (cushion(4.8, 11.2, '#c8674f'), cushion(2.4, 12.9, '#d9a441'), cushion(3.8, 12.9, '#c8674f'))); add(16, lambda: partition(6, 8))
def drinks():
    box(.05, 15.2, 1.2, 18.8, 0, 64, '#8f6041', '#5a3826', lambda u, h: pick(['#3f2a22', '#54382b', '#6d4a37'], np.where(h % 21 < 2, 2, 0)), '#38231d', '#b98256'); d = ImageDraw.Draw(img)
    for j in range(8):
        for k in range(3):
            s = P(1.2, 15.55 + j * .43, 3 + 21 * k); c = ['#e7655a', '#62b5d8', '#f0c04f', '#7dbd74'][(j + k) % 4]; d.rectangle([s[0] - 3, s[1] - 12, s[0] + 3, s[1]], fill=c); d.rectangle([s[0] - 3, s[1] - 12, s[0] - 2, s[1]], fill='#ffffff'); d.rectangle([s[0] - 1, s[1] - 16, s[0] + 1, s[1] - 12], fill='#dfe9f0')
add(18, drinks)
def folding(x, z, n=4):
    """Painted folding screen."""
    for i in range(n):
        a, b = x + i * .95, (0, .35)[i % 2]; pts = [P(a, z + b, 70), P(a + .95, z + .35 - b, 70), P(a + .95, z + .35 - b, 0), P(a, z + b, 0)]; iso.paint(pts, '#e9c877' if i % 2 else '#f3d88f'); line(pts[0], pts[1], '#4b2f25', 3); line(pts[0], pts[3], '#4b2f25', 2); line(pts[1], pts[2], '#4b2f25', 2); s = ((pts[0][0] + pts[1][0]) // 2, (pts[0][1] + pts[1][1]) // 2); emblem(s[0] - 8, s[1] + 12 + (i % 2) * 8, ('plum', 'camellia')[i % 2])
add(20.6, lambda: folding(4.3, 16.2))
def big_room():
    """Room for six, 8x7."""
    box(.1, 24, 8, 31, 0, 10, tatami, '#8b5d3d', '#75492f', '#4b2f25')
    box(.25, 24.1, 1.3, 25.1, 10, 40, '#8f6041', '#6d4533', wood_wall, '#38231d', '#b98256'); vase(.8, 24.6, 40, bloom='#f0c95c')
    for j in range(2):
        for i in range(3):
            futon(1.7 + i * 2, 24.5 + j * 3.3, *(('#4f8f7a', '#7db8a2'), ('#8a6cc0', '#b19add'))[j])
add(32, big_room); add(39.2, lambda: partition(8, 24, 7))

# ---------- lobby ----------
def keyrack():
    box(18.4, 34.4, 23.6, 34.9, 0, 96, '#8f6041', wood_wall, '#5a3826', '#38231d', '#b98256'); faceZ(18.7, 23.3, 34.9, 44, 88, '#e7d2a6'); d = ImageDraw.Draw(img)
    for i, (mark, left) in enumerate((('snow', 0), ('camellia', 0), ('plum', 1))):
        s = P(19.5 + i * 1.5, 34.9, 84); emblem(s[0] - 8, s[1] + 2, mark)
        for k in range(2):
            q = (s[0] - 12 + k * 20, s[1] + 18 + k * 10); d.rectangle([q[0], q[1], q[0] + 3, q[1] + 2], fill='#4b2f25')
            if k < left:
                d.line([q[0] + 1, q[1] + 2, q[0] + 1, q[1] + 8], fill='#d8b24a', width=2); d.rectangle([q[0] - 4, q[1] + 8, q[0] + 6, q[1] + 24], fill='#8a5a39'); d.rectangle([q[0] - 3, q[1] + 9, q[0] + 5, q[1] + 22], fill='#e9b981'); d.rectangle([q[0] - 1, q[1] + 13, q[0] + 3, q[1] + 17], fill='#e58aa8')
add(55, keyrack)
def desk():
    box(18.2, 37, 23.6, 38.2, 0, 36, planks, lambda u, h: np.where((h > 31)[:, None], rgb('#b98256'), np.where(((u * 1.2) % 1 < .06)[:, None], rgb('#4b2f25'), wood_wall(u, h))), wood_wall, '#38231d', '#d6a479')
    s = P(22.9, 37.6, 36); d = ImageDraw.Draw(img); d.ellipse([s[0] - 11, s[1] - 8, s[0] + 10, s[1] + 3], fill='#b98a2f'); d.pieslice([s[0] - 11, s[1] - 20, s[0] + 10, s[1] + 5], 180, 360, fill='#f0c95c'); d.rectangle([s[0] - 2, s[1] - 24, s[0] + 1, s[1] - 20], fill='#b98a2f')
    box(20.2, 37.3, 21.3, 38, 36, 40, '#f4ecd8', '#cbbb98', '#b5a582', '#6b5744'); vase(18.8, 37.6, 36)
add(58.7, desk)
def shoes():
    box(12.05, 35, 13.2, 41, 0, 66, '#8f6041', '#5a3826', lambda u, h: pick(['#33231e', '#7a513c', '#9a6b4c'], np.where((h % 22 < 2) | (u * 1.35 % 1 < .06), 1, np.where(h % 22 > 20, 2, 0))), '#38231d', '#b98256'); d = ImageDraw.Draw(img)
    for j in range(8):
        for k in range(3):
            if rnd(j, k, 8) > .42:
                s = P(13.2, 35.35 + j * .74, 3 + 22 * k); c = ['#2d3350', '#7a3140', '#e9edf4', '#a8643e', '#3c4257'][int(rnd(j, k) * 5)]; d.rectangle([s[0] - 9, s[1] - 9, s[0] - 3, s[1]], fill=c); d.rectangle([s[0] + 1, s[1] - 14, s[0] + 7, s[1] - 5], fill=c)
add(51, shoes)
def hearth():
    """Sunken hearth with benches for people who wait."""
    box(4, 17.4, 8, 20.6, 0, 8, planks, '#74492f', '#5f3a27', '#3b241b', '#cf9b70'); box(5.1, 18.2, 6.9, 19.8, 8, 14, '#5d6880', '#4b556b', '#3e475b', '#2b3142', '#8fa0ba'); ground(5.35, 18.42, 6.65, 19.58, '#2a2028', 14); s = P(6, 19, 14); d = ImageDraw.Draw(img)
    d.line([s[0] - 16, s[1] + 2, s[0] + 15, s[1] - 5], fill='#6d4533', width=6); d.line([s[0] - 14, s[1] - 6, s[0] + 16, s[1] + 3], fill='#5a3826', width=6)
    for dx, h, c in ((-11, 18, '#ff8a34'), (-2, 32, '#ffb84a'), (8, 20, '#ff8a34'), (-2, 16, '#fff0a8')):
        d.polygon([(s[0] + dx - 8, s[1] - 2), (s[0] + dx + 8, s[1] - 2), (s[0] + dx, s[1] - 2 - h)], fill=c)
    GLOW.append((s[0], s[1] - 10, 210, 1.)); STEAM.append((s[0], s[1] - 40, 24, .5))
add(24.6, hearth); add(22.4, lambda: [cushion(4.2, 17.6 + i * 1.1, '#c8674f', 8) for i in range(3)]); add(27.6, lambda: [cushion(7.2, 17.6 + i * 1.1, '#d9a441', 8) for i in range(3)])
def plant(x, z, k=1.4, c=('#8fbf7a', '#5f9a62', '#3f7752', '#2b5544')):
    s = P(x, z); d = ImageDraw.Draw(img); q = lambda v: int(v * k); d.polygon([(s[0] - q(11), s[1] - q(12)), (s[0] + q(10), s[1] - q(12)), (s[0] + q(7), s[1] + 2), (s[0] - q(8), s[1] + 2)], fill='#3f5f8f'); d.line([s[0] - q(11), s[1] - q(12), s[0] + q(10), s[1] - q(12)], fill='#7f9fcf')
    d.rectangle([s[0] - 2, s[1] - q(26), s[0] + 1, s[1] - q(12)], fill='#5f4032')
    for dx, dy, w, h, sd in ((-9, 16, 26, 16, 2), (9, 22, 24, 15, 5), (-1, 29, 22, 14, 7)):
        blob(s[0] + q(dx), s[1] - q(dy), q(w), q(h), c, sd, edge='#234338')
for x, z in ((19.9, 14.8), (9.6, 15.2), (35.2, 24.2), (35, 31), (13, 43), (23.1, 43), (23.1, 33), (9.5, 31), (30.8, 22.8)):
    add(x + z, lambda x=x, z=z: plant(x, z))
for x, z in ((11.4, 15), (16.6, 15), (20.6, 17), (20.6, 22.4), (9.6, 23.4), (12.8, 33.2), (17.4, 34.6), (15.8, 43), (23.2, 40.4), (33, 31), (35.2, 22.6), (30.2, 31.2), (1, 22.6)):
    add(x + z, lambda x=x, z=z: lantern(x, z, 0, 54))
# ---------- cut-down front walls, entrances ----------
def stub_z(a, b, z=32):
    faceZ(a, b, z, 0, 20, lambda u, h: np.where((h > 16)[:, None], rgb('#613e2e'), np.where((u % 3 < .12)[:, None], rgb('#4b2f25'), rgb('#cdb994')))); iso.paint([P(a, z - .3, 20), P(b, z - .3, 20), P(b, z, 20), P(a, z, 20)], '#f3f7fd'); line(P(a, z, 20), P(b, z, 20), '#b9c8e0')
def stub_x(a, b, x=36):
    faceX(a, b, x, 0, 20, lambda u, h: np.where((h > 16)[:, None], rgb('#54352a'), np.where((u % 3 < .12)[:, None], rgb('#432a22'), rgb('#b8a684')))); iso.paint([P(x - .3, a, 20), P(x, a, 20), P(x, b, 20), P(x - .3, b, 20)], '#f3f7fd'); line(P(x, a, 20), P(x, b, 20), '#b9c8e0')
add(44.2, lambda: stub_z(0, 12)); add(60.2, lambda: stub_z(24, 36)); add(67.6, lambda: stub_z(30, 36)); add(60.4, lambda: stub_x(8, 25)); add(67.7, lambda: stub_x(28, 32))
add(59.6, lambda: stub_x(32, 44, 24)); add(59.4, lambda: stub_z(12, 16.4, 44)); add(67.5, lambda: stub_z(21.4, 24, 44)); add(67.4, lambda: stub_x(38, 44, 24))
def hall_wall():
    faceX(32, 44, 12, 0, WALL, inn_wall); a, b = P(12, 32, WALL + 6), P(12, 44, WALL + 6); line(a, b, '#8f6248', 4); line((a[0], a[1] - 5), (b[0], b[1] - 5), '#f3f7fd', 7); line((a[0], a[1] + 3), (b[0], b[1] + 3), '#38231d', 2)
add(44.6, hall_wall)
TILES = lambda h: (lambda u, v: pick(['#39435e', '#56627f', '#7482a0'], np.where(u * 4 % 1 < .13, 0, np.where(v > h - 6, 2, 1))))
def roof_z(a, b, z, h):
    iso.paint([P(a, z - 1.1, h + 10), P(b, z - 1.1, h + 10), P(b, z + 1.2, h), P(a, z + 1.2, h)], '#ffffff'); faceZ(a, b, z + 1.2, h - 12, h, TILES(h)); iso.paint([P(a, z + .6, h + 2), P(b, z + .6, h + 2), P(b, z + 1.2, h), P(a, z + 1.2, h)], '#dbe6f5')
def roof_x(a, b, x, h):
    iso.paint([P(x - 1.1, a, h + 10), P(x + 1.2, a, h), P(x + 1.2, b, h), P(x - 1.1, b, h + 10)], '#ffffff'); faceX(a, b, x + 1.2, h - 12, h, TILES(h)); iso.paint([P(x + .6, a, h + 2), P(x + 1.2, a, h), P(x + 1.2, b, h), P(x + .6, b, h + 2)], '#dbe6f5')
def red_lantern(x, z, h):
    q = P(x, z, h); d = ImageDraw.Draw(img); d.line([q[0], q[1] - 14, q[0], q[1]], fill='#3b2823', width=2); d.rounded_rectangle([q[0] - 14, q[1], q[0] + 13, q[1] + 38], 9, fill='#e2553f', outline='#8a2f2c'); d.rectangle([q[0] - 8, q[1] + 2, q[0] - 3, q[1] + 36], fill='#ff8f62')
    for k in range(3):
        d.line([q[0] - 13, q[1] + 10 + k * 9, q[0] + 12, q[1] + 10 + k * 9], fill='#b83c34')
    d.rectangle([q[0] - 9, q[1] - 3, q[0] + 8, q[1] + 1], fill='#3b2823'); d.rectangle([q[0] - 9, q[1] + 37, q[0] + 8, q[1] + 41], fill='#3b2823'); GLOW.append((q[0], q[1] + 18, 170, .95))
SIGN = []
def gate():
    box(16.4, 44, 21.4, 45.6, 0, 7, '#b3bdcd', '#76829a', '#65718a', '#3a4358')
    for x in (16.4, 21.4):
        box(x - .16, 43.8, x + .16, 44.15, 0, 138, '#744d38', '#5a3826', '#4b2f25', '#2f1d18')
    box(15.8, 43.75, 22, 44.2, 132, 144, '#8f6041', '#6d4533', '#5a3826', '#2f1d18')
    for i in range(6):
        faceZ(16.65 + i * .77, 17.35 + i * .77, 44.1, 92, 131, lambda u, h: pick(['#2b3f70', '#35508a'], (u * 5 + h * .25) % 5 < 1))
    s = P(18.9, 44.1, 126); emblem(s[0] - 15, s[1] - 2, 'snow', 2); roof_z(15.4, 22.4, 44, 156); red_lantern(15.7, 45.1, 128); red_lantern(22.1, 45.1, 128); SIGN.append(P(18.9, 45.2, 158))
add(67.8, gate)
def backdoor():
    for z in (25, 28):
        box(35.8, z - .16, 36.2, z + .16, 0, 124, '#744d38', '#5a3826', '#4b2f25', '#2f1d18')
    box(35.75, 24.6, 36.25, 28.4, 118, 130, '#8f6041', '#6d4533', '#5a3826', '#2f1d18')
    for i in range(4):
        faceX(25.2 + i * .69, 25.83 + i * .69, 36.1, 82, 117, lambda u, h: pick(['#7c2f3d', '#95404c'], (u * 5 + h * .25) % 5 < 1))
    roof_x(24, 29, 36, 140)
add(64.3, backdoor)
# ---------- yard ----------
for x, z in ((16.5, 49), (22, 49), (16.5, 56), (22, 56), (16.5, 63), (22, 63), (16.5, 70), (22, 70), (38.2, 24.2), (38.2, 29), (41, 29.6)):
    add(x + z, lambda x=x, z=z: stone_lantern(x, z))
rock_bath(27, 34.4, 33.4, 40, ('#6fb2c9', '#93cbdb', '#bfe4ec', '#ffffff'), GREYROCK, 9, 2.2, .5, .9, .8)
add(75.2, lambda: snowman(32.8, 42.4, 2.1, '#e08a4a')); add(79.6, lambda: snowman(34.2, 45.4, 1.6, '#8a6cc0')); add(68, lambda: snowman(26, 42, 1.4, '#4f86b8')); add(69, lambda: snowman(35.2, 33.8, 1.1, '#b8443f'))
def fort(x, z):
    for k, n in ((0, 5), (1, 4)):
        for i in range(n):
            s = P(x + i * .9 + k * .45, z, k * 17); blob(s[0], s[1] + 8, 36, 24, ['#ffffff', '#eef4fc', '#d5e1f1', '#b6c7e0'], i + k * 7, edge='#8598ba')
add(82, lambda: fort(30.4, 51.6))
for f in (lambda: add(54.6, lambda: bare(*P(40.6, 14), 1.5, 12, '#e79ab2')), lambda: add(54.2, lambda: bamboo(*P(43.4, 10.8), 1.25, 4)), lambda: add(56, lambda: blob(*P(38.4, 17.6), 74, 48, GREYROCK, 5, .46)), lambda: add(56.4, lambda: blob(*P(39.6, 16.8), 44, 28, GREYROCK, 8, .46)),
          lambda: add(50.2, lambda: pine(*P(39.4, 10.8), 1.15, 31, .42)), lambda: add(58.2, lambda: snowman(42.2, 16, 1.3, '#4f86b8')), lambda: add(79, lambda: bamboo(*P(59.2, 19.8), 1.3, 9))):
    f()
# ---------- trees and rocks outside, kept clear of everything that matters ----------
ZONES = [(-2, 6, 37, 33.5), (9, 30, 25.5, 46), (23, 30, 37.5, 57.5), (11, 43, 25, 140), (23, -3.5, 49, 9), (36, 6, 48.5, 21), (36, 18, 60, 33.5), (40, 30, 57, 38)]
def free(x, z, m=1.):
    return not any(a - m < x < c + m and b - m < z < d + m for a, b, c, d in ZONES)
k = 0
for i in range(-46, 126, 4):
    for j in range(-46, 126, 4):
        x, z = i + 3.4 * float(rnd(i, j, 1)), j + 3.4 * float(rnd(i, j, 2)); sx, sy = P(x, z)
        if not (-80 < sx < W + 80 and -40 < sy < HGT + 190) or not free(x, z) or rnd(i, j, 3) < .16:
            continue
        h = PEAK if z < -4 else HILL if z < 8 else 0; kind_ = float(rnd(i, j, 4)); size = 1.05 + .5 * float(rnd(i, j, 5)); k += 1
        if abs(z + 4) < 1.6 or abs(z - 8) < 1.8:
            continue
        if kind_ < .58:
            add(x + z, lambda x=x, z=z, h=h, size=size, k=k: pine(*P(x, z, h), size, k, .3 + .22 * float(rnd(k))))
        elif kind_ < .76:
            add(x + z, lambda x=x, z=z, h=h, size=size, k=k: bare(*P(x, z, h), size * 1.05, k, '#e79ab2' if h == 0 and rnd(k, 9) > .72 else None))
        elif kind_ < .9:
            add(x + z, lambda x=x, z=z, h=h, size=size, k=k: bamboo(*P(x, z, h), size, k))
        else:
            add(x + z, lambda x=x, z=z, h=h, k=k: (blob(*P(x, z, h), 78, 52, GREYROCK, k, .46), blob(P(x, z, h)[0] + 40, P(x, z, h)[1] + 8, 46, 30, GREYROCK, k + 3, .46)))
