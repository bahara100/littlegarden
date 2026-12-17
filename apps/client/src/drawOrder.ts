import { bridgeUnder, footprint, onFloor, type PlacedItem, type Point } from './layout';

/**
 * Back-to-front drawing order for things standing on the ground (props and friends), shared by both renderers.
 *
 * Sorting by the centre's x + z alone breaks for long or large footprints: a 2-tile fence behind a tree can have a
 * larger centre sum than the tree and get drawn over its canopy. Instead each thing is a ground box and two boxes
 * that could cover each other on screen are ordered by which one lies wholly behind the other (smaller x or z side);
 * only boxes that overlap fall back to the centre sum. The pairs form a graph that is drawn in topological order.
 */
export interface GroundBox { x0: number; x1: number; z0: number; z1: number }
export const boxAround = (p: Point, w: number, d = w): GroundBox => ({ x0: p.x - w / 2, x1: p.x + w / 2, z0: p.z - d / 2, z1: p.z + d / 2 });
const centre = (b: GroundBox) => (b.x0 + b.x1 + b.z0 + b.z1) / 2;
/**
 * How far apart (in x − z) two ground boxes can be and still have their art overlap sideways: a tree canopy reaches
 * about 1 past its tile and Scarlet's sprite (3.9 wide) about 1.7 past her feet. Pairs further apart are not compared.
 */
const SIDE_REACH = 3;
const EPS = 1e-6;

/** Whether `a` has to be drawn before `b` (it is behind it). */
export function behind(a: GroundBox, b: GroundBox): boolean {
  const aBack = a.x1 <= b.x0 + EPS || a.z1 <= b.z0 + EPS, bBack = b.x1 <= a.x0 + EPS || b.z1 <= a.z0 + EPS;
  if (aBack !== bBack) return aBack;
  if (aBack) {
    // Each is behind the other along one axis: they stand side by side on screen and only art reaching sideways can
    // overlap. Compare their corners that face each other (the left one's right corner, the right one's left corner).
    const aLeft = a.x0 + a.x1 - a.z0 - a.z1 < b.x0 + b.x1 - b.z0 - b.z1;
    const [left, right] = aLeft ? [a, b] : [b, a];
    return (left.x1 + left.z0 <= right.x0 + right.z1) === aLeft;
  }
  return centre(a) <= centre(b);
}
/** Directed "drawn before" edges; `waiting[j]` counts the edges into j. */
interface Graph { next: number[][]; waiting: number[] }
const emptyGraph = (n: number): Graph => ({ next: Array.from({ length: n }, () => []), waiting: new Array<number>(n).fill(0) });
/** Order boxes i and j (i < j) unless they are too far apart sideways to cover each other. */
function link(g: Graph, boxes: readonly GroundBox[], i: number, j: number, forced?: ReadonlySet<string>) {
  const a = boxes[i], b = boxes[j];
  // Sideways (screen x is x − z): boxes this far apart cannot cover each other.
  if (a.x0 - a.z1 > b.x1 - b.z0 + SIDE_REACH || b.x0 - b.z1 > a.x1 - a.z0 + SIDE_REACH) return;
  const aFirst = forced?.has(`${i},${j}`) || (!forced?.has(`${j},${i}`) && behind(a, b));
  if (aFirst) { g.next[i].push(j); g.waiting[j]++; } else { g.next[j].push(i); g.waiting[i]++; }
}
/** Min-heap of box indices by depth, ties by index (the first box wins, as a front-to-back scan would pick it). */
class DepthHeap {
  private items: number[] = [];
  constructor(private depth: readonly number[]) {}
  get size() { return this.items.length; }
  private less(a: number, b: number) { return this.depth[a] < this.depth[b] || (this.depth[a] === this.depth[b] && a < b); }
  push(v: number) {
    const h = this.items; let i = h.push(v) - 1;
    while (i > 0) { const p = (i - 1) >> 1; if (!this.less(h[i], h[p])) break; [h[i], h[p]] = [h[p], h[i]]; i = p; }
  }
  pop() {
    const h = this.items, top = h[0], last = h.pop()!;
    if (h.length) {
      h[0] = last; let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1; let m = i;
        if (l < h.length && this.less(h[l], h[m])) m = l;
        if (r < h.length && this.less(h[r], h[m])) m = r;
        if (m === i) break; [h[i], h[m]] = [h[m], h[i]]; i = m;
      }
    }
    return top;
  }
}
/**
 * Topological order of the graph: always the free box furthest back. A spatial cycle is broken at the back, but
 * never by putting a bridge below its own water bank (`hard` lists the forced predecessors).
 */
function rank(boxes: readonly GroundBox[], g: Graph, hard: readonly number[][], extra?: Graph): number[] {
  const n = boxes.length, ranks = new Array<number>(n).fill(-1), depth = boxes.map(centre);
  const waiting = Array.from({ length: n }, (_, i) => (g.waiting[i] ?? 0) + (extra?.waiting[i] ?? 0));
  const free = new DepthHeap(depth);
  for (let i = 0; i < n; i++) if (waiting[i] === 0) free.push(i);
  for (let r = 0; r < n; r++) {
    let pick = -1;
    while (free.size) { const i = free.pop(); if (ranks[i] < 0) { pick = i; break; } }
    if (pick < 0) for (let i = 0; i < n; i++) if (ranks[i] < 0 && hard[i].every(j => ranks[j] >= 0) && (pick < 0 || depth[i] < depth[pick])) pick = i;
    // Defensive fallback for invalid mutually forced constraints supplied by a caller.
    if (pick < 0) pick = ranks.findIndex(x => x < 0);
    ranks[pick] = r;
    for (const j of g.next[pick] ?? []) if (--waiting[j] === 0 && ranks[j] < 0) free.push(j);
    if (extra) for (const j of extra.next[pick]) if (--waiting[j] === 0 && ranks[j] < 0) free.push(j);
  }
  return ranks;
}
const hardFrom = (n: number, before: readonly [number, number][]) => {
  const hard: number[][] = Array.from({ length: n }, () => []);
  for (const [a, b] of before) hard[b].push(a);
  return hard;
};
/** Draw rank (0 = first) for each box. */
export function drawRanks(boxes: readonly GroundBox[], before: readonly [number, number][] = []): number[] {
  const n = boxes.length, g = emptyGraph(n), forced = new Set(before.map(([a, b]) => `${a},${b}`));
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) link(g, boxes, i, j, forced);
  return rank(boxes, g, hardFrom(n, before));
}
/** A friend's feet take about this much ground. */
export const FOOT = .6;
/**
 * The props never move while friends walk, so their boxes and the order between them are kept until the layout
 * changes; each frame only adds the walkers (a few) against every prop. Same ranks as drawRanks over everything.
 */
interface StaticScene { key: string; ids: string[]; boxes: GroundBox[]; graph: Graph; hard: number[][] }
let staticScene: StaticScene | undefined;
function propsScene(items: readonly PlacedItem[]): StaticScene {
  const raised = items.filter(item => !onFloor(item.kind) || item.kind === 'pond' || item.kind === 'stream');
  const key = raised.map(i => `${i.id}|${i.kind}|${i.x}|${i.z}|${i.turn}|${i.w ?? ''}|${i.d ?? ''}`).join(';');
  if (staticScene?.key === key) return staticScene;
  const ids: string[] = [], boxes: GroundBox[] = [];
  for (const item of raised) { const f = footprint(item); ids.push(item.id); boxes.push(boxAround(f, f.w, f.d)); }
  const before: [number, number][] = [];
  raised.forEach((a, i) => { if (a.kind !== 'pond' && a.kind !== 'stream') return;
    raised.forEach((b, j) => { if (b.kind !== 'bridge') return; const p = boxes[i], q = boxes[j];
      if (p.x0 < q.x1 && p.x1 > q.x0 && p.z0 < q.z1 && p.z1 > q.z0) before.push([i, j]);
    });
  });
  const n = boxes.length, graph = emptyGraph(n), forced = new Set(before.map(([a, b]) => `${a},${b}`));
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) link(graph, boxes, i, j, forced);
  return staticScene = { key, ids, boxes, graph, hard: hardFrom(n, before) };
}
/**
 * Draw rank for standing props, raised water banks and walkers. Only path tiles have no raised pass.
 */
export function sceneOrder(items: readonly PlacedItem[], walkers: readonly { id: string; x: number; z: number }[]): Map<string, number> {
  const scene = propsScene(items), n = scene.boxes.length, m = n + walkers.length;
  const ids = [...scene.ids, ...walkers.map(w => w.id)], boxes = [...scene.boxes, ...walkers.map(w => boxAround(w, FOOT))];
  // The walkers' edges go in a separate graph so the kept prop graph is never copied or changed.
  const extra = emptyGraph(m);
  for (let j = n; j < m; j++) for (let i = 0; i < j; i++) link(extra, boxes, i, j);
  const ranks = rank(boxes, scene.graph, [...scene.hard, ...walkers.map(() => [])], extra);
  return new Map(ids.map((id, i) => [id, ranks[i]]));
}
/** A bridge walker is above its deck / far rail, but below the separate near rail (+.2). */
export function walkerDepth(p: Point & { id: string }, items: readonly PlacedItem[], order: Map<string, number>) {
  const bridge = bridgeUnder(p, items);
  return bridge ? (order.get(bridge.id) ?? 0) + .1 : order.get(p.id) ?? 0;
}
