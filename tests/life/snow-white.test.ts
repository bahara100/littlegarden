import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { SNOW_WHITE, SNOW_WHITE_SIT } from '../../apps/client/src/snowWhite';
import { SCARLET2, SCARLET2_SIT } from '../../apps/client/src/scarlet2';
import { FRIENDS, LifeSimulation } from '../../apps/client/src/simulation';
import { PROFILES } from '../../apps/client/src/friendProfiles';

test('Snow White uses the exact 96px-body standing, walking and chair sitting drawings at Scarlet2 size', () => {
  for (const d of ['se', 'ne'] as const) {
    // The front (SE) adds a catchlight in the left eye on top of V2 (snow-white-eyelight-96-v1).
    const art = (pose: string) => d === 'se' ? 'snow-white-eyelight-96-v1' : `snow-white-${pose}-96-v2`;
    for (const [path, source] of [[SNOW_WHITE.sources[d].idle, `docs/art/pixel/${art('idle')}/idle-${d}.png`], [SNOW_WHITE.sources[d].walk, `docs/art/pixel/${art('walk')}/walk-${d}.png`], [SNOW_WHITE.sources[d].sit, `docs/art/pixel/${art('sit')}/sit-${d}.png`]]) {
      const bytes = readFileSync(`apps/client/public/${path}`);
      assert.deepEqual(bytes, readFileSync(source));
      assert.equal(bytes.readUInt32BE(16), path.includes('walk') ? 128 * SNOW_WHITE.frameCount : 128); assert.equal(bytes.readUInt32BE(20), 128);
    }
  }
  assert.equal(SNOW_WHITE.worldSize, SCARLET2.worldSize);
  assert.equal(SNOW_WHITE.originY * SNOW_WHITE.frameSize, 115);
  assert.equal(SNOW_WHITE_SIT.originY, SCARLET2_SIT.originY);
  assert.equal(SNOW_WHITE.fps, SCARLET2.fps, 'same walking speed and frame step as Scarlet2');
});
test('Snow White is the fourth friend with her own card and affinity', () => {
  assert.deepEqual(FRIENDS.map(f => f.id).slice(0, 4), ['character', 'peach', 'lilac', 'snow']);
  assert.equal(FRIENDS.find(f => f.id === 'snow')!.name, '스노우화이트');
  assert.ok(PROFILES.snow.subtitle && PROFILES.snow.twin === undefined);
  const sim = new LifeSimulation(() => .5);
  assert.equal(sim.affinity.snow, 0);
  assert.equal(sim.use('snow', 'bench'), null);
  assert.ok(sim.seatOf(sim.avatars.get('snow')!)?.kind === 'bench');
});
