import { cellsOf, FACILITIES, frontsOf, KINDS, PRICE, sizeOf, type Item, type Kind, type Turn } from './facilities';
import { cell, cellX, cellZ, GRID, hasRoad, inMap, isRoad, isSpring, landOf, neighbours, PLOT, plotKey, plotOf, START_PLOTS, VILLAGE, type Use } from './map';
import { bathable, flow, shown, type Flow } from './water';

export type Part = Kind | 'channel' | 'bridge';
/** Everything that can be built, moved or bought. Plain data, so undo keeps whole copies. */
export interface Inn {
  money: number; plots: Map<string, Use>; items: Item[]; channels: Set<number>; bridges: Set<number>;
  /** Things put away; placing them again is free. */
  store: Record<Part, number>; nextId: number;
}
export const copyInn = (i: Inn): Inn => ({ ...i, plots: new Map(i.plots), items: i.items.map(x => ({ ...x })), channels: new Set(i.channels), bridges: new Set(i.bridges), store: { ...i.store } });

/** The run-down inn of the first morning. The bath gets 44 degrees, so neither a 46-degree bath nor a warm one exists yet. */
export function firstInn(): Inn {
  const at = (id: number, kind: Kind, x: number, z: number, turn: Turn): Item => ({ id, kind, x, z, turn });
  return {
    money: 500, plots: new Map(Object.entries(START_PLOTS)),
    items: [at(1, 'desk', 28, 29, 0), at(2, 'room', 24, 24, 1), at(3, 'kitchen', 41, 24, 0), at(4, 'dining', 41, 29, 3), at(5, 'tub', 42, 16, 0)],
    channels: new Set(Array.from({ length: 8 }, (_, i) => cell(41, 9 + i))), bridges: new Set(),
    store: { desk: 0, kitchen: 0, dining: 0, room: 0, tub: 0, channel: 12, bridge: 2 }, nextId: 6,
  };
}
export const useAt = (inn: Inn, x: number, z: number) => inMap(x, z) ? inn.plots.get(plotKey(...plotOf(x, z))) : undefined;

// ---------- placing ----------
type Place = Pick<Item, 'kind' | 'x' | 'z' | 'turn'>;
/** Why a facility cannot stand there, or null. `without` is the item being moved. */
export function blockedBecause(inn: Inn, place: Place, without?: number): string | null {
  const taken = new Set<number>();
  for (const i of inn.items) if (i.id !== without) for (const c of cellsOf(i)) taken.add(c);
  const { w, d } = sizeOf(place.kind, place.turn);
  let why: string | null = null;
  for (let z = place.z; z < place.z + d; z++) for (let x = place.x; x < place.x + w; x++) {
    const use = useAt(inn, x, z);
    if (!use) return '아직 열지 않은 땅이에요';
    if (use !== 'in') return '여관 안에만 놓을 수 있어요';
    if (taken.has(cell(x, z))) why = '다른 시설과 겹쳐요';
    else if (inn.channels.has(cell(x, z))) why ??= '물길과 겹쳐요';
  }
  return why;
}
export function channelBlocked(inn: Inn, x: number, z: number): string | null {
  if (!useAt(inn, x, z)) return '아직 열지 않은 땅이에요';
  if (isSpring(x, z)) return '샘 위에는 놓을 수 없어요';
  if (inn.channels.has(cell(x, z))) return '이미 물길이 있어요';
  if (inn.items.some(i => cellsOf(i).includes(cell(x, z)))) return '시설과 겹쳐요';
  return null;
}
export function bridgeBlocked(inn: Inn, x: number, z: number): string | null {
  if (!inn.channels.has(cell(x, z))) return '나무 다리는 물길 위에 놓아요';
  if (inn.bridges.has(cell(x, z))) return '이미 다리가 있어요';
  return null;
}
export const priceOf = (part: Part) => part === 'channel' ? PRICE.channel : part === 'bridge' ? PRICE.bridge : FACILITIES[part].price;
export const owned = (inn: Inn, kind: Kind) => inn.items.filter(i => i.kind === kind).length + inn.store[kind];
/** Why one more of this cannot be taken, or null. Stored ones are used first. */
export function cannotTake(inn: Inn, part: Part): string | null {
  if (inn.store[part] > 0) return null;
  if (part !== 'channel' && part !== 'bridge' && owned(inn, part) >= FACILITIES[part].max) return `시험판에서는 ${FACILITIES[part].name} ${FACILITIES[part].max}개까지 지을 수 있어요`;
  return inn.money < priceOf(part) ? '송이가 모자라요' : null;
}
function take(inn: Inn, part: Part) { if (inn.store[part] > 0) inn.store[part]--; else inn.money -= priceOf(part); }

export function place(inn: Inn, p: Place): Item | null {
  if (cannotTake(inn, p.kind) || blockedBecause(inn, p)) return null;
  take(inn, p.kind);
  const item: Item = { id: inn.nextId++, kind: p.kind, x: p.x, z: p.z, turn: p.turn };
  inn.items.push(item);
  return item;
}
export function move(inn: Inn, id: number, to: Omit<Place, 'kind'>): boolean {
  const item = inn.items.find(i => i.id === id);
  if (!item || blockedBecause(inn, { ...to, kind: item.kind }, id)) return false;
  Object.assign(item, { x: to.x, z: to.z, turn: to.turn });
  return true;
}
/** The next quarter turn that fits where the item stands, sliding by up to two tiles if it has to. */
export function turned(inn: Inn, id: number): Omit<Place, 'kind'> | null {
  const item = inn.items.find(i => i.id === id);
  if (!item) return null;
  const slides = [0, 1, 2].flatMap(n => [...Array(2 * n + 1).keys()].flatMap(i => [...Array(2 * n + 1).keys()].map(j => [i - n, j - n])).filter(([a, b]) => Math.max(Math.abs(a), Math.abs(b)) === n));
  for (const by of [1, 2, 3]) {
    const turn = (item.turn + by) % 4 as Turn;
    for (const [dx, dz] of slides) if (!blockedBecause(inn, { kind: item.kind, x: item.x + dx, z: item.z + dz, turn }, id)) return { x: item.x + dx, z: item.z + dz, turn };
  }
  return null;
}
export function putAway(inn: Inn, id: number) {
  const item = inn.items.find(i => i.id === id);
  if (!item) return;
  inn.items = inn.items.filter(i => i !== item); inn.store[item.kind]++;
}
export function addChannel(inn: Inn, x: number, z: number) {
  if (channelBlocked(inn, x, z) || cannotTake(inn, 'channel')) return false;
  take(inn, 'channel'); inn.channels.add(cell(x, z)); return true;
}
export function addBridge(inn: Inn, x: number, z: number) {
  if (bridgeBlocked(inn, x, z) || cannotTake(inn, 'bridge')) return false;
  take(inn, 'bridge'); inn.bridges.add(cell(x, z)); return true;
}
/** Takes up the bridge first, then the channel under it. */
export function lift(inn: Inn, x: number, z: number) {
  const c = cell(x, z);
  if (inn.bridges.delete(c)) { inn.store.bridge++; return true; }
  if (inn.channels.delete(c)) { inn.store.channel++; return true; }
  return false;
}

// ---------- land ----------
const beside = (key: string) => { const [c, r] = key.split(',').map(Number); return [[c + 1, r], [c - 1, r], [c, r + 1], [c, r - 1]].filter(([a, b]) => a >= 0 && b >= 0 && a < GRID && b < GRID).map(([a, b]) => plotKey(a, b)); };
/** Why a plot cannot be opened now, or null. Only the inn's own land is for sale in the test version. */
export function plotBlocked(inn: Inn, key: string): string | null {
  if (inn.plots.has(key)) return '이미 연 구역이에요';
  const [c, r] = key.split(',').map(Number);
  if (landOf(c, r) !== 'inn') return landOf(c, r) === 'wood' ? '숲은 시험판에서 열 수 없어요' : '산비탈은 시험판에서 열 수 없어요';
  return beside(key).some(k => inn.plots.has(k)) ? null : '옆 구역부터 열어야 해요';
}
export const canBeIndoor = (inn: Inn, key: string) => !hasRoad(key) && beside(key).some(k => inn.plots.get(k) === 'in');
export function openPlot(inn: Inn, key: string, use: 'in' | 'yard') {
  if (plotBlocked(inn, key) || inn.money < PRICE.plot || (use === 'in' && !canBeIndoor(inn, key))) return false;
  inn.money -= PRICE.plot; inn.plots.set(key, use); return true;
}
/** Why an open plot cannot change between indoors and yard, or null. */
export function switchBlocked(inn: Inn, key: string): string | null {
  const use = inn.plots.get(key), [c, r] = key.split(',').map(Number);
  if (!use || use === 'hill') return '바꿀 수 없는 구역이에요';
  if (hasRoad(key)) return '마을에서 오는 길이 있어요';
  if (use === 'yard') return canBeIndoor(inn, key) ? null : '여관 건물과 붙어 있어야 실내가 돼요';
  if (c === 2 && r === 2) return '정문이 있는 구역이에요';
  if (inn.items.some(i => cellsOf(i).some(k => plotKey(...plotOf(cellX(k), cellZ(k))) === key))) return '시설을 먼저 옮겨 주세요';
  // The rest of the house must stay in one piece.
  const rest = [...inn.plots].filter(([k, u]) => u === 'in' && k !== key).map(([k]) => k), seen = new Set(['2,2']), open = ['2,2'];
  while (open.length) for (const k of beside(open.pop()!)) if (rest.includes(k) && !seen.has(k)) { seen.add(k); open.push(k); }
  return seen.size === rest.length ? null : '여관이 둘로 갈라져요';
}
export function switchPlot(inn: Inn, key: string) {
  if (switchBlocked(inn, key)) return false;
  inn.plots.set(key, inn.plots.get(key) === 'in' ? 'yard' : 'in'); return true;
}

// ---------- what is joined up ----------
/** Where people can walk: free floor indoors, only the road outside; channels need a bridge. */
export class Walk {
  readonly free = new Set<number>();
  /** Free tiles that can be reached from the village. */
  readonly reach = new Set<number>();
  constructor(inn: Inn) {
    const taken = new Set(inn.items.flatMap(cellsOf));
    const add = (x: number, z: number) => { const c = cell(x, z); if (!taken.has(c) && (!inn.channels.has(c) || inn.bridges.has(c))) this.free.add(c); };
    for (const [key, use] of inn.plots) {
      const [c, r] = key.split(',').map(Number);
      for (let z = r * PLOT; z < (r + 1) * PLOT; z++) for (let x = c * PLOT; x < (c + 1) * PLOT; x++) if (use === 'in' || (use === 'yard' && isRoad(x, z))) add(x, z);
    }
    const open = this.free.has(VILLAGE) ? [VILLAGE] : [];
    for (const c of open) this.reach.add(c);
    while (open.length) for (const n of neighbours(open.pop()!)) if (this.free.has(n) && !this.reach.has(n)) { this.reach.add(n); open.push(n); }
  }
  /** The shortest way with few corners, as tiles after `from`. `seed` spreads people over a wide floor. */
  route(from: number, to: number, seed = 0): number[] | null {
    if (from === to) return [];
    if (!this.reach.has(to)) return null;
    const cost = new Map<number, number>(), back = new Map<number, number>(), heap: [number, number][] = [];
    const push = (p: number, k: number) => { let i = heap.push([p, k]) - 1; while (i) { const q = (i - 1) >> 1; if (heap[q][0] <= heap[i][0]) break; [heap[q], heap[i]] = [heap[i], heap[q]]; i = q; } };
    const pop = () => { const top = heap[0], last = heap.pop()!; if (heap.length) { heap[0] = last; for (let i = 0;;) { let m = i; for (const j of [2 * i + 1, 2 * i + 2]) if (j < heap.length && heap[j][0] < heap[m][0]) m = j; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return top; };
    for (let d = 0; d < 4; d++) { cost.set(from * 4 + d, 0); push(0, from * 4 + d); }
    while (heap.length) {
      const [p, key] = pop(), c = Math.floor(key / 4), d = key % 4;
      if (p > cost.get(key)!) continue;
      if (c === to) { const out: number[] = []; let k = key; while (Math.floor(k / 4) !== from) { out.push(Math.floor(k / 4)); k = back.get(k)!; } return out.reverse(); }
      const x = cellX(c), z = cellZ(c);
      for (let e = 0; e < 4; e++) {
        const nx = x + [1, 0, 0, -1][e], nz = z + [0, 1, -1, 0][e];
        if (!inMap(nx, nz) || !this.free.has(cell(nx, nz))) continue;
        const n = cell(nx, nz), q = p + 1 + (e === d ? 0 : .7) + (seed ? ((n * 31 + seed * 97) % 11) / 40 : 0), k = n * 4 + e;
        if (q < (cost.get(k) ?? Infinity)) { cost.set(k, q); back.set(k, key); push(q, k); }
      }
    }
    return null;
  }
}
/** A facility's state: can people get to it, does it get water, and can guests use it? */
export interface Status { item: Item; path: boolean; front: number | null; /** Shown temperature of a bath, null while dry or for other facilities. */ heat: number | null; usable: boolean; why: string | null }
export interface Survey { walk: Walk; flow: Flow; of: Map<number, Status>; /** Guests can be let in only when the desk can be reached. */ canOpen: boolean; warnings: string[]; beds: number }

/** Names with the Korean endings the notices need: "...(으)로 가는" and "...이/가 없어요". */
const TOWARDS: Record<Kind, string> = { desk: '접수대로', kitchen: '주방으로', dining: '식사 자리로', room: '객실로', tub: '나무탕으로' };
const SUBJECT: Record<Kind, string> = { desk: '접수대가', kitchen: '주방이', dining: '식사 자리가', room: '객실이', tub: '나무탕이' };
export function survey(inn: Inn): Survey {
  const walk = new Walk(inn), water = flow(inn.channels, inn.items), of = new Map<number, Status>(), warnings: string[] = [];
  for (const item of inn.items) {
    const fronts = frontsOf(item).filter(f => inMap(f.x, f.z)).map(f => cell(f.x, f.z)), front = fronts.find(c => walk.reach.has(c)) ?? null, path = front !== null;
    const raw = water.baths.get(item.id), heat = item.kind === 'tub' && raw !== undefined ? shown(raw) : null;
    let why: string | null = path ? null : `${TOWARDS[item.kind]} 가는 길이 끊겼어요`;
    if (item.kind === 'tub') {
      if (heat === null) why = '나무탕에 물이 오지 않아요';
      else if (!bathable(heat)) why = heat > 46 ? `나무탕 물이 ${heat}도라 너무 뜨거워요` : `나무탕 물이 ${heat}도로 식어 버렸어요`;
    }
    if (why) warnings.push(why);
    of.set(item.id, { item, path, front, heat, usable: !why && path, why });
  }
  for (const kind of KINDS) if (!inn.items.some(i => i.kind === kind)) warnings.push(`${SUBJECT[kind]} 없어요`);
  const desk = inn.items.find(i => i.kind === 'desk');
  return { walk, flow: water, of, warnings, canOpen: !!desk && of.get(desk.id)!.usable, beds: inn.items.filter(i => i.kind === 'room' && of.get(i.id)!.usable).length * 2 };
}

/** Undo and redo while building; emptied when the day starts. */
export class History {
  private past: Inn[] = []; private future: Inn[] = [];
  get canUndo() { return this.past.length > 0; }
  get canRedo() { return this.future.length > 0; }
  clear() { this.past = []; this.future = []; }
  /** Call with a copy from before a change. */
  push(before: Inn) { this.past.push(before); if (this.past.length > 60) this.past.shift(); this.future = []; }
  undo(now: Inn) { const p = this.past.pop(); if (p) this.future.push(copyInn(now)); return p ?? null; }
  redo(now: Inn) { const p = this.future.pop(); if (p) this.past.push(copyInn(now)); return p ?? null; }
}
