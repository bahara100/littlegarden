import test from 'node:test';
import assert from 'node:assert/strict';
import { PROFILES, twins } from '../../apps/client/src/friendProfiles.js';
import { LifeSimulation } from '../../apps/client/src/simulation.js';

/** Far, separate spots for the friends a greeting test does not use (the twins wait at 9.5, 9.5), so they meet nobody. */
const PARK: Record<string, { x: number; z: number }> = { character: { x: -9.5, z: 9.5 }, snow: { x: 9.5, z: -9.5 }, rapi: { x: -9.5, z: -9.5 }, anis: { x: -9.5, z: .5 }, neon: { x: .5, z: -9.5 } };

test('Momo and Lulu are twins (Momo the elder) who love walking; Scarlet keeps the shared habits', () => {
  assert.ok(twins('peach', 'lilac') && twins('lilac', 'peach'));
  assert.ok(!twins('character', 'peach'));
  assert.match(PROFILES.peach.subtitle, /언니/); assert.match(PROFILES.lilac.subtitle, /동생/);
  for (const id of ['peach', 'lilac'] as const) {
    assert.ok(PROFILES[id].stroll! > 0 && PROFILES[id].rest! < 1, `${id} is active`);
    assert.ok(PROFILES[id].facts.some(([, v]) => v.includes('산책')));
  }
  assert.equal(PROFILES.character.stroll, undefined); assert.equal(PROFILES.character.rest, undefined);
});
test('a free twin sets off after the other twin who is out walking', () => {
  const sim = new LifeSimulation(() => 0), momo = sim.avatars.get('peach')!, lulu = sim.avatars.get('lilac')!;
  assert.equal(sim.moveTo('peach', { x: 6.5, z: -6.5 }), null);
  const goal = momo.path.at(-1)!;
  lulu.until = 0; sim.update(.05);
  assert.equal(lulu.phase, 'walking');
  const end = lulu.path.at(-1)!;
  assert.ok(Math.hypot(end.x - goal.x, end.z - goal.z) <= 1.01, 'Lulu heads for a tile beside where Momo is going');
});
test('twins always stop to greet each other; other friends only when the roll allows', () => {
  const place = (sim: LifeSimulation, a: 'character' | 'peach' | 'lilac', b: 'character' | 'peach' | 'lilac') => {
    const far = { x: 9.5, z: 9.5 };
    for (const f of sim.avatars.values()) Object.assign(f, f.id === a ? { x: .5, z: 4.5 } : f.id === b ? { x: 1.5, z: 4.5 } : far, { until: 1e9 });
    sim.update(.05);
  };
  const twinsSim = Object.assign(new LifeSimulation(() => .99), { greetFrom: 0 });
  place(twinsSim, 'peach', 'lilac');
  assert.equal(twinsSim.avatars.get('peach')!.phase, 'greeting'); assert.equal(twinsSim.avatars.get('lilac')!.partner, 'peach');
  const othersSim = Object.assign(new LifeSimulation(() => .99), { greetFrom: 0 });
  place(othersSim, 'character', 'peach');
  assert.equal(othersSim.avatars.get('character')!.phase, 'idle');
});
test("the twins' chosen lines: a greeting line only for the other twin", () => {
  const sim = Object.assign(new LifeSimulation(() => 0), { greetFrom: 0 }), momo = sim.avatars.get('peach')!, lulu = sim.avatars.get('lilac')!;
  for (const f of sim.avatars.values()) Object.assign(f, { x: 9.5, z: 9.5, until: 1e9 });
  Object.assign(momo, { x: .5, z: 4.5 }); Object.assign(lulu, { x: 1.5, z: 4.5 });
  sim.update(.05);
  assert.equal(momo.speech, '루루, 언니 따라와~'); assert.equal(lulu.speech, '언니, 같이 가!');
  const other = Object.assign(new LifeSimulation(() => 0), { greetFrom: 0 }), scarlet = other.avatars.get('character')!, momo2 = other.avatars.get('peach')!;
  for (const f of other.avatars.values()) Object.assign(f, { x: 9.5, z: 9.5, until: 1e9 });
  Object.assign(scarlet, { x: .5, z: 4.5 }); Object.assign(momo2, { x: 1.5, z: 4.5 });
  other.update(.05);
  assert.equal(momo2.phase, 'greeting'); assert.equal(momo2.speech, '', 'Momo greets Scarlet without the twin line');
  assert.equal(other.pet('peach', '2026-10-18')?.gained, true); assert.equal(momo2.speech, '헤헤, 오늘도 산책 가자!');
});
test('after greeting, the same two friends pass each other without stopping for 3 minutes', async () => {
  const { REACTION } = await import('../../apps/client/src/simulation.js');
  assert.equal(REACTION.cooldown, 180);
  const sim = Object.assign(new LifeSimulation(() => 0), { greetFrom: 0 }), momo = sim.avatars.get('peach')!, lulu = sim.avatars.get('lilac')!;
  const meet = () => {
    for (const f of sim.avatars.values()) Object.assign(f, { ...(PARK[f.id] ?? { x: 9.5, z: 9.5 }), until: 1e9, phase: 'idle', path: [] });
    Object.assign(momo, { x: 5.5, z: 4.5 }); sim.update(.05);   // apart: the meeting is over
    Object.assign(lulu, { x: 6.5, z: 4.5 }); sim.update(.05);   // together again
  };
  meet(); assert.equal(momo.phase, 'greeting'); assert.equal(sim.sinceGreeting('lilac', 'peach'), 0);
  for (let t = 0; t < 100; t += .1) sim.update(.1);
  meet(); assert.equal(momo.phase, 'idle', 'greeted 100 s ago: no second stop');
  Object.assign(lulu, { x: 9.5, z: 9.5 });  // apart while the rest of the 3 minutes passes
  for (let t = 0; t < 90; t += .1) sim.update(.1);
  meet(); assert.equal(momo.phase, 'greeting', 'more than 3 minutes later they greet again');
});
test('nobody greets in the first 10 seconds, when everyone starts side by side', async () => {
  const { REACTION } = await import('../../apps/client/src/simulation.js');
  assert.equal(REACTION.quietStart, 10);
  const sim = new LifeSimulation(() => 0), momo = sim.avatars.get('peach')!, lulu = sim.avatars.get('lilac')!;
  for (const f of sim.avatars.values()) Object.assign(f, { ...(PARK[f.id] ?? { x: 9.5, z: 9.5 }), until: 1e9, phase: 'idle', path: [] });
  Object.assign(momo, { x: 5.5, z: 4.5 }); Object.assign(lulu, { x: 6.5, z: 4.5 });
  for (let t = 0; t < 12; t += .05) sim.update(.05);
  assert.equal(momo.phase, 'idle', 'the twins stood together from the start and did not greet');
  Object.assign(lulu, { x: 9.5, z: 9.5 }); sim.update(.05);       // apart …
  Object.assign(lulu, { x: 6.5, z: 4.5 }); sim.update(.05);       // … and together again after the quiet start
  assert.equal(momo.phase, 'greeting');
  sim.applyLayout(sim.layout);                                        // a layout change puts everyone back together
  assert.ok(sim.greetFrom >= sim.time + 10 - 1e-9);
});
test('Scarlet likes fishing and Snow White likes eating: what each thinks of at the pond, and their lines', async () => {
  const { reactionLabel } = await import('../../apps/client/src/simulation.js');
  const { UNLOCKS } = await import('../../apps/client/src/unlocks.js');
  const { unlockErrors } = await import('../../apps/client/src/affinity.js');
  const { ACTION_IDS } = await import('../../apps/client/src/friendActions.js');
  assert.ok(PROFILES.character.facts.some(([, v]) => v === '낚시')); assert.ok(PROFILES.snow.facts.some(([, v]) => v === '먹는 것'));
  const sim = new LifeSimulation(() => 0);
  const at = { phase: 'watching' as const, watchKind: 'pond' as const, since: 0, speechUntil: 0, emoteUntil: 0, cheerUntil: 0 };
  for (const [id, icon] of [['character', '🎣'], ['snow', '생선구이'], ['peach', '🐟'], ['lilac', '🐟']] as const)
    assert.equal(reactionLabel({ ...sim.avatars.get(id)!, ...at }, 1), icon, id);
  assert.equal(reactionLabel({ ...sim.avatars.get('snow')!, ...at, watchKind: 'fountain' }, 1), '⛲');
  const lines = (id: string) => UNLOCKS.filter(u => u.kind === 'line' && u.friend === id).map(u => [u.when, (u as { text: string }).text]);
  assert.deepEqual(lines('character'), [['idle', '어디, 괜찮은 술 없나...'], ['idle', '바람 따라, 구름 따라, 마음 가는 대로'], ['greet', '한잔 할텐가?']]);
  assert.deepEqual(lines('snow'), [['watch', '맛있어보이는군']]);
  assert.deepEqual(unlockErrors(UNLOCKS, ACTION_IDS), []);
});
test('Snow White says her line when she starts watching the pond', () => {
  const sim = new LifeSimulation(() => 0), snow = sim.avatars.get('snow')!;
  for (const f of sim.avatars.values()) f.until = 1e9;
  sim.applyLayout([{ id: 'lake', kind: 'pond', x: 0, z: -6, turn: 0 }]);
  for (const f of sim.avatars.values()) f.until = 1e9;
  sim.greetFrom = 1e9;
  assert.equal(sim.watchPond('snow', 'lake'), null);
  for (let t = 0; t < 40 && snow.phase !== 'watching'; t += .05) sim.update(.05);
  assert.equal(snow.phase, 'watching'); assert.equal(snow.speech, '맛있어보이는군');
});
