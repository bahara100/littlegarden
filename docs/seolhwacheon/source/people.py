# 20 guests of stage 3: the 8 characters with art, and grey stand-ins for the 12 that have none yet.
BODY = ART + 'garden-body-head85-v1/'
HEAD = {'neon': 'neon-vision-eye-idle-96-v1', 'scarlet': 'scarlet2-base-v2', 'anis': 'anis-star-idle-96-v1', 'rapunzel': 'rapunzel-sanctuary-idle-96-v1'}
PEOPLE = {'neon': (20.3, 20.3), 'rapi': (32.2, 29.2), 'snow': (16.75, 23.9), 'momo': (34.8, 38.6), 'lulu': (34.6, 42.6), 'ludmilla': (20.9, 36.1), 'mica': (32.4, 12.4),
          'scarlet': (45.3, 25), 'anis': (25.3, 13), 'rapunzel': (25.2, 19.1)}


def person(x, z, f, flip=False, foot=115):
    add(x + z + .05, lambda: sprite(f, x, z, 0, flip, None, foot))
def ripples(s):
    d = ImageDraw.Draw(img); d.arc([s[0] - 25, s[1] - 7, s[0] + 24, s[1] + 7], 8, 172, fill='#eafdff'); d.arc([s[0] - 33, s[1] - 9, s[0] + 32, s[1] + 11], 25, 155, fill='#9adbe6')
def bather(who, x, z, h=0, flip=False):
    """Only the head shows; everything below the neck is under water."""
    def f():
        s = P(x, z, h); sprite(ART + HEAD[who] + '/head-se.png', x, z, 0, flip, 77, 76, s); ripples(s)
    add(x + z + .1, f)
def stand_in(x, z, h=0, style='short', tone=0, towel=None, flip=False):
    def f():
        s = P(x, z, h); sprite(stand_in_body(BODY + 'idle-se.png', style, tone), x, z, 0, flip, 53, 52, s); ripples(s); d = ImageDraw.Draw(img)
        if towel:
            d.rectangle([s[0] - 12, s[1] - 46, s[0] + 9, s[1] - 35], fill='#7d88ab'); d.rectangle([s[0] - 11, s[1] - 45, s[0] + 8, s[1] - 36], fill=towel); d.line([s[0] - 11, s[1] - 40, s[0] + 8, s[1] - 40], fill='#c9d3e6')
    add(x + z + .1, f)


person(*PEOPLE['neon'], A('neon/v1/idle-se.png')); person(*PEOPLE['rapi'], A('rapi/v1/idle-se.png'))
person(*PEOPLE['momo'], A('garden/base-walk-v2/momo/idle-se.png'), foot=91); person(*PEOPLE['lulu'], A('garden/base-walk-v2/lulu/idle-sw.png'), foot=91)
person(*PEOPLE['ludmilla'], stand_in_body(BODY + 'idle-sw.png', 'short', 3), foot=91); person(*PEOPLE['mica'], stand_in_body(BODY + 'idle-sw.png', 'short', 3), foot=91)
add(sum(PEOPLE['snow']) + .2, lambda: sprite(A('snow-white/v3/sit-se.png'), *PEOPLE['snow'], 12, True, None, 111))
bather('scarlet', *PEOPLE['scarlet']); bather('anis', *PEOPLE['anis']); bather('rapunzel', *PEOPLE['rapunzel'], 19)
for a in ((23.3, 11.2, 0, 'bun', 0), (26.7, 10.6, 0, 'short', 1, '#f2a3b5', True), (27, 20.2, 19, 'bob', 2, '#ffffff', True), (32.3, 18, 19, 'short', 0, '#8fb7d9'), (33.7, 20, 19, 'bun', 1, None, True),
          (23.6, 26.6, 0, 'bob', 1, '#ffffff'), (26.2, 28.3, 0, 'tail', 0), (47, 28, 0, 'short', 2, '#8fb7d9', True), (51.3, 25.6, 0, 'bun', 0, None, True)):
    stand_in(*a)
for x, z, f, dep, style, tone in ((18.25, 23.9, 'sit-sw', 42.4, 'bob', 1), (12.35, 23.9, 'sit-sw', 36.5, 'long', 0), (2.6, 13.1, 'sit-ne', 16.3, 'tail', 2)):
    add(dep, lambda x=x, z=z, f=f, style=style, tone=tone: sprite(stand_in_body(BODY + f + '.png', style, tone), x, z, 12, False, None, 89))
add(73.4, lambda: rabbit(41.4, 32)); add(75.6, lambda: rabbit(42.8, 32.8, True)); add(85, lambda: rabbit(53.6, 31.4)); add(77.8, lambda: rabbit(56.4, 21.4, True))
