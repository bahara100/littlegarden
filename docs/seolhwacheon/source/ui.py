# ---------- the two pictures: the whole map, then one game screen ----------
from PIL import ImageFilter, ImageFont
d = ImageDraw.Draw(iso.img); d.fontmode = '1'
B = {s: ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', s) for s in (12, 13, 14, 15, 16, 18, 20, 22, 26, 34)}
INK, SOFT, PAPER, EDGE = '#4a2f2a', '#8a6d60', '#fbf3e0', '#6b4433'
KIND = {'hot': ('#d8503f', '#fff3e6'), 'warm': ('#e58f2c', '#fffbe9'), 'mild': ('#3f97c9', '#f0fbff'), 'over': ('#8e2f3f', '#ffe3dc')}
kind = lambda t: 'over' if t >= 47 else 'hot' if t >= 44 else 'warm' if t >= 40 else 'mild'
def text(x, y, s, size=15, c=INK, anchor='la', halo=None):
    f = B[size]
    if halo:
        for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1), (0, 2), (2, 0), (-2, 0)):
            d.text((x + i, y + j), s, fill=halo, font=f, anchor=anchor)
    d.text((x, y), s, fill=c, font=f, anchor=anchor)
def panel(x, y, w, h, fill=PAPER, edge=EDGE, glow=None):
    d.rectangle([x + 4, y + 5, x + w + 3, y + h + 4], fill='#39426a')
    d.rectangle([x + 2, y, x + w - 3, y + h - 1], fill=edge); d.rectangle([x, y + 2, x + w - 1, y + h - 3], fill=edge)
    d.rectangle([x + 4, y + 2, x + w - 5, y + h - 3], fill=fill); d.rectangle([x + 2, y + 4, x + w - 3, y + h - 5], fill=fill)
    d.rectangle([x + 4, y + 2, x + w - 5, y + 3], fill='#ffffff')
    if glow:
        for i in (2, 3):
            d.rectangle([x + i, y + i, x + w - 1 - i, y + h - 1 - i], outline=glow)
def pill(cx, cy, s, c, ink='#ffffff', size=12, pad=5, edge='#3a2530'):
    w = int(d.textlength(s, font=B[size])) + pad * 2; h = size + 6; x, y = cx - w // 2, cy - h // 2
    d.rectangle([x + 1, y - 1, x + w - 2, y + h], fill=edge); d.rectangle([x - 1, y + 1, x + w, y + h - 2], fill=edge); d.rectangle([x, y, x + w - 1, y + h - 1], fill=edge)
    d.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=c); d.text((cx, cy), s, fill=ink, font=B[size], anchor='mm'); return x, y, w, h
def star(x, y, on, s=1):
    rows = ['.....#.....', '....###....', '....###....', '###########', '.#########.', '..#######..', '..#######..', '.####.####.', '.##.....##.']
    for oi, oj, c in ((1, 1, '#b98a2f' if on else '#cdbfa8'), (0, 0, '#f4bd3a' if on else '#e6dac4')):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == '#':
                    d.rectangle([x + (i + oi) * s, y + (j + oj) * s, x + (i + oi) * s + s - 1, y + (j + oj) * s + s - 1], fill=c)
def icon(name):
    """16x16 symbols in the style of the park's emote icons."""
    if name == 'fish':
        return Image.open(A('ui/emotes/grilled-fish.png')).convert('RGBA')
    if name in ('heart', 'note'):
        return Image.open(A(f'ui/emotes/{name}.png')).convert('RGBA')
    G = {'bath': ['................', '...s..s..s......', '..s..s..s.......', '...s..s..s......', '..s..s..s.......', '................', '.##############.', '.#cccccccccccc#.', '.#CccCcccCcccC#.', '.##############.', '.#bbbbbbbbbbbb#.', '.#BbbBbbBbbBbb#.', '.#BbbBbbBbbBbb#.', '..############..', '................', '................'],
         'noodle': ['..........#..#..', '.........#..#...', '........#..#....', '...yyy.#yy#.....', '..yrryyyyyyyy...', '.##############.', '.#rrrrrrrrrrrr#.', '.#RrrRrrrRrrrR#.', '..#kkkkkkkkkk#..', '..#kkkkwwkkkk#..', '...#kkkkkkkk#...', '....########....', '.....#kkkk#.....', '.....######.....', '................', '................'],
         'rice': ['................', '......###.......', '.....#www#......', '....#wwwww#.....', '....#wwwwww#....', '...#wwwwwwww#...', '...#wwwwwwww#...', '..#wwwwwwwwww#..', '..#wwnnnnnnww#..', '.#wwwnnnnnnwww#.', '.#wwwnnnnnnwwW#.', '.#wwwnnnnnnwWW#.', '..############..', '................', '................', '................'],
         'dango': ['...........##...', '..........#pp#..', '.........#pppp#.', '.........#ppPP#.', '.......###pPP#..', '......#ww###....', '.....#wwww#.....', '.....#wwWW#.....', '...###wWW#......', '..#gg####.......', '.#gggg#.........', '.#ggGG#.........', '..#GG#..........', '.##.............', '##..............', '................']}[name]
    col = {'#': '#4a2f3a', 'w': '#ffffff', 'W': '#d9dfea', 'c': '#6cc7c2', 'C': '#d8fbef', 'b': '#b98256', 'B': '#8a5a39', 'y': '#f6d985', 'r': '#e5533f', 'R': '#ff8a5c', 'k': '#3c4a74', 'n': '#2f4a42', 'p': '#f2a3b5', 'P': '#d97f96', 'g': '#a9cf7a', 'G': '#7fae58', 's': '#e2705a'}
    im = Image.new('RGBA', (16, 16))
    for j, r in enumerate(G):
        for i, ch in enumerate(r):
            if ch != '.':
                im.putpixel((i, j), (*rgb(col[ch]), 255))
    return im
def put_icon(name, x, y, s=2):
    im = icon(name).resize((16 * s, 16 * s), 0); iso.img.paste(im, (x, y), im)
def bubble(x, y, name, k=None):
    """One wish over a guest's head; the strip under the icon tells the water kind."""
    w, h = 46 if k else 42, 40 + (14 if k else 0); x0, y0 = x - w // 2, y - h - 8
    d.polygon([(x - 6, y - 10), (x + 5, y - 10), (x, y - 1)], fill='#4a2f3a'); d.rounded_rectangle([x0, y0, x0 + w - 1, y0 + h - 1], 8, fill='#4a2f3a'); d.rounded_rectangle([x0 + 2, y0 + 2, x0 + w - 3, y0 + h - 3], 6, fill='#fffdf5'); d.polygon([(x - 4, y - 11), (x + 3, y - 11), (x, y - 5)], fill='#fffdf5')
    put_icon(name, x - 16, y0 + 3)
    if k:
        d.rectangle([x0 + 5, y0 + h - 18, x0 + w - 6, y0 + h - 5], fill=KIND[k][0]); text(x, y0 + h - 12, {'hot': '뜨거운', 'warm': '따뜻한', 'mild': '미지근'}[k], 12, '#ffffff', anchor='mm')
VX, VY, VW, VH = 2168, 756, 1920, 1080                                    # the part of the world one screen shows
world = iso.img
# ----- the whole map at half size, with place names -----
small = world.resize((W // 2, HGT // 2), Image.Resampling.BOX); iso.img = small; d = ImageDraw.Draw(small); d.fontmode = '1'
for w, c in ((7, '#5a3210'), (3, '#ffd84a')):
    d.rectangle([VX // 2 - 1, VY // 2 - 1, (VX + VW) // 2, (VY + VH) // 2], outline=c, width=w)
text((VX + VW) // 2 - 12, VY // 2 + 10, '한 화면에 보이는 크기', 16, '#fff3b8', anchor='ra', halo='#5a3210')
for x, z, h, name, c in ((13.5, 10.6, 120, '객실', '#5f7fb0'), (5.6, 27.2, 60, '큰 객실', '#5f7fb0'), (3, 11.4, 60, '휴게실', '#8a5a39'), (15, 18.6, 100, '주방', '#8a5a39'), (15.3, 26.9, 40, '설화객잔', '#8a5a39'), (21, 37.6, 110, '접수대', '#8a5a39'), (25, 12, 10, '온설탕', '#d8503f'), (26, 19.5, 40, '나무탕', '#e58f2c'), (33, 18.8, 40, '나무탕', '#e58f2c'),
                         (25, 27.1, 10, '치유의 탕', '#3f97c9'), (48, 27.6, 0, '유키노유', '#e58f2c'), (31, 5.5, 130, '샘', '#8e2f3f'), (30.2, 37.6, 0, '겨울나기 옹달샘', '#4a6d9f'), (58, 46, 0, '숲', '#3f6b5c'), (15, 2, 130, '산비탈', '#4a5675'), (19.2, 59, 0, '마을에서 오는 길', '#4a5675')):
    s = P(x, z, h); pill(s[0] // 2, s[1] // 2, name, c, size=15, pad=7)
pill(SIGN[0][0] // 2, SIGN[0][1] // 2 - 6, '설화천', '#5a3826', '#ffe3a0', size=18, pad=10, edge='#d9a441')
small.save('../mockup-map.png'); mini = board((258, 140))[0]
# ----- the game screen: things that belong to places in the world -----
iso.img = world; d = ImageDraw.Draw(world); d.fontmode = '1'
def shape(polys, boxes, c, w, under=None):
    """Outline that follows the real edge of a bath, rocks included."""
    m = Image.new('L', (W, HGT)); q = ImageDraw.Draw(m)
    for p in polys:
        q.polygon(p, fill=255)
    for e in boxes:
        q.ellipse(e, fill=255)
    x0, y0, x1, y1 = m.getbbox(); at = (x0 - 12, y0 - 12); m = m.crop((*at, x1 + 12, y1 + 12)); grow = lambda k: m.filter(ImageFilter.MaxFilter(k))
    gap = np.asarray(grow(5)) > 0
    for k, col in (((5 + (w + 2) * 2, under),) if under else ()) + ((5 + w * 2, c),):
        world.paste(rgb(col), at, Image.fromarray(((np.asarray(grow(k)) > 0) & ~gap).astype(np.uint8) * 255))
pool = lambda q: [[P(x, z) for x, z in ring(*q)]]
tubbox = lambda a, b, c, e, h=26: [[P(a, b, h), P(c, b, h), P(c, b), P(c, e), P(a, e), P(a, e, h)]]
shape(pool((21.6, 24, 28.5, 30.3, 2.6)), OUTER[5], '#fff3c4', 1); shape(pool((42, 20, 54, 30.2, 4.)), OUTER[7], '#fff3c4', 1); shape(tubbox(23.2, 17.4, 28.7, 21.6), [], '#fff3c4', 1); shape(tubbox(30.9, 16.2, 35, 21.4), [], '#fff3c4', 1)
shape(pool((21.6, 8.9, 28.5, 15, 1.8)), OUTER[3], '#ffd84a', 3, '#7a4a12')
path = [(20.3, 20.3), (21.4, 19.4), (21.7, 16.8), (22.6, 15.6)]
for (a, b), (c, e) in zip(path, path[1:]):
    for t in range(6):
        x, y = P(a + (c - a) * t / 6, b + (e - b) * t / 6)
        if (a, t) > (20.3, 1) or a != 20.3:
            d.ellipse([x - 4, y - 3, x + 3, y + 2], fill='#7a4a12'); d.ellipse([x - 3, y - 2, x + 2, y + 1], fill='#ffe27a')
for (x, y), t, big in TAGS:
    pill(x, y, f'샘 {t}°' if big else str(t), *KIND[kind(t)], size=14 if big else 12, pad=7 if big else 3)
for (s, name, t), (n, cap) in zip(LABELS, ((3, 8), (2, 4), (2, 4), (2, 8), (3, 16))):
    x0, y0, w, hh = pill(s[0], s[1], f'{name} {t}°', *KIND[kind(t)], size=15, pad=8); pill(s[0], s[1] + 21, f'{n} / {cap}명', '#fffdf5', INK, size=12, pad=6)
    if t == 46:
        cx, cy = x0 + w + 16, s[1] - 1; d.ellipse([cx - 14, cy - 14, cx + 13, cy + 13], fill='#2f5f36'); d.ellipse([cx - 12, cy - 12, cx + 11, cy + 11], fill='#4fb25c'); d.line([(cx - 7, cy), (cx - 2, cy + 5), (cx + 6, cy - 5)], fill='#ffffff', width=4)
for who, h, dx, dy, *what in (('neon', 0, 0, 92, 'bath', 'hot'), ('rapi', 0, 0, 92, 'bath', 'warm'), ('snow', 12, 0, 90, 'rice'), ('scarlet', 0, 12, 72, 'heart'), ('momo', 0, 0, 88, 'note')):
    s = P(*PEOPLE[who], h); bubble(s[0] + dx, s[1] - dy, *what)
for who, name in (('ludmilla', '루드밀라'), ('mica', '미카')):
    s = P(*PEOPLE[who]); pill(s[0], s[1] - 92, name, '#46507a', '#eef1ff', size=12)
s = P(15, 20.8, 128); pill(*s, '남은 재료 6 / 17', '#fbf3e0', INK, size=14, pad=9, edge=EDGE)
pill(*SIGN[0], '설화천', '#5a3826', '#ffe3a0', size=26, pad=16, edge='#d9a441')
# ----- screen edges -----
iso.img = view = world.crop((VX, VY, VX + VW, VY + VH)); d = ImageDraw.Draw(view); d.fontmode = '1'
# ----- top left: day and weather -----
panel(16, 16, 236, 76); text(32, 25, '11일째', 20); text(104, 29, '저녁', 16, '#b8553f')
d.rectangle([176, 26, 237, 80], fill='#dfe9f7'); d.rectangle([176, 26, 237, 80], outline='#a9bad6'); emblem(191, 31, 'snow', 2); text(207, 71, '함박눈', 12, '#4a6d9f', anchor='mm')
d.rectangle([32, 60, 163, 71], fill='#d9c9ab'); d.rectangle([33, 61, 33 + int(129 * .74), 70], fill='#e58f2c'); d.rectangle([33, 61, 33 + int(129 * .74), 63], fill='#f7bd62'); d.line([97, 58, 97, 73], fill=EDGE); text(32, 74, '낮', 12, SOFT); text(163, 74, '밤', 12, SOFT, anchor='ra')
# ----- top right: money and stars -----
MX = VW - 314
panel(MX, 16, 298, 76); d.ellipse([MX + 14, 26, MX + 35, 47], fill='#39426a'); d.ellipse([MX + 15, 27, MX + 34, 46], fill='#e8f1fc'); emblem(MX + 17, 29, 'snow', 1); text(MX + 42, 25, '640', 20); text(MX + 84, 29, '송이', 15, SOFT)
star(MX + 152, 28, True, 2); text(MX + 182, 25, '184', 20); text(MX + 224, 29, '/ 290', 15, SOFT); bar = MX + 17 + int(263 * 184 / 290)
d.rectangle([MX + 16, 60, MX + 281, 69], fill='#d9c9ab'); d.rectangle([MX + 17, 61, bar, 68], fill='#f4bd3a'); d.rectangle([MX + 17, 61, bar, 63], fill='#ffe08a'); text(MX + 281, 73, '4단계 설화천까지 별 106개', 12, SOFT, anchor='ra')
# ----- left: guests with a request -----
def portrait(x, y, im, box_):
    im = im.crop(box_); t = Image.new('RGB', (54, 54), '#dbe6f5'); t.paste(im, ((54 - im.width) // 2, 54 - im.height if im.height < 54 else 0), im); iso.img.paste(t, (x, y)); d.rectangle([x - 1, y - 1, x + 54, y + 54], outline=EDGE)
face = lambda p: Image.open(A(p)).convert('RGBA')
GUESTS = [
 ('네온', '당일', 'hot', '뜨거운 탕', 'noodle', '46도 탕에 들어가기', 0, (face('neon/v1/idle-se.png'), (36, 25, 90, 79)), True),
 ('홍련', '숙박', 'warm', '따뜻한 탕', 'fish', '눈 오는 날 노천탕', 2, (face('scarlet2/approved-v6/idle-se.png'), (36, 24, 90, 78)), False),
 ('스노우화이트', '숙박', 'warm', '아무 탕이나', 'rice', '3인분 한꺼번에', 1, (face('snow-white/v3/idle-se.png'), (34, 25, 88, 79)), False),
 ('라피', '숙박', 'warm', '따뜻한 탕', 'rice', '주먹밥 싸 주기', 0, (face('rapi/v1/idle-se.png'), (34, 24, 88, 78)), False),
 ('모모 · 루루', '숙박', 'mild', '마당 놀이', 'dango', '꼭 같은 방 쓰기', 2, (face('garden/base-walk-v2/momo/idle-se.png'), (21, 5, 75, 59)), False)]
text(24, 106, '오늘의 부탁 손님', 15, '#ffffff', halo='#39426a')
for i, (name, stay, k, bath_, food, ask, got, (im, bx), sel) in enumerate(GUESTS):
    y = 130 + i * 98; panel(16, y, 236, 90, '#fff8df' if sel else PAPER, '#c98a1f' if sel else EDGE, '#ffd84a' if sel else None); portrait(26, y + 10, im, bx)
    text(90, y + 8, name, 15); c = '#5f7fb0' if stay == '숙박' else '#a8714a'; pill(229, y + 17, stay, c, size=12, pad=4, edge=EDGE)
    col = '#8a6d60' if bath_ in ('아무 탕이나', '마당 놀이') else KIND[k][0]; tw = int(d.textlength(bath_, font=B[12])) + 10; pill(90 + tw // 2, y + 39, bath_, col, size=12, edge=col); put_icon(food, 90 + tw + 6, y + 30, 1); text(90 + tw + 26, y + 32, {'noodle': '매운 국수', 'fish': '생선구이', 'rice': '주먹밥' if name == '라피' else '3인분', 'dango': '간식'}[food], 12, INK)
    text(26, y + 70, ask, 12, SOFT)
    for s_ in range(3):
        star(196 + s_ * 16, y + 70, s_ < got)
panel(16, 620, 236, 58); text(28, 627, '알아서 쉬는 손님 14명', 15); text(28, 653, '탕 11 · 식사 2 · 휴게실 1', 12, SOFT)
# ----- bottom: what is being done, time controls -----
BX, BY = VW // 2, VH - 134
panel(BX - 188, BY, 376, 44, '#fff8df', '#c98a1f'); text(BX, BY + 21, '네온을 어디로 안내할까요?', 16, anchor='mm')
panel(BX - 128, BY + 56, 256, 58)
for i, (n, on) in enumerate((('멈춤', False), ('보통', True), ('빠르게', False))):
    x = BX - 118 + i * 80; y = BY + 65; d.rectangle([x, y, x + 75, y + 39], fill='#e58f2c' if on else '#ece0c6'); d.rectangle([x, y, x + 75, y + 1], fill='#ffd08a' if on else '#fffaf0'); c = '#ffffff' if on else SOFT; cx = x + 16
    if i == 0:
        d.rectangle([cx - 5, y + 13, cx - 2, y + 26], fill=c); d.rectangle([cx + 2, y + 13, cx + 5, y + 26], fill=c)
    for q in range(i):
        d.polygon([(cx - 6 + q * 8, y + 12), (cx - 6 + q * 8, y + 27), (cx + 2 + q * 8, y + 19)], fill=c)
    text(x + (46 if i < 2 else 51), y + 19, n, 13, c, anchor='mm')
# ----- bottom right: small map, because the world is bigger than the screen -----
panel(VW - 282, VH - 164, 266, 148); view.paste(mini, (VW - 278, VH - 160)); k = 258 / W
d.rectangle([VW - 278 + VX * k, VH - 160 + VY * k, VW - 278 + (VX + VW) * k, VH - 160 + (VY + VH) * k], outline='#5a3210', width=3); d.rectangle([VW - 277 + VX * k, VH - 159 + VY * k, VW - 279 + (VX + VW) * k, VH - 161 + (VY + VH) * k], outline='#ffd84a')
view.save('../mockup-screen.png'); print('ok')
