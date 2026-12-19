import Phaser from 'phaser';
import type { Kind, Turn } from './facilities';
import type { Booking } from './guests';
import atlas from './art/atlas.json';
import atlasUrl from './art/atlas.png';
// The finished characters come from the park as they are.
import scarletIdleSe from '../../client/public/sprites/scarlet2/approved-v6/idle-se.png';
import scarletIdleNe from '../../client/public/sprites/scarlet2/approved-v6/idle-ne.png';
import scarletWalkSe from '../../client/public/sprites/scarlet2/approved-v6/walk-se.png';
import scarletWalkNe from '../../client/public/sprites/scarlet2/approved-v6/walk-ne.png';
import scarletSitSe from '../../client/public/sprites/scarlet2/approved-v6/sit-se.png';
import scarletSitNe from '../../client/public/sprites/scarlet2/approved-v6/sit-ne.png';
import snowIdleSe from '../../client/public/sprites/snow-white/v3/idle-se.png';
import snowIdleNe from '../../client/public/sprites/snow-white/v3/idle-ne.png';
import snowWalkSe from '../../client/public/sprites/snow-white/v3/walk-se.png';
import snowWalkNe from '../../client/public/sprites/snow-white/v3/walk-ne.png';
import snowSitSe from '../../client/public/sprites/snow-white/v3/sit-se.png';
import snowSitNe from '../../client/public/sprites/snow-white/v3/sit-ne.png';
import neonIdleSe from '../../client/public/sprites/neon/v1/idle-se.png';
import neonIdleNe from '../../client/public/sprites/neon/v1/idle-ne.png';
// The two who run the inn are not in the park; their approved drawings are copied here by docs/seolhwacheon/source/game_art.py.
import ludmillaIdleSe from './art/ludmilla-idle-se.png';
import ludmillaIdleNe from './art/ludmilla-idle-ne.png';
import micaIdleSe from './art/mica-idle-se.png';
import micaIdleNe from './art/mica-idle-ne.png';

export const FACES: Record<string, string> = { scarlet: scarletIdleSe, snow: snowIdleSe, neon: neonIdleSe };
const SHEETS: Record<string, string> = {
  'scarlet-idle-se': scarletIdleSe, 'scarlet-idle-ne': scarletIdleNe, 'scarlet-walk-se': scarletWalkSe, 'scarlet-walk-ne': scarletWalkNe, 'scarlet-sit-se': scarletSitSe, 'scarlet-sit-ne': scarletSitNe,
  'snow-idle-se': snowIdleSe, 'snow-idle-ne': snowIdleNe, 'snow-walk-se': snowWalkSe, 'snow-walk-ne': snowWalkNe, 'snow-sit-se': snowSitSe, 'snow-sit-ne': snowSitNe, 'neon-idle-se': neonIdleSe, 'neon-idle-ne': neonIdleNe,
  'ludmilla-idle-se': ludmillaIdleSe, 'ludmilla-idle-ne': ludmillaIdleNe, 'mica-idle-se': micaIdleSe, 'mica-idle-ne': micaIdleNe,
};

/** One picture: where it lies in its texture, and its offset from the map point it belongs to. */
export interface Pic { key: string; frame: string; w: number; h: number; dx: number; dy: number }
/** One 32px column of a standing thing with its own depth. */
export interface Strip extends Pic { depth: number }
const pics = new Map<string, Pic>(), strips = new Map<string, Strip[]>();
const MODELS = atlas.models as Record<string, string[]>, FRAMES = atlas.frames as unknown as Record<string, [number, number, number, number, number, number]>, STRIPS = atlas.strips as unknown as Record<string, [number, number, number][]>;

export function loadArt(scene: Phaser.Scene) { scene.load.image('atlas', atlasUrl); for (const [k, url] of Object.entries(SHEETS)) scene.load.image(k, url); }
export function prepareArt(scene: Phaser.Scene) {
  const sheet = scene.textures.get('atlas');
  for (const [name, [x, y, w, h, dx, dy]] of Object.entries(FRAMES)) {
    sheet.add(name, 0, x, y, w, h); pics.set(name, { key: 'atlas', frame: name, w, h, dx, dy });
    if (STRIPS[name]) strips.set(name, STRIPS[name].map(([sx, sw, depth], i) => { const frame = `${name}#${i}`; sheet.add(frame, 0, x + sx, y, sw, h); return { key: 'atlas', frame, w: sw, h, dx: dx + sx, dy, depth }; }));
  }
  for (const key of Object.keys(SHEETS)) {
    const tex = scene.textures.get(key), n = tex.source[0].width / 128, foot = key.includes('-sit-') ? 111 : 115;
    for (let i = 0; i < n; i++) { const frame = `f${i}`; tex.add(frame, 0, i * 128, 0, 128, 128); pics.set(n > 1 ? `${key}-${i}` : key, { key, frame, w: 128, h: 128, dx: -64, dy: -foot }); }
    // Without a seated drawing the upper half sits on the cushion.
    if (key.startsWith('neon-idle')) { tex.add('half', 0, 0, 0, 128, 101); pics.set(key.replace('idle', 'sit'), { key, frame: 'half', w: 128, h: 101, dx: -64, dy: -96 }); }
  }
}
/** Crisp pixels up close, smoothed when the map is made smaller. */
export function smooth(scene: Phaser.Scene, on: boolean) { for (const key of ['atlas', ...Object.keys(SHEETS)]) scene.textures.get(key).setFilter(on ? Phaser.Textures.FilterMode.LINEAR : Phaser.Textures.FilterMode.NEAREST); }
export const pic = (name: string) => { const p = pics.get(name); if (!p) throw new Error(`no picture ${name}`); return p; };
export const has = (name: string) => pics.has(name);
export const stripsOf = (name: string) => strips.get(name) ?? [];
/** The parts of a facility; a second room and a dry bath have their own looks. */
export const partsOf = (kind: Kind, turn: Turn, look: 'dry' | 'second' | null = null) => MODELS[`${kind === 'tub' && look === 'dry' ? 'tubdry' : kind === 'room' && look === 'second' ? 'room2' : kind}-${turn}`];
export const lookOf = (b: Booking) => b.regular ? b.regular.id : `guest${b.look}`;
