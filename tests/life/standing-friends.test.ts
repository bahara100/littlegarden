import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { STANDING, STANDING_ART, STANDING_IDS, isStanding } from '../../apps/client/src/standingFriends';
import { SCARLET2 } from '../../apps/client/src/scarlet2';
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
