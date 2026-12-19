import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { STANDING, STANDING_ART, STANDING_IDS, StandingWalkCycles, WALKING_ART, WALKING_IDS, isStanding } from '../../apps/client/src/standingFriends';
import { SCARLET2, SCARLET2_FRAME_DISTANCE } from '../../apps/client/src/scarlet2';
import { FRIENDS, LifeSimulation, walkable } from '../../apps/client/src/simulation';
import { PROFILES } from '../../apps/client/src/friendProfiles';

const SOURCES = { rapi: 'rapi-redhood-idle-96-v3', anis: 'anis-star-idle-96-v1', neon: 'neon-vision-eye-idle-96-v1' } as const;

test('Rapi, Anis and Neon use their exact approved standing drawings at Scarlet2 size', () => {
  assert.deepEqual(STANDING_IDS, ['rapi', 'anis', 'neon']);
  for (const id of STANDING_IDS) for (const d of ['se', 'ne'] as const) {
    const path = STANDING_ART[id][d], bytes = readFileSync(`apps/client/public/${path}`);
    assert.deepEqual(bytes, readFileSync(`docs/art/pixel/${SOURCES[id]}/idle-${d}.png`), `${id} ${d}`);
    assert.equal(bytes.readUInt32BE(16), 128); assert.equal(bytes.readUInt32BE(20), 128);
  }
  assert.equal(STANDING.worldSize, SCARLET2.worldSize);
  assert.equal(STANDING.originY * STANDING.frameSize, 115);
  assert.ok(isStanding('rapi') && !isStanding('snow') && !isStanding('character'));
});
test('Rapi and Anis walk with their exact approved four drawings, Neon keeps the standing one', () => {
  assert.deepEqual(WALKING_IDS, ['rapi', 'anis']);
  for (const [id, folder] of [['rapi', 'rapi-redhood-walk-96-v1'], ['anis', 'anis-star-walk-96-v1']] as const) for (const d of ['se', 'ne'] as const) {
    const bytes = readFileSync(`apps/client/public/${WALKING_ART[id]![d]}`);
    assert.deepEqual(bytes, readFileSync(`docs/art/pixel/${folder}/walk-${d}.png`), `${id} ${d}`);
    assert.equal(bytes.readUInt32BE(16), 128 * 4); assert.equal(bytes.readUInt32BE(20), 128);
  }
  const walks = new StandingWalkCycles(), rapi = { x: 0, z: 0, phase: 'walking' }, anis = { x: 3, z: 3, phase: 'idle' };
  const avatars = new Map([['rapi' as const, rapi], ['anis' as const, anis]]);
  const frames: (number | null)[] = [];
  for (let n = 0; n < 5; n++) { walks.advance(avatars, false); frames.push(walks.frame('rapi')); rapi.x += SCARLET2_FRAME_DISTANCE; }
  assert.deepEqual(frames, [0, 1, 2, 3, 0], 'one drawing per step length, starting from the first');
  walks.advance(avatars, false); assert.equal(walks.frame('rapi'), 1);
  rapi.phase = 'idle'; walks.advance(avatars, false); assert.equal(walks.frame('rapi'), 0, 'stopping starts the step over');
  assert.equal(walks.frame('anis'), 0, 'each friend has an own step cycle');
  anis.phase = 'walking'; anis.x += SCARLET2_FRAME_DISTANCE; walks.advance(avatars, false);
  assert.equal(walks.frame('anis'), 1); assert.equal(walks.frame('rapi'), 0);
  assert.equal(walks.frame('neon'), null);
});
test('the three new friends join the roster with a card, affinity and a walkable start, and can use the equipment', () => {
  for (const [id, name] of [['rapi', '라피'], ['anis', '아니스'], ['neon', '네온']] as const) {
    const f = FRIENDS.find(f => f.id === id)!;
    assert.equal(f.name, name); assert.ok(walkable(f.start), `${id} starts on a free tile`);
    assert.ok(PROFILES[id].subtitle && PROFILES[id].intro && PROFILES[id].twin === undefined);
  }
  const sim = new LifeSimulation(() => .5);
  for (const id of STANDING_IDS) assert.equal(sim.affinity[id], 0);
  assert.equal(sim.use('rapi', 'bench'), null);
  assert.ok(sim.seatOf(sim.avatars.get('rapi')!)?.kind === 'bench');
});
