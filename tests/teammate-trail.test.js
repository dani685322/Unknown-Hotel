import assert from 'node:assert/strict';
import test from 'node:test';
import { createTrail, followTeammate, noteTrail, sampleTrail } from '../src/core/teammateTrail.js';
import { stepFades } from '../src/entities/clipFades.js';
import { avatarLoop } from '../src/entities/avatarMoves.js';

/** A teammate walks straight at 6.25 m/s, tells every fourth frame, and the words arrive unevenly. */
function watch({ told = true, jitter = 44, seconds = 3 } = {}) {
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const words = Array.from({ length: Math.round(seconds * 15) }, (_, i) => ({ sent: i * (4000 / 60), lands: i * (4000 / 60) + 40 + random() * jitter }));
  const trail = createTrail();
  const seen = [];
  for (let frame = 0; frame < seconds * 60; frame++) {
    const now = 100000 + (frame * 1000) / 60;
    while (words.length && 100000 + words[0].lands <= now) {
      const { sent } = words.shift();
      noteTrail(trail, { x: (6.25 * sent) / 1000, z: 0, yaw: 0 }, now, told ? sent + 5 : undefined);
    }
    const at = sampleTrail(trail, now);
    if (at) seen.push(at.x);
  }
  return seen.slice(30, -12).map((x, i, all) => (i ? (x - all[i - 1]) * 60 : 6.25)).slice(1);
}

test('with their clock told, an avatar moves at the speed of its player however unevenly the words arrive', () => {
  const speeds = watch();
  assert.ok(Math.min(...speeds) > 5.6 && Math.max(...speeds) < 6.9, `${Math.min(...speeds)} to ${Math.max(...speeds)}`);
});

test('without it, as from an older game, it still moves on without stopping or leaping', () => {
  const speeds = watch({ told: false });
  assert.ok(Math.min(...speeds) > 2.5 && Math.max(...speeds) < 11);
});

test('a teleport is not walked, and the turn goes the short way round', () => {
  const trail = createTrail();
  noteTrail(trail, { x: 0, z: 0, yaw: 3.1 }, 1000);
  noteTrail(trail, { x: 0, z: 0, yaw: -3.1 }, 1067);
  const between = sampleTrail(trail, 1130);
  assert.ok(Math.abs(between.yaw) > 3, 'not round through the front');
  noteTrail(trail, { x: 40, z: 0, yaw: 0 }, 1134);
  assert.equal(sampleTrail(trail, 1150).x, 40);
});

test('with the next word overdue they carry on a moment and then wait', () => {
  const trail = createTrail();
  noteTrail(trail, { x: 0, z: 0, yaw: 0 }, 1000);
  noteTrail(trail, { x: 0.4, z: 0, yaw: 0 }, 1067);
  const late = sampleTrail(trail, 2000).x;
  assert.ok(late > 0.4 && late < 1.2);
  assert.equal(sampleTrail(trail, 3000).x, late);
});

test('an avatar out of sight is put straight where it is, and one without words still moves', () => {
  const avatar = { targetPos: { x: 1, z: 2 }, targetYaw: 0 };
  assert.deepEqual(followTeammate(avatar, 1000, true), { x: 1, z: 2, yaw: 0 });
  for (let i = 1; i <= 60; i++) { avatar.targetPos.x = 1 + i * 0.05; followTeammate(avatar, 1000 + (i * 1000) / 60); }
  const shown = followTeammate(avatar, 2017);
  assert.ok(shown.x < avatar.targetPos.x && avatar.targetPos.x - shown.x < 0.45, 'a tenth of a second behind');
});

test('switching clips halfway through a fade never jumps, and the weights stay whole', () => {
  const clip = (weight) => ({ weight, setEffectiveWeight(value) { this.weight = value; }, stop() { this.stopped = true; } });
  const [idle, walk, run] = [clip(1), clip(0), clip(0)];
  const fading = new Set([idle, walk]);
  const sum = () => [...fading].reduce((total, action) => total + action.weight, 0);
  for (let i = 0; i < 5; i++) stepFades(fading, walk, 1 / 60, 0.18);
  const before = walk.weight;
  assert.ok(before > 0.3 && before < 0.6);
  fading.add(run);
  stepFades(fading, run, 1 / 60, 0.18);
  assert.ok(walk.weight <= before && walk.weight > before - 0.1, 'walking goes on from where it was');
  assert.ok(Math.abs(sum() - 1) < 1e-9);
  for (let i = 0; i < 20; i++) stepFades(fading, run, 1 / 60, 0.18);
  assert.ok(run.weight === 1 && fading.size === 1 && idle.stopped && walk.stopped);
});

test('a speed on the edge between walking and running does not flicker', () => {
  assert.equal(avatarLoop({ speed: 3.6 }), 'walk');
  assert.equal(avatarLoop({ speed: 3.6, was: 'run' }), 'run');
  assert.equal(avatarLoop({ speed: 0.4, was: 'walk' }), 'walk');
  assert.equal(avatarLoop({ speed: 0.4, was: 'idle' }), 'idle');
});
