import test from 'node:test';
import assert from 'node:assert/strict';
import { behind, boxAround, drawRanks, FOOT, sceneOrder, walkerDepth, type GroundBox } from '../../apps/client/src/drawOrder.js';
import { DEFAULT_LAYOUT, footprint, onFloor, type PlacedItem, type ItemKind } from '../../apps/client/src/layout.js';
import { PARK_INITIAL_LAYOUT } from '../../apps/client/src/parkLayout.js';

test('fences behind a corner tree are drawn before it, even when their centre sum is larger', () => {
  const order = sceneOrder(DEFAULT_LAYOUT.items, []);
  const tree = DEFAULT_LAYOUT.items.find(i => i.id === 'tree-0')!, t = footprint(tree);
  const fences = DEFAULT_LAYOUT.items.filter(i => i.kind === 'fence');
  let checked = 0;
  for (const fence of fences) {
    const f = footprint(fence);
    const wholyBehind = f.z + f.d / 2 <= t.z - t.d / 2 || f.x + f.w / 2 <= t.x - t.w / 2;
    const near = Math.abs((f.x - f.z) - (t.x - t.z)) < 4;
    if (!wholyBehind || !near) continue;
    assert.ok(order.get(fence.id)! < order.get(tree.id)!, `${fence.id} is behind ${tree.id}`);
    checked++;
  }
  assert.ok(checked >= 3, 'the corner fences next to the tree were checked');
  // The case from the screenshot: the next top fence has a larger x + z than the tree but lies wholly behind it.
  const nextFence = fences.find(i => i.z === tree.z - 2 && i.x === tree.x + 2.5)!;
  assert.ok(nextFence.x + nextFence.z > tree.x + tree.z);
  assert.ok(order.get(nextFence.id)! < order.get(tree.id)!);
});
test('a friend in front of a tree is drawn after it, and one behind it before it', () => {
  const tree = { id: 'tree', kind: 'tree' as const, x: .5, z: .5, turn: 0 };
  const order = sceneOrder([tree], [{ id: 'front', x: .5, z: 1.5 }, { id: 'back', x: .5, z: -.5 }]);
  assert.ok(order.get('back')! < order.get('tree')! && order.get('tree')! < order.get('front')!);
});
test('every box gets one rank, also when the pairwise order would loop', () => {
  const boxes = [boxAround({ x: 0, z: 0 }, 1), boxAround({ x: 1, z: 0 }, 1), boxAround({ x: 0, z: 1 }, 1), boxAround({ x: .3, z: .3 }, 1)];
  assert.deepEqual([...drawRanks(boxes)].sort(), [0, 1, 2, 3]);
});

test('raised water banks and every upright prop cover a rear walker and yield to a front walker on all turns', () => {
  for (const kind of ['pond', 'stream', 'tree', 'fence', 'bench', 'swing', 'seesaw', 'picnicTable', 'drinkingFountain', 'fountain', 'bridge', 'flower'] as ItemKind[]) for (let turn = 0; turn < 4; turn++) {
    const item = { id: 'prop', kind, x: 0, z: 0, turn }, f = footprint(item);
    const order = sceneOrder([item], [{ id: 'back', x: 0, z: -f.d / 2 - 1.5 }, { id: 'front', x: 0, z: f.d / 2 + 1.5 }]);
    assert.ok(order.get('back')! < order.get(item.id)!, `${kind} turn ${turn} rear`);
    assert.ok(order.get(item.id)! < order.get('front')!, `${kind} turn ${turn} front`);
  }
});

test('bridge decks stay above water banks regardless of item order and walkers stay between the two rails', () => {
  for (let turn = 0; turn < 4; turn++) for (const reverse of [false, true]) {
    const stream: PlacedItem = { id: 'water', kind: 'stream', x: 0, z: 0, turn }, bridge: PlacedItem = { ...stream, id: 'deck', kind: 'bridge', turn: (turn + 1) % 4 };
    const items = reverse ? [bridge, stream] : [stream, bridge];
    const walker = { id: 'walker', x: .2, z: -.2 }, order = sceneOrder(items, [walker]);
    assert.ok(order.get(stream.id)! < order.get(bridge.id)!);
    const depth = walkerDepth(walker, items, order);
    assert.ok(order.get(bridge.id)! < depth && depth < order.get(bridge.id)! + .2);
  }
});
test('the connected brook in the full park cannot cover the bridge when spatial ordering has a cycle', () => {
  for (const items of [PARK_INITIAL_LAYOUT.items, [...PARK_INITIAL_LAYOUT.items].reverse()]) {
    const order = sceneOrder(items, []);
    assert.ok(order.get('park-brook-2')! < order.get('park-bridge')!);
  }
});
test('a friend walking to a reserved seat is not yet drawn with the seat; one sitting down is', async () => {
  const { LifeSimulation } = await import('../../apps/client/src/simulation.js');
  const sim = new LifeSimulation(() => .5), momo = sim.avatars.get('peach')!;
  assert.equal(sim.use('peach', 'bench'), null);
  assert.ok(sim.seatOf(momo) && momo.phase === 'walking');
  assert.equal(sim.riding(momo), false, 'still on the way: drawn by her own feet');
  for (let t = 0; t < 40 && !(momo.phase === 'boarding' && momo.progress > 0); t += .05) sim.update(.05);
  assert.equal(sim.riding(momo), true);
});

/** The ordering before props were cached per layout: every pair every frame, a linear scan for the next box. */
function referenceRanks(boxes: readonly GroundBox[], before: readonly [number, number][] = []): number[] {
  const centre = (b: GroundBox) => (b.x0 + b.x1 + b.z0 + b.z1) / 2;
  const n = boxes.length, next: number[][] = boxes.map(() => []), waiting = new Array<number>(n).fill(0);
  const forced = new Set(before.map(([a, b]) => `${a},${b}`));
  const hardPredecessors: number[][] = boxes.map(() => []);
  for (const [a, b] of before) hardPredecessors[b].push(a);
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const a = boxes[i], b = boxes[j];
    if (a.x0 - a.z1 > b.x1 - b.z0 + 3 || b.x0 - b.z1 > a.x1 - a.z0 + 3) continue;
    const aFirst = forced.has(`${i},${j}`) || (!forced.has(`${j},${i}`) && behind(a, b));
    if (aFirst) { next[i].push(j); waiting[j]++; } else { next[j].push(i); waiting[i]++; }
  }
  const ranks = new Array<number>(n).fill(-1), depth = boxes.map(centre);
  for (let rank = 0; rank < n; rank++) {
    let pick = -1;
    for (let i = 0; i < n; i++) if (ranks[i] < 0 && waiting[i] === 0 && (pick < 0 || depth[i] < depth[pick])) pick = i;
    if (pick < 0) for (let i = 0; i < n; i++) if (ranks[i] < 0 && hardPredecessors[i].every(j => ranks[j] >= 0) && (pick < 0 || depth[i] < depth[pick])) pick = i;
    if (pick < 0) pick = ranks.findIndex(r => r < 0);
    ranks[pick] = rank;
    for (const j of next[pick]) waiting[j]--;
  }
  return ranks;
}
function referenceSceneOrder(items: readonly PlacedItem[], walkers: readonly { id: string; x: number; z: number }[]) {
  const ids: string[] = [], boxes: GroundBox[] = [];
  const raised = items.filter(item => !onFloor(item.kind) || item.kind === 'pond' || item.kind === 'stream');
  for (const item of raised) { const f = footprint(item); ids.push(item.id); boxes.push(boxAround(f, f.w, f.d)); }
  for (const w of walkers) { ids.push(w.id); boxes.push(boxAround(w, FOOT)); }
  const before: [number, number][] = [];
  raised.forEach((a, i) => { if (a.kind !== 'pond' && a.kind !== 'stream') return;
    raised.forEach((b, j) => { if (b.kind !== 'bridge') return; const p = boxes[i], q = boxes[j];
      if (p.x0 < q.x1 && p.x1 > q.x0 && p.z0 < q.z1 && p.z1 > q.z0) before.push([i, j]);
    });
  });
  const ranks = referenceRanks(boxes, before);
  return new Map(ids.map((id, i) => [id, ranks[i]]));
}
test('props kept per layout give exactly the ranks of sorting everything every frame', () => {
  let seed = 7;
  const random = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const kinds: ItemKind[] = ['tree', 'fence', 'bench', 'swing', 'seesaw', 'picnicTable', 'drinkingFountain', 'fountain', 'pond', 'stream', 'bridge', 'flower', 'path'];
  const layouts = [DEFAULT_LAYOUT.items, PARK_INITIAL_LAYOUT.items, [...PARK_INITIAL_LAYOUT.items].reverse()];
  for (let s = 0; s < 12; s++) layouts.push(Array.from({ length: 20 + s * 25 }, (_, i) => ({
    id: `p${i}`, kind: kinds[Math.floor(random() * kinds.length)], turn: Math.floor(random() * 4),
    x: Math.round((random() * 22 - 11) * 2) / 2, z: Math.round((random() * 22 - 11) * 2) / 2 })));
  for (const items of layouts) for (let frame = 0; frame < 4; frame++) {
    // Several frames on one layout: the kept props must not carry the previous frame's walkers.
    const walkers = Array.from({ length: 1 + frame * 3 }, (_, i) => ({ id: `avatar:${i}`, x: random() * 22 - 11, z: random() * 22 - 11 }));
    assert.deepEqual(sceneOrder(items, walkers), referenceSceneOrder(items, walkers));
  }
});
test('a moved prop is ordered again', () => {
  const tree: PlacedItem = { id: 'tree', kind: 'tree', x: .5, z: .5, turn: 0 }, walker = { id: 'w', x: .5, z: 1.5 };
  assert.ok(sceneOrder([tree], [walker]).get('tree')! < sceneOrder([tree], [walker]).get('w')!);
  const moved = { ...tree, z: 2.5 };
  assert.ok(sceneOrder([moved], [walker]).get('w')! < sceneOrder([moved], [walker]).get('tree')!);
});
