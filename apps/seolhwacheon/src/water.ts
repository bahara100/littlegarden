import { cellsOf, type Item } from './facilities';
import { cell, cellX, cellZ, isSpring, neighbours, SIZE } from './map';

/** Chapter 4 of the plan: the spring is 48 degrees, an open channel loses one degree every two tiles, a bath two. */
export const SPRING_HEAT = 48, TILE_LOSS = .5, BATH_LOSS = 2;
export type Heat = 'over' | 'hot' | 'warm' | 'mild' | 'cold';
export const shown = (t: number) => Math.ceil(t - 1e-9);
/** For a temperature as shown. */
export const heatOf = (t: number): Heat => t >= 47 ? 'over' : t >= 44 ? 'hot' : t >= 40 ? 'warm' : t >= 36 ? 'mild' : 'cold';
export const HEAT_NAME: Record<Heat, string> = { over: '너무 뜨거운', hot: '뜨거운', warm: '따뜻한', mild: '미지근한', cold: '식은' };
export const bathable = (t: number) => t >= 36 && t <= 46;

export interface Flow { /** Channel tiles with water, as exact temperatures. */ tiles: Map<number, number>; /** Baths with water, by item id. */ baths: Map<number, number> }

/** Water runs from the spring through touching channel tiles, into every bath beside them and out again on the other side. The hottest way in counts. */
export function flow(channels: ReadonlySet<number>, items: readonly Item[]): Flow {
  const tubAt = new Map<number, Item>();
  for (const i of items) if (i.kind === 'tub') for (const c of cellsOf(i)) tubAt.set(c, i);
  const tiles = new Map<number, number>(), baths = new Map<number, number>();
  const open: { t: number; tile?: number; tub?: Item }[] = [];
  for (const c of channels) if (neighbours(c).some(n => isSpring(cellX(n), cellZ(n)))) open.push({ t: SPRING_HEAT - TILE_LOSS, tile: c });
  while (open.length) {
    let best = 0;
    for (let i = 1; i < open.length; i++) if (open[i].t > open[best].t) best = i;
    const [{ t, tile, tub }] = open.splice(best, 1);
    if (tile !== undefined) {
      if (tiles.has(tile)) continue;
      tiles.set(tile, t);
      for (const n of neighbours(tile)) {
        if (channels.has(n) && !tiles.has(n)) open.push({ t: t - TILE_LOSS, tile: n });
        const bath = tubAt.get(n);
        if (bath && !baths.has(bath.id)) open.push({ t, tub: bath });
      }
    } else if (tub && !baths.has(tub.id)) {
      baths.set(tub.id, t);
      for (const c of cellsOf(tub)) for (const n of neighbours(c)) if (channels.has(n) && !tiles.has(n)) open.push({ t: t - BATH_LOSS - TILE_LOSS, tile: n });
    }
  }
  return { tiles, baths };
}
/** Which of the four neighbours a channel tile joins: se 1, sw 2, ne 4, nw 8. Baths and the spring count. */
export function joins(c: number, channels: ReadonlySet<number>, tubs: ReadonlySet<number>) {
  const x = cellX(c), z = cellZ(c), on = (a: number, b: number) => a >= 0 && b >= 0 && a < SIZE && b < SIZE && (channels.has(cell(a, b)) || tubs.has(cell(a, b)) || isSpring(a, b));
  return (on(x + 1, z) ? 1 : 0) | (on(x, z + 1) ? 2 : 0) | (on(x, z - 1) ? 4 : 0) | (on(x - 1, z) ? 8 : 0);
}
