import { SCARLET2 } from './scarlet2';
import type { AvatarId } from './simulation';

/**
 * Friends who so far only have their approved standing drawings: Rapi: Red Hood (V3), Anis: Star (V1) and
 * Neon: Vision Eye (V1), copied byte for byte by tools/art/sync-new-friends-runtime.py. The user chose to connect them
 * now (2026-12-18) and show the standing drawing while they walk and while they use a bench, swing, seesaw, table or
 * rug (lifted to the seat like the first Scarlet was), until walking and sitting drawings exist. Same 128px canvas,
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
