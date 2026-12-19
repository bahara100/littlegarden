/** The 84x84 map: 7x7 plots of 12x12 tiles (docs/seolhwacheon/GAME_PLAN.md, chapter 8). Tile (x, z): x runs to the lower right, z to the lower left. */
export const PLOT = 12, GRID = 7, SIZE = PLOT * GRID;
/** How a plot is used once it is open. */
export type Use = 'in' | 'yard' | 'hill';
export type Land = 'hill' | 'inn' | 'wood';

export const landOf = (c: number, r: number): Land => r === 0 ? 'hill' : c < 4 ? 'inn' : 'wood';
export const plotKey = (c: number, r: number) => `${c},${r}`;
export const plotOf = (x: number, z: number): [number, number] => [Math.floor(x / PLOT), Math.floor(z / PLOT)];
export const inMap = (x: number, z: number) => x >= 0 && z >= 0 && x < SIZE && z < SIZE;

export const START_PLOTS: Record<string, Use> = { '3,0': 'hill', '3,1': 'in', '2,2': 'in', '3,2': 'in', '2,3': 'yard', '2,4': 'yard', '2,5': 'yard', '2,6': 'yard' };
/** The road from the village; it ends at the front gate, in the wall between the road plot and the first indoor plot. */
export const ROAD = { x0: 29, x1: 33, z0: 36 } as const;
export const isRoad = (x: number, z: number) => x >= ROAD.x0 && x < ROAD.x1 && z >= ROAD.z0 && z < SIZE;
const ROAD_PLOTS = new Set(['2,3', '2,4', '2,5', '2,6']);
export const hasRoad = (key: string) => ROAD_PLOTS.has(key);
/** Where guests come into view and leave it again. */
export const VILLAGE = cell(30, 54);
/** The snowman in the front yard, and the road tile beside it. */
export const SNOWMAN = { x: 26.2, z: 41.4 } as const, BESIDE_SNOWMAN = cell(29, 41);
/** The one thing that never moves. */
export const SPRING = { x: 40, z: 5, w: 5, d: 4 } as const;
export const isSpring = (x: number, z: number) => x >= SPRING.x && x < SPRING.x + SPRING.w && z >= SPRING.z && z < SPRING.z + SPRING.d;
/** The mountain side stands this many pixels above the inn. */
export const HILL = 72;
export const heightAt = (z: number) => z < PLOT ? HILL : 0;

/** A tile as one number, for sets and maps. */
export function cell(x: number, z: number) { return z * SIZE + x; }
export const cellX = (c: number) => c % SIZE;
export const cellZ = (c: number) => Math.floor(c / SIZE);
/** Screen directions of the drawings: +x is down-right (se), +z down-left (sw). */
export type Dir = 'se' | 'sw' | 'ne' | 'nw';
export const STEPS: readonly { dx: number; dz: number; dir: Dir }[] = [
  { dx: 1, dz: 0, dir: 'se' }, { dx: 0, dz: 1, dir: 'sw' }, { dx: 0, dz: -1, dir: 'ne' }, { dx: -1, dz: 0, dir: 'nw' },
];
export function neighbours(c: number) {
  const x = cellX(c), z = cellZ(c), out: number[] = [];
  for (const s of STEPS) if (inMap(x + s.dx, z + s.dz)) out.push(cell(x + s.dx, z + s.dz));
  return out;
}
