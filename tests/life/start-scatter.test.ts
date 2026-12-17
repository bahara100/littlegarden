import test from 'node:test';
import assert from 'node:assert/strict';
import { LifeSimulation, SCATTER, findPath, walkable, tileCentre } from '../../apps/client/src/simulation.js';
import { DEFAULT_LAYOUT, HUB, type PlacedItem } from '../../apps/client/src/layout.js';
import { PARK_INITIAL_LAYOUT } from '../../apps/client/src/parkLayout.js';

const seeded = (seed: number) => () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
const gapOf = (spots: { x: number; z: number }[]) => {
  let gap = Infinity;
  for (let i = 0; i < spots.length; i++) for (let j = i + 1; j < spots.length; j++) gap = Math.min(gap, Math.hypot(spots[i].x - spots[j].x, spots[i].z - spots[j].z));
  return gap;
};
function checkSpots(sim: LifeSimulation, spots: { x: number; z: number }[]) {
  const approach = new Set(sim.seats.map(s => { const c = tileCentre(s.approach); return `${c.x},${c.z}`; }));
  for (const p of spots) {
    assert.ok(walkable(p, sim.world), `walkable ${p.x},${p.z}`);
    assert.ok(findPath(HUB, p, sim.world), `reachable ${p.x},${p.z}`);
    assert.ok(!approach.has(`${p.x},${p.z}`), `not on a seat's approach ${p.x},${p.z}`);
  }
}

test('friends start spread over the park, not together in the middle', () => {
  for (const items of [DEFAULT_LAYOUT.items, PARK_INITIAL_LAYOUT.items]) for (let seed = 1; seed <= 20; seed++) {
    const sim = new LifeSimulation(seeded(seed)); sim.applyLayout(items);
    const spots = [...sim.avatars.values()].map(a => ({ x: a.x, z: a.z }));
    checkSpots(sim, spots);
    assert.ok(gapOf(spots) >= SCATTER.gaps[0], `seed ${seed}: four friends keep the widest gap`);
    assert.ok(spots.every(a => ['idle'].includes(sim.avatars.get([...sim.avatars.keys()][0])!.phase)));
  }
  // Different loads give different starts.
  const starts = new Set([1, 2, 3, 4, 5].map(seed => { const sim = new LifeSimulation(seeded(seed)); sim.applyLayout(PARK_INITIAL_LAYOUT.items); return JSON.stringify([...sim.avatars.values()].map(a => [a.x, a.z])); }));
  assert.ok(starts.size >= 4);
});

test('many friends still get their own reachable spot, the gap shrinking only as room runs out', () => {
  const sim = new LifeSimulation(seeded(3)); sim.applyLayout(PARK_INITIAL_LAYOUT.items);
  for (const count of [10, 30, 60, 100]) {
    const t = performance.now(), spots = sim.scatter(count), ms = performance.now() - t;
    assert.equal(spots.length, count);
    checkSpots(sim, spots);
    assert.equal(new Set(spots.map(p => `${p.x},${p.z}`)).size, count, `${count} friends, all on different tiles`);
    assert.ok(gapOf(spots) >= SCATTER.gaps.at(-1)!, `${count}: at least a tile apart`);
    assert.ok(ms < 500, `${count} spots in ${ms.toFixed(0)} ms`);
  }
  assert.ok(gapOf(sim.scatter(10)) >= 3, 'ten friends still start well apart');
});

test('more friends than free tiles: everyone still gets a reachable spot', () => {
  const sim = new LifeSimulation(seeded(9)); sim.applyLayout(PARK_INITIAL_LAYOUT.items);
  const spots = sim.scatter(600);
  assert.equal(spots.length, 600);
  for (const p of spots) assert.ok(findPath(HUB, p, sim.world));
});

test('nearest-first shore search picks the same spot and path as searching every spot', async () => {
  const { shortestTo } = await import('../../apps/client/src/simulation.js');
  const { worldFrom } = await import('../../apps/client/src/layout.js');
  const random = seeded(11);
  for (const items of [DEFAULT_LAYOUT.items, PARK_INITIAL_LAYOUT.items]) {
    const nav = worldFrom(items);
    for (let n = 0; n < 150; n++) {
      const from = { x: random() * 22 - 11, z: random() * 22 - 11 };
      const spots = Array.from({ length: 3 + Math.floor(random() * 25) }, () => ({ x: Math.floor(random() * 22 - 11) + .5, z: Math.floor(random() * 22 - 11) + .5 }));
      const all = spots.map(spot => ({ spot, path: findPath(from, spot, nav) })).filter(r => r.path).sort((p, q) => p.path!.length - q.path!.length)[0];
      assert.deepEqual(shortestTo(from, spots, nav), all && { spot: all.spot, path: all.path });
    }
  }
});
