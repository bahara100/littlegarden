# ---------- the screen for opening land: the small map cut into plots ----------
big, s = board((1690, round(1690 * HGT / W))); view = Image.new('RGB', (VW, VH), '#3b466f'); iso.img = view; d = ImageDraw.Draw(view); d.fontmode = '1'
for i in range(420):
    x, y = int(rnd(i, 1, 5) * VW), int(rnd(i, 2, 5) * VH); d.rectangle([x, y, x + 1, y + 1], fill='#566394')
AX, AY = VW // 2 - round(P(PX + 3.5 * PLOT, PZ + 3.5 * PLOT)[0] * s), 92 - round(P(PX, PZ, HILL)[1] * s); at = lambda q: [(x + AX, y + AY) for x, y in q]; S = lambda x, z, h=0: tuple(v * s + o for v, o in zip(P(x, z, h), (AX, AY)))
X9, Z9 = PX + 7 * PLOT, PZ + 7 * PLOT; rim = [S(PX, PZ, HILL), S(X9, PZ, HILL), S(X9, 8, HILL), S(X9, 8), S(X9, Z9), S(PX, Z9), S(PX, 8), S(PX, 8, HILL)]
low = lambda q, k: (q[0], q[1] + k)
d.polygon([S(PX, Z9), S(X9, Z9), low(S(X9, Z9), 26), low(S(PX, Z9), 26)], fill='#8ea3cf'); d.polygon([S(X9, Z9), S(X9, PZ, HILL), low(S(X9, PZ), 26), low(S(X9, Z9), 26)], fill='#6b7fae')
m = Image.new('L', big.size); ImageDraw.Draw(m).polygon([(x - AX, y - AY) for x, y in rim], fill=255); view.paste(big, (AX, AY), m)
def outline(q, c, w, dash=0):
    for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / dash)) if dash else 1
        for i in range(0, n, 2):
            e = min(i + 1, n); d.line([x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, x0 + (x1 - x0) * e / n, y0 + (y1 - y0) * e / n], fill=c, width=w)
for c in range(7):
    for r in range(7):
        if (c, r) not in OPEN | NEXT:
            outline(at(plot(c, r, s)), '#5d6ca0', 1)
glaze = Image.new('RGBA', view.size); g = ImageDraw.Draw(glaze)
for c, r in OPEN:                                                         # faint lines on open land, so the plots stay readable over the rooms
    q = at(plot(c, r, s)); g.line(q + q[:1], fill=(255, 250, 225, 95 if (c, r) in INDOOR else 150), width=2)
view.paste(glaze, (0, 0), glaze)
before = view.copy(); walls = Image.new('L', view.size); walls.paste(Image.fromarray(inside).resize(big.size).convert('L'), (AX, AY))
glaze = Image.new('RGBA', view.size); ImageDraw.Draw(glaze).polygon(at(plot(*PICKED, s, .25)), fill=(240, 176, 96, 150)); view.paste(glaze, (0, 0), glaze)
for c, r in sorted(NEXT, key=lambda q: q == PICKED):
    q = at(plot(c, r, s, .5)); sel = (c, r) == PICKED; outline(q, '#5a3210' if sel else '#4a5688', 7 if sel else 4); outline(q, '#ffd84a' if sel else '#fff1bf', 4 if sel else 2, 0 if sel else 9)
view.paste(before, (0, 0), walls)                                         # the inn's walls stand in front of the land behind them
for c, r in NEXT:
    q = at(plot(c, r, s, .5)); sel = (c, r) == PICKED
    x, y = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4; x, y = int(x), int(y); fill = '#ffd84a' if sel else PAPER
    d.rectangle([x - 31, y - 12, x + 30, y + 12], fill='#4a2f3a'); d.rectangle([x - 30, y - 11, x + 29, y + 11], fill=fill); d.ellipse([x - 26, y - 8, x - 10, y + 8], fill='#6f86b4'); d.ellipse([x - 25, y - 7, x - 11, y + 7], fill='#e8f1fc')
    text(x - 18, y, '+', 14, '#3f5f8f', anchor='mm'); text(x + 8, y, '60', 16, INK, anchor='mm')
for (x, y), name, c in ((S(34, PZ - 5.4, HILL), '산비탈', '#4a5675'), (S(12, Z9 + 6), '여관 터', '#8a5a39'), (S(54, Z9 + 6), '숲', '#3f6b5c')):
    pill(int(x), int(y), name, c, size=18, pad=12)
# ----- corners: what this is, money, what the colours mean, the chosen plot -----
panel(16, 16, 330, 78); text(34, 25, '설화천 넓히기', 22); text(34, 60, '12일째 아침 · 열고 싶은 구역을 눌러요', 13, SOFT)
MX = VW - 314
panel(MX, 16, 298, 92); d.ellipse([MX + 14, 26, MX + 35, 47], fill='#39426a'); d.ellipse([MX + 15, 27, MX + 34, 46], fill='#e8f1fc'); emblem(MX + 17, 29, 'snow', 1); text(MX + 42, 25, '640', 20); text(MX + 84, 29, '송이', 15, SOFT)
text(MX + 18, 56, '연 구역', 13, SOFT); text(MX + 281, 54, f'{len(OPEN)} / 49', 16, anchor='ra'); d.rectangle([MX + 16, 80, MX + 281, 91], fill='#d9c9ab'); d.rectangle([MX + 17, 81, MX + 17 + int(263 * len(OPEN) / 49), 90], fill='#62a8d0'); d.rectangle([MX + 17, 81, MX + 17 + int(263 * len(OPEN) / 49), 83], fill='#a9d8ee')
panel(16, VH - 176, 372, 160)
for i, (c, e, a, b) in enumerate((('#dfe9f7', '#8ea3cf', '연 구역', '시설, 물길, 길을 놓을 수 있어요'), ('#a9b9dc', '#fff1bf', '지금 열 수 있는 구역', '연 구역과 맞닿아 있어요'), ('#4c5a88', '#5d6ca0', '아직 못 여는 구역', '옆 구역부터 열어야 해요'))):
    y = VH - 151 + i * 46; d.polygon([(32, y + 11), (54, y), (76, y + 11), (54, y + 22)], fill=c); d.line([(32, y + 11), (54, y), (76, y + 11), (54, y + 22), (32, y + 11)], fill='#4a5688', width=4); d.line([(32, y + 11), (54, y), (76, y + 11), (54, y + 22), (32, y + 11)], fill=e, width=2); text(90, y - 6, a, 15); text(90, y + 14, b, 12, SOFT)
QX, QY = VW - 388, VH - 286
panel(QX, QY, 372, 270, '#fff8df', '#c98a1f'); text(QX + 18, QY + 12, '여관 앞 빈터', 20); text(QX + 354, QY + 18, '12×12칸', 14, SOFT, anchor='ra')
for i, (a, b, on) in enumerate((('실내로 짓기', '바닥과 벽이 이어져요', True), ('마당으로 두기', '눈밭 그대로 써요', False))):
    x = QX + 16 + i * 172; d.rectangle([x, QY + 50, x + 165, QY + 110], fill='#c98a1f' if on else '#cdbb98'); d.rectangle([x + 2, QY + 52, x + 163, QY + 108], fill='#ffe9ae' if on else '#f4ead2'); text(x + 83, QY + 70, a, 16, INK if on else SOFT, anchor='mm'); text(x + 83, QY + 93, b, 12, SOFT, anchor='mm')
text(QX + 18, QY + 124, '나무탕 둘과 넉넉한 길이 들어가요', 14); text(QX + 18, QY + 146, '마당으로 바꾸는 건 나중에도 할 수 있어요', 12, SOFT)
text(QX + 18, QY + 176, '열고 나면', 13, SOFT); text(QX + 354, QY + 173, '640 → 580송이', 16, anchor='ra')
d.rectangle([QX + 16, QY + 206, QX + 355, QY + 252], fill='#8a4f14'); d.rectangle([QX + 18, QY + 208, QX + 353, QY + 250], fill='#e58f2c'); d.rectangle([QX + 18, QY + 208, QX + 353, QY + 210], fill='#ffd08a'); text(QX + 186, QY + 229, '60송이로 구역 열기', 18, '#ffffff', anchor='mm')
# ----- bottom: the tabs of the edit mode -----
TABS = ('짓기', '옮기기', '꾸미기', '넓히기', '보관함'); TX = VW // 2 - 235
panel(TX - 8, VH - 74, 486, 58)
for i, n in enumerate(TABS):
    on = n == '넓히기'; x = TX + 2 + i * 93; d.rectangle([x, VH - 65, x + 88, VH - 27], fill='#e58f2c' if on else '#ece0c6'); d.rectangle([x, VH - 65, x + 88, VH - 64], fill='#ffd08a' if on else '#fffaf0'); text(x + 44, VH - 46, n, 15, '#ffffff' if on else SOFT, anchor='mm')
view.save('../mockup-expand.png'); print('land', len(OPEN), 'open,', len(NEXT), 'can be opened now')
