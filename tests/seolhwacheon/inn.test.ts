import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cellsOf, FACILITIES, frontsOf, KINDS, sizeOf, spot, type Turn } from '../../apps/seolhwacheon/src/facilities';
import { addBridge, addChannel, blockedBecause, canBeIndoor, copyInn, firstInn, History, lift, move, openPlot, place, plotBlocked, putAway, survey, switchBlocked, switchPlot, turned } from '../../apps/seolhwacheon/src/inn';
import { cell, cellX, cellZ, SPRING, VILLAGE } from '../../apps/seolhwacheon/src/map';
import { flow, heatOf, joins, shown } from '../../apps/seolhwacheon/src/water';

const line = (n: number) => new Set(Array.from({ length: n }, (_, i) => cell(SPRING.x, 9 + i)));

test('an open channel cools as the table in the plan says', () => {
  const kinds = Array.from({ length: 27 }, (_, i) => { const f = flow(line(i + 1), []); return heatOf(shown(f.tiles.get(cell(SPRING.x, 9 + i))!)); });
  const count = (k: string) => kinds.filter(x => x === k).length;
  assert.deepEqual([count('over'), count('hot'), count('warm'), count('mild')], [3, 6, 8, 8]);   // tiles 1-3, 4-9, 10-17, 18-25
  assert.equal(kinds[25], 'cold');
});

test('a bath takes the water beside it, passes it on two degrees cooler, and dries up with everything behind it when cut off', () => {
  const inn = firstInn(), tub = inn.items.find(i => i.kind === 'tub')!;
  assert.equal(survey(inn).of.get(tub.id)!.heat, 44);
  inn.money = 1000;
  const second = { kind: 'tub', x: 36, z: 19, turn: 0 } as const;
  for (const [x, z] of [[41, 17], [41, 18], [41, 19]]) assert.ok(addChannel(inn, x, z));
  const two = place(inn, second)!;
  assert.equal(survey(inn).of.get(two.id)!.heat, 43);                        // tile 11 of the same channel
  lift(inn, 41, 12);
  const s = survey(inn);
  assert.equal(s.of.get(tub.id)!.heat, null); assert.equal(s.of.get(two.id)!.heat, null);
  assert.ok(s.warnings.includes('나무탕에 물이 오지 않아요'));
  // Only through the first bath: 44 in, 42 out, one more tile.
  const chain = firstInn(); addChannel(chain, 47, 18);
  assert.equal(shown(survey(chain).flow.tiles.get(cell(47, 18))!), 42);
});

test('a bath right under the mountain gets 46 degrees, for the guest who asks for it', () => {
  const inn = firstInn(), tub = inn.items.find(i => i.kind === 'tub')!;
  for (let z = 13; z <= 16; z++) lift(inn, 41, z);
  assert.ok(move(inn, tub.id, { x: 42, z: 12, turn: 0 }));
  assert.equal(survey(inn).of.get(tub.id)!.heat, 46);
  assert.equal(inn.store.channel, 16);
});

test('every facility turns in place of its own footprint, with the entrance tile outside it', () => {
  for (const kind of KINDS) for (const turn of [0, 1, 2, 3] as Turn[]) {
    const item = { kind, x: 40, z: 40, turn }, cells = new Set(cellsOf(item)), { w, d } = sizeOf(kind, turn);
    assert.equal(cells.size, w * d);
    for (const f of frontsOf(item)) { assert.ok(!cells.has(cell(f.x, f.z))); assert.ok([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => cells.has(cell(f.x + a, f.z + b))), `${kind} ${turn}`); }
    const p = spot(item, .5, .5); assert.ok(cells.has(cell(Math.floor(p.x), Math.floor(p.z))));
    assert.equal(FACILITIES[kind].w * FACILITIES[kind].d, cells.size);
  }
});

test('the first inn works, and only its bath is missing what the guests want', () => {
  const s = survey(firstInn());
  assert.deepEqual(s.warnings, []); assert.ok(s.canOpen); assert.equal(s.beds, 2);
});

test('facilities stay inside, on open land, off each other and off the water', () => {
  const inn = firstInn();
  assert.equal(blockedBecause(inn, { kind: 'tub', x: 30, z: 38, turn: 0 }), '여관 안에만 놓을 수 있어요');
  assert.equal(blockedBecause(inn, { kind: 'tub', x: 20, z: 26, turn: 0 }), '아직 열지 않은 땅이에요');
  assert.equal(blockedBecause(inn, { kind: 'tub', x: 42, z: 14, turn: 0 }), '다른 시설과 겹쳐요');
  assert.equal(blockedBecause(inn, { kind: 'tub', x: 38, z: 12, turn: 0 }), '물길과 겹쳐요');
  const tub = inn.items.find(i => i.kind === 'tub')!;
  assert.equal(blockedBecause(inn, { ...tub, x: 43 }, tub.id), null);          // may overlap where it stood itself
});

test('a channel across the way cuts people off until a bridge is laid', () => {
  const inn = firstInn(); inn.store.channel = 40;
  for (let x = 36; x <= 47; x++) if (x !== 41) assert.ok(addChannel(inn, x, 23), String(x));
  assert.ok(addChannel(inn, 41, 23));
  let s = survey(inn); const tub = inn.items.find(i => i.kind === 'tub')!;
  assert.equal(s.of.get(tub.id)!.path, false); assert.equal(s.of.get(tub.id)!.usable, false);
  assert.ok(s.warnings.includes('나무탕으로 가는 길이 끊겼어요'));
  assert.ok(addBridge(inn, 38, 23));
  s = survey(inn); assert.equal(s.of.get(tub.id)!.path, true);
  const way = s.walk.route(VILLAGE, s.of.get(tub.id)!.front!)!;
  assert.ok(way.includes(cell(38, 23)), 'guests take the bridge');
  lift(inn, 38, 23); assert.equal(inn.store.bridge, 2); assert.ok(inn.channels.has(cell(38, 23)), 'the bridge comes off first');
});

test('routes go step by step over free tiles, through the gate', () => {
  const inn = firstInn(), s = survey(inn);
  for (const st of s.of.values()) for (const seed of [0, 3, 8]) {
    const way = s.walk.route(VILLAGE, st.front!, seed)!; let at = VILLAGE;
    for (const c of way) { assert.equal(Math.abs(cellX(c) - cellX(at)) + Math.abs(cellZ(c) - cellZ(at)), 1); assert.ok(s.walk.free.has(c)); at = c; }
    assert.equal(at, st.front);
    assert.ok(way.some(c => cellZ(c) === 35 && cellX(c) >= 29 && cellX(c) <= 32));
  }
});

test('storing and placing again is free, buying is not, and the test version stops at two', () => {
  const inn = firstInn(), tub = inn.items.find(i => i.kind === 'tub')!;
  putAway(inn, tub.id); assert.equal(inn.store.tub, 1);
  assert.ok(place(inn, { kind: 'tub', x: 42, z: 16, turn: 0 })); assert.equal(inn.money, 500);
  assert.ok(place(inn, { kind: 'tub', x: 36, z: 19, turn: 0 })); assert.equal(inn.money, 300);
  assert.equal(place(inn, { kind: 'tub', x: 36, z: 13, turn: 0 }), null); assert.equal(inn.money, 300);
});

test('plots open beside open ones for 60, indoors only where the house touches', () => {
  const inn = firstInn();
  assert.equal(plotBlocked(inn, '0,1'), '옆 구역부터 열어야 해요'); assert.ok(plotBlocked(inn, '4,1')!.startsWith('숲은')); assert.ok(plotBlocked(inn, '2,0')!.startsWith('산비탈은'));
  assert.ok(canBeIndoor(inn, '2,1')); assert.ok(!canBeIndoor(inn, '1,4'));
  assert.ok(!openPlot(inn, '1,4', 'in')); assert.ok(openPlot(inn, '1,4', 'yard')); assert.ok(openPlot(inn, '2,1', 'in'));
  assert.equal(inn.money, 380);
  assert.equal(blockedBecause(inn, { kind: 'room', x: 30, z: 13, turn: 0 }), null);
  assert.ok(switchPlot(inn, '2,1')); assert.equal(inn.plots.get('2,1'), 'yard'); assert.equal(inn.money, 380);
  assert.equal(switchBlocked(inn, '3,1'), '시설을 먼저 옮겨 주세요'); assert.equal(switchBlocked(inn, '2,3'), '마을에서 오는 길이 있어요');
});

test('turning finds room nearby, and undo brings back land, money and water', () => {
  const inn = firstInn(), h = new History(), tub = inn.items.find(i => i.kind === 'tub')!, t = turned(inn, tub.id)!;
  assert.ok(t && t.turn !== tub.turn && move(inn, tub.id, t));
  let now = firstInn(); h.push(copyInn(now)); openPlot(now, '2,1', 'in'); h.push(copyInn(now)); addChannel(now, 41, 17);
  now = h.undo(now)!; assert.ok(!now.channels.has(cell(41, 17))); now = h.undo(now)!; assert.equal(now.money, 500); assert.ok(!now.plots.has('2,1'));
  now = h.redo(now)!; now = h.redo(now)!; assert.ok(now.channels.has(cell(41, 17))); assert.equal(h.canRedo, false);
});

test('channel pieces know their neighbours', () => {
  const c = line(3), mid = cell(SPRING.x, 10);
  assert.equal(joins(mid, c, new Set()), 2 | 4); assert.equal(joins(cell(SPRING.x, 9), c, new Set()), 2 | 4, 'the spring counts');
});
