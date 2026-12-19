import { SCARLET2, Scarlet2WalkCycle } from './scarlet2';
import type { AvatarId } from './simulation';

/**
 * Friends who have no sitting drawings yet: Rapi: Red Hood (V3), Anis: Star (V1) and Neon: Vision Eye (V1), copied byte
 * for byte by tools/art/sync-new-friends-runtime.py. The user chose to connect them now (2026-12-18) and show the
 * standing drawing while they use a bench, swing, seesaw, table or rug (lifted to the seat like the first Scarlet was).
 * Neon also keeps it while walking; Rapi and Anis have their approved walks (WALKING_ART, 2026-12-19). Same 128px canvas,
 * (16,24) body padding and sole row 114 as Scarlet2 and Snow White, so size and origin match theirs. SW/NW mirror SE/NE.
 * Paths are written out in full so the build's sprite filter (vite.config.ts) keeps exactly these files.
 */
export const STANDING_ART = {
  rapi: { se: 'sprites/rapi/v1/idle-se.png', ne: 'sprites/rapi/v1/idle-ne.png' },
  anis: { se: 'sprites/anis/v1/idle-se.png', ne: 'sprites/anis/v1/idle-ne.png' },
  neon: { se: 'sprites/neon/v1/idle-se.png', ne: 'sprites/neon/v1/idle-ne.png' },
} as const;
export type StandingId = keyof typeof STANDING_ART;
export const STANDING_IDS = Object.keys(STANDING_ART) as StandingId[];
export const STANDING = { frameSize: 128, worldSize: SCARLET2.worldSize, originY: 115 / 128 } as const;
export const isStanding = (id: AvatarId | string): id is StandingId => Object.hasOwn(STANDING_ART, id);

/** Walking sheets (four 128px drawings, 6 FPS, same step length as Scarlet2) of the friends above who have them. */
export const WALKING_ART: Partial<Record<StandingId, Record<'se' | 'ne', string>>> = {
  rapi: { se: 'sprites/rapi/v1/walk-se.png', ne: 'sprites/rapi/v1/walk-ne.png' },
  anis: { se: 'sprites/anis/v1/walk-se.png', ne: 'sprites/anis/v1/walk-ne.png' },
};
export const WALKING_IDS = Object.keys(WALKING_ART) as StandingId[];
/** One step cycle per walking friend, driven by how far each one really moved. */
export class StandingWalkCycles {
  private cycles = new Map(WALKING_IDS.map(id => [id, new Scarlet2WalkCycle()]));
  private from = new Map<StandingId, { x: number; z: number }>();
  /** The drawing to show, or null for friends who only have the standing one. */
  frame(id: StandingId) { return this.cycles.get(id)?.frame ?? null; }
  /** Call once per update, after the friends moved. */
  advance(avatars: ReadonlyMap<AvatarId, { x: number; z: number; phase: string }>, still: boolean) {
    for (const [id, cycle] of this.cycles) {
      const a = avatars.get(id)!, from = this.from.get(id) ?? a;
      cycle.advance(Math.hypot(a.x - from.x, a.z - from.z), !still && a.phase === 'walking');
      this.from.set(id, { x: a.x, z: a.z });
    }
  }
}
