import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Day, DAYTIME, earnings, FULL_DAY } from '../../apps/seolhwacheon/src/day';
import { bookings, EVERYONE } from '../../apps/seolhwacheon/src/guests';
import { addBridge, addChannel, firstInn, lift, move, openPlot, place, survey, type Inn } from '../../apps/seolhwacheon/src/inn';
import { SNOWMAN } from '../../apps/seolhwacheon/src/map';

/** The layout the three guests ask for: one bath at 46 degrees, a second, warm one and a second room. */
function goodInn(): Inn {
  const inn = firstInn(); inn.money = 1000;
  for (let z = 13; z <= 16; z++) lift(inn, 41, z);
  assert.ok(move(inn, inn.items.find(i => i.kind === 'tub')!.id, { x: 42, z: 12, turn: 0 }));
  for (let z = 13; z <= 18; z++) assert.ok(addChannel(inn, 41, z));
  assert.ok(place(inn, { kind: 'tub', x: 42, z: 18, turn: 0 }), 'second bath');
  assert.ok(place(inn, { kind: 'room', x: 36, z: 24, turn: 2 }), 'second room');
  return inn;
}
const who = (d: Day, key: string) => d.guests.find(g => g.who.key === key)!;
/** Nobody walks through furniture, and no bath is overfull. */
function check(d: Day) {
  for (const g of d.guests) if (g.pose === 'walk' && !g.within && g.state !== 'coming' && g.state !== 'play') assert.ok(d.survey.walk.free.has(Math.floor(g.z) * 84 + Math.floor(g.x)), `${g.who.name} at ${g.x},${g.z} ${g.state}`);
  for (const b of d.baths) assert.ok(b.seats.filter(s => s?.state === 'soak').length <= 4);
}
function run(inn: Inn, day: number, count = EVERYONE, act?: (d: Day) => void) {
  const d = new Day(inn, survey(inn), bookings(day, count), day);
  for (let t = 0; t < FULL_DAY * 20 + 5 && !d.over; t++) { act?.(d); d.update(1 / 20); check(d); }
  assert.ok(d.over);
  return d;
}

test('a day on the first layout ends with some stars, and says what was missing', () => {
  for (let day = 1; day <= 12; day++) {
    const d = run(firstInn(), day), r = d.results(), e = earnings(r);
    assert.equal(r.length, 10); assert.equal(e.nights, 2); assert.ok(e.stars >= 3 && e.stars <= 14, `day ${day}: ${e.stars}`);
    assert.equal(who(d, 'neon').misses.ask, '들어간 탕은 44도였어요'); assert.ok(who(d, 'neon').stars.bath);
    assert.ok(!who(d, 'scarlet').stars.bath);
    for (const x of r) if (x.stars < x.most) assert.ok(x.notes.length, `${x.guest.who.name} lost a star without a word`);
  }
});

test('with a 46-degree bath, a warm one and beds for four, guiding the guests earns every request', () => {
  const stars: number[] = [];
  for (let day = 1; day <= 8; day++) {
    const inn = goodInn(), [hot, warm] = inn.items.filter(i => i.kind === 'tub'), dining = inn.items.find(i => i.kind === 'dining')!, s = survey(inn);
    assert.equal(s.of.get(hot.id)!.heat, 46); assert.equal(s.of.get(warm.id)!.heat, 43); assert.deepEqual(s.warnings, []);
    const d = run(inn, day, EVERYONE, d => {
      const quiet = who(d, 'scarlet'); d.baths[1].sign = !quiet.bathed;
      for (const g of d.guests) if (g.who.regular && g.state === 'free') { if (g.wish === 'food') d.guide(g, dining); else if (g.wish === 'bath') d.guide(g, g === quiet ? warm : hot); }
    });
    // With someone extra hungry the food is one portion short, so whoever comes last goes without.
    const enough = d.guests.filter(g => g.who.eats).reduce((n, g) => n + g.who.portions, 0) <= 7, three = ['neon', 'scarlet', 'snow'].map(k => who(d, k));
    for (const g of three) { assert.ok(g.stars.bath && (g.stars.ask || !enough), `day ${day} ${g.who.name} ${JSON.stringify(g.misses)}`); if (enough) assert.ok(g.stars.food); }
    assert.ok(three.filter(g => !g.stars.food).length <= 1);
    assert.equal(earnings(d.results()).nights, 4); stars.push(earnings(d.results()).stars);
  }
  assert.ok(Math.max(...stars) >= 13, String(stars));
});

test('the kitchen stops at seven portions and later guests hear why', () => {
  let short = 0;
  for (let day = 1; day <= 20; day++) {
    const d = run(firstInn(), day), need = d.guests.filter(g => g.who.eats).reduce((n, g) => n + g.who.portions, 0);
    assert.ok(d.kitchenLeft >= 0);
    if (need > 7) { short++; assert.equal(d.kitchenLeft, 0); }
  }
  assert.ok(short >= 4, 'some days the food runs out');
});

test('a bath without water or without a way in is left alone', () => {
  const dry = firstInn(); lift(dry, 41, 12);
  let d = run(dry, 1); assert.ok(d.guests.every(g => g.who.plays || !g.stars.bath && g.misses.bath)); assert.equal(who(d, 'neon').misses.bath, '들어갈 수 있는 탕이 없었어요');
  const cut = firstInn(); cut.store.channel = 40; for (let x = 36; x <= 47; x++) addChannel(cut, x, 23);
  d = run(cut, 1); assert.ok(d.guests.every(g => g.who.plays || !g.stars.bath)); assert.ok(d.guideBlocked(who(d, 'neon'), cut.items.find(i => i.kind === 'tub')!)!.includes('길이 끊겼어요'));
  assert.ok(addBridge(cut, 39, 23)); d = run(cut, 1); assert.ok(who(d, 'neon').stars.bath);
});

test('a sign keeps others out, and company spoils the quiet bath', () => {
  const inn = goodInn(), warm = inn.items.filter(i => i.kind === 'tub')[1];
  const d = run(inn, 2, EVERYONE, d => { d.baths[1].sign = true; const s = who(d, 'scarlet'); if (s.state === 'free' && s.wish === 'bath') d.guide(s, warm); });
  for (const g of d.guests) if (g.who.key !== 'scarlet' && !g.who.plays && g.who.want === 'warm') assert.equal(g.stars.bath, false);
  assert.equal(who(d, 'scarlet').stars.ask, true);
  const busy = run(inn, 2, EVERYONE, d => { const s = who(d, 'scarlet'); for (const g of d.guests) if ((g === s || s.state === 'soak') && g.state === 'free' && g.wish === 'bath') d.guide(g, warm); });
  assert.equal(who(busy, 'scarlet').stars.ask, false);
});

test('thirty guests still get through the desk and the day', () => {
  const inn = goodInn(); openPlot(inn, '2,1', 'in');
  const began = performance.now(), d = run(inn, 3, 30), took = performance.now() - began;
  assert.equal(d.guests.length, 30); assert.ok(d.guests.every(g => g.state === 'gone' || g.state === 'bed')); assert.equal(d.line.length, 0, 'everyone got a key');
  assert.ok(took < 5000, `${took} ms`);
});

test('nobody eats before the evening, and a guest can be sent elsewhere on the way', () => {
  run(firstInn(), 4, EVERYONE, d => { for (const g of d.guests) if (d.time < DAYTIME) assert.notEqual(g.state, 'table'); });
  const inn = goodInn(), [hot, warm] = inn.items.filter(i => i.kind === 'tub'); let sent = 0;
  const d = run(inn, 5, EVERYONE, d => { const n = who(d, 'neon'); if (sent === 0 && n.state === 'free' && d.guide(n, warm)) sent = 1; else if (sent === 1 && n.state === 'going' && d.guide(n, hot)) sent = 2; });
  assert.equal(sent, 2); assert.ok(who(d, 'neon').stars.ask); assert.ok(d.baths.every(b => b.seats.every(s => !s)));
});

test('everyone with drawings comes every day, as guests without a request, before any stand-in', () => {
  const beds = new Set<string>();
  for (const count of [EVERYONE, 30]) for (let day = 1; day <= 12; day++) {
    const all = bookings(day, count), cast = all.filter(b => b.cast);
    assert.equal(all.length, count); assert.deepEqual(cast.map(b => b.name).sort(), ['누아르', '라푼젤', '라피', '루루', '모모', '블랑', '아니스']);
    for (const b of cast) { assert.equal(b.regular, null); assert.equal(b.key, b.cast); }
    assert.equal(new Set(all.map(b => b.key)).size, count); assert.equal(new Set(all.map(b => b.name)).size, count); assert.equal(all.some(b => b.name === '손님 가'), count > EVERYONE);
    assert.equal(all.filter(b => b.night).length, count === 30 ? 12 : 4);
    if (count === EVERYONE) { assert.equal(all.filter(b => b.eats).length, 5); beds.add(cast.find(b => b.night)!.key); }
  }
  assert.equal(beds.size, 5, 'the bed that is left goes round');
});

test('Momo and Lulu come together, play in the yard until dusk and never bathe, eat or sleep here', () => {
  for (const inn of [firstInn(), goodInn()]) for (let day = 1; day <= 6; day++) {
    let together = 0;
    const d = run(inn, day, EVERYONE, d => {
      const twins = ['momo', 'lulu'].map(k => who(d, k)); if (twins.every(g => g.state === 'play')) together++;
      for (const g of twins) {
        assert.ok(!['soak', 'sit', 'sleep'].includes(g.pose) && !g.bath && !d.canGuide(g));
        if (g.state === 'play') assert.ok(Math.hypot(g.x - SNOWMAN.x, g.z - SNOWMAN.z) < 3.8 && d.time < DAYTIME + 20);
      }
    });
    assert.ok(together > 20 * 20, `together for ${together / 20} s`);
    for (const k of ['momo', 'lulu']) { const r = d.results().find(r => r.guest.who.key === k)!; assert.equal(r.stars, 1); assert.equal(r.most, 1); assert.deepEqual(r.notes, []); assert.equal(r.guest.state, 'gone'); }
  }
});
