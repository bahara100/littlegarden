import { cell, type Dir } from './map';

export type Kind = 'desk' | 'kitchen' | 'dining' | 'room' | 'tub';
/** Quarter turns; the entrance side looks down-left (0), down-right (1), up-right (2) or up-left (3). */
export type Turn = 0 | 1 | 2 | 3;
export interface Item { id: number; kind: Kind; x: number; z: number; turn: Turn }

interface Facility { name: string; w: number; d: number; price: number; /** How many one inn can have in this test version. */ max: number; what: string }
export const FACILITIES: Record<Kind, Facility> = {
  desk: { name: '접수대', w: 5, d: 2, price: 0, max: 1, what: '손님이 열쇠를 받는 곳' },
  kitchen: { name: '주방', w: 6, d: 4, price: 0, max: 1, what: '하루 7인분을 만들어요' },
  dining: { name: '식사 자리', w: 6, d: 6, price: 0, max: 1, what: '여덟 명이 함께 앉아요' },
  tub: { name: '나무탕', w: 5, d: 4, price: 200, max: 2, what: '네 명이 들어가요. 물길과 길이 필요해요' },
  room: { name: '객실', w: 5, d: 5, price: 200, max: 2, what: '손님 두 명이 묵어요' },
};
export const KINDS = Object.keys(FACILITIES) as Kind[];
export const PRICE = { channel: 5, bridge: 10, plot: 60 } as const;
export const TUB_SEATS = 4, ROOM_BEDS = 2, PORTIONS = 7;

export const sizeOf = (kind: Kind, turn: Turn) => { const f = FACILITIES[kind]; return turn % 2 ? { w: f.d, d: f.w } : { w: f.w, d: f.d }; };
/** A point given in the facility's own frame (u along its width, v from its back to its entrance side) on the map. */
export function spot(item: Pick<Item, 'kind' | 'x' | 'z' | 'turn'>, u: number, v: number) {
  const { w, d } = FACILITIES[item.kind];
  const [a, b] = item.turn === 0 ? [u, v] : item.turn === 1 ? [v, w - u] : item.turn === 2 ? [w - u, d - v] : [d - v, u];
  return { x: item.x + a, z: item.z + b };
}
export function cellsOf(item: Pick<Item, 'kind' | 'x' | 'z' | 'turn'>) {
  const { w, d } = sizeOf(item.kind, item.turn), out: number[] = [];
  for (let z = 0; z < d; z++) for (let x = 0; x < w; x++) out.push(cell(item.x + x, item.z + z));
  return out;
}
/** The tiles in front of the entrance: the middle one, or the two middle ones of an even width. Any of them will do. */
export function frontsOf(item: Pick<Item, 'kind' | 'x' | 'z' | 'turn'>) {
  const { w, d } = FACILITIES[item.kind], mid = w % 2 ? [(w - 1) / 2] : [w / 2 - 1, w / 2];
  return mid.map(u => { const p = spot(item, u + .5, d + .5); return { x: Math.floor(p.x), z: Math.floor(p.z) }; });
}
const FACING: readonly Dir[] = ['sw', 'se', 'ne', 'nw'];
/** The way someone looks who faces the entrance side (or the back) from inside. */
export const facing = (turn: Turn, back = false): Dir => FACING[(turn + (back ? 2 : 0)) % 4];
export const BEDS = [{ u: 1.45, v: 1.15 }, { u: 3.45, v: 1.15 }] as const;
export const SOAKS = [{ u: 1.25, v: 1.15 }, { u: 3.7, v: 1.1 }, { u: 1.45, v: 2.75 }, { u: 3.65, v: 2.8 }] as const;
/** Two low tables with two cushions on each side. back: sits with the back to the entrance. */
export const CUSHIONS = [
  { u: 1.6, v: .75, back: false }, { u: 4.3, v: .75, back: false }, { u: 1.6, v: 2.45, back: true }, { u: 4.3, v: 2.45, back: true },
  { u: 1.6, v: 3.65, back: false }, { u: 4.3, v: 3.65, back: false }, { u: 1.6, v: 5.35, back: true }, { u: 4.3, v: 5.35, back: true },
] as const;
