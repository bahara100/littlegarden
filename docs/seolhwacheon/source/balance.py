"""Checks the numbers in GAME_PLAN.md: pace, money, beds, floor space, baths and kitchen. Run after changing a number.
FULL is the target (dozens of guests), SMALL the first release while only 8 characters exist.
Guests either stay the night or visit for the day; half of the day visitors (rounded down) only bathe and do not eat."""
import math

START = 500                                  # starting money
COST = {'나무탕': 200, '객실': 200, '큰 객실': 500, '열린 물길 10칸': 50, '지붕 물길 20칸': 200, '지붕 물길 26칸': 260,
        '나무 다리 2칸': 20, '돌길 8칸': 40, '돌길 14칸': 70, '돌길 36칸': 180,
        '온설탕': 400, '휴게실': 400, '옹달샘': 300, '유키노유': 800, '설화객잔': 700, '치유의 탕': 600, '한설연루': 1000,
        '주방 2': 200, '주방 3': 400, '주방 4': 600}
TILES = {'접수대': 10, '주방': 24, '식당': 36, '나무탕': 20, '객실': 25, '큰 객실': 56, '온설탕': 42, '휴게실': 36, '설화객잔': 36, '치유의 탕': 42}
LAND, PLOT = 60, 144                         # price and floor tiles of one 12x12 plot; 8 plots are open at the start (3 of them indoors), 49 in all
SEATS = {'식당': 8, '설화객잔': 8}              # people eating at the same time; 설화객잔 widens 식당 from 6x6 to 9x8
BEDS = {'객실': 2, '큰 객실': 6}
BATH = {'나무탕': 4, '온설탕': 8, '유키노유': 16, '치유의 탕': 8}
FULL = dict(room=40, day=15, star=10,
    guests={1: 6, 2: 12, 3: 20, 4: 30}, stay={1: 4, 2: 6, 3: 10, 4: 12}, asks={1: 3, 2: 4, 3: 5, 4: 6},
    kitchen={1: 7, 2: 11, 3: 17, 4: 23}, roster={1: 8, 2: 16, 3: 27, 4: 40}, need={1: 35, 2: 100, 3: 290},
    indoor={1: 4, 2: 5, 3: 7, 4: 8}, plots={1: 1, 2: 3, 3: 5, 4: 2}, water={1: 30, 2: 40, 3: 50, 4: 60}, buy={
    1: ['나무탕', '객실', '열린 물길 10칸', '나무 다리 2칸'],
    2: ['온설탕', '휴게실', '옹달샘', '돌길 14칸', '객실', '지붕 물길 20칸', '주방 2'],
    3: ['유키노유', '돌길 8칸', '설화객잔', '치유의 탕', '큰 객실', '나무탕', '지붕 물길 26칸', '주방 3'],
    4: ['나무탕', '나무탕', '주방 4', '한설연루', '돌길 36칸']})
SMALL = dict(FULL, room=70, day=40, star=20,
    guests={1: 3, 2: 5, 3: 6, 4: 6}, stay={1: 2, 2: 4, 3: 5, 4: 5},
    kitchen={1: 5, 2: 8, 3: 8, 4: 8}, indoor={1: 4, 2: 5, 3: 6, 4: 6}, plots={1: 1, 2: 3, 3: 4, 4: 1}, roster={1: 3, 2: 7, 3: 8, 4: 8}, need={1: 20, 2: 55, 3: 130}, buy={
    1: ['나무탕', '객실', '열린 물길 10칸', '나무 다리 2칸'],
    2: ['온설탕', '휴게실', '옹달샘', '돌길 14칸', '지붕 물길 20칸', '주방 2'],
    3: ['유키노유', '돌길 8칸', '설화객잔', '치유의 탕', '객실', '지붕 물길 26칸'],
    4: ['한설연루', '돌길 36칸']})

def run(name, p):
    money, stars, day, land, have = START, 0, 0, 8, ['접수대', '주방', '식당', '나무탕', '객실']
    print(f'== {name}')
    for s in (1, 2, 3, 4):
        g, a, stay = p['guests'][s], p['asks'][s], p['stay'][s]
        visit = g - stay; bathe = visit // 2; eat = g - bathe
        per = eat * 1.4 + bathe * .7 + a * .6  # a guest leaves 0.7 stars per wish (bath, food), a request 0.6
        rooms = sum(COST[b] for b in p['buy'][s] if '객실' in b)
        assert money >= rooms, 'the rooms must be affordable on the first day of a stage'
        cost = sum(COST[b] for b in p['buy'][s]) + LAND * p['plots'][s]; land += p['plots'][s]; have += p['buy'][s]
        days = math.ceil((p['need'][s] - stars) / per - 1e-9) if s < 4 else 0
        earn = round(days * (stay * p['room'] + visit * p['day'] + per * p['star'])); stars += days * per; day += days; money += earn - cost
        beds = sum(BEDS.get(h, 0) for h in have); slots = sum(BATH.get(h, 0) for h in have); seats = sum(SEATS.get(h, 0) for h in have)
        floor = sum(TILES.get(h, 0) for h in have) + p['water'][s]; area = p['indoor'][s] * PLOT
        print(f'{s}: guests {g} = stay {stay} + day {visit} (bathe only {bathe}) asks {a} | days {days} earn {earn} cost {cost} left {money}'
              f' | beds {beds} bath slots {slots} seats {seats} | floor {floor}/{area} {floor / area:.0%} plots {land}/49 | eat {eat} kitchen {p["kitchen"][s]}'
              f' | characters {p["roster"][s]} | taps every {180 / (a * 2):.0f}s')
        assert beds >= stay and slots * 2 >= g and seats * 2 >= eat and money >= 0 and floor / area < .65
        assert eat + 2 <= p['kitchen'][s] <= eat + 3 and (g <= p['roster'][s] * .75 + .01 or p['roster'][s] == 3)
    print(f'   {day} days, {day * 5} min, Mica needs 12 nights'); assert day >= 12

run('full roster (about 40 characters)', FULL)
run('first release (8 characters)', SMALL)
