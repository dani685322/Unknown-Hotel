import assert from 'node:assert/strict';
import test from 'node:test';
import { createFeel, stepFeel } from '../src/core/cameraFeel.js';

const DT = 1 / 60;
const still = { phase: 0, speed: 0, strafe: 0, crouching: false, yaw: 0, pitch: 0, time: 0 };
/** Plays some seconds and returns every frame. `at(time)` gives what the player does. */
const play = (feel, seconds, at, dt = DT) => Array.from({ length: Math.round(seconds / dt) }, (_, i) => stepFeel(feel, dt, { ...still, time: i * dt, ...at(i * dt) }));
const most = (frames, key) => Math.max(...frames.map((frame) => Math.abs(frame[key])));

test('walking sways a little, running more, crouching less, and nothing jumps', () => {
  const walk = play(createFeel(), 4, (time) => ({ phase: time * 11.2, speed: 6.25 }));
  const run = play(createFeel(), 4, (time) => ({ phase: time * 14, speed: 8.8 }));
  const sneak = play(createFeel(), 4, (time) => ({ phase: time * 6.5, speed: 3.25, crouching: true }));
  assert.ok(most(sneak, 'y') < most(walk, 'y') && most(walk, 'y') < most(run, 'y'));
  assert.ok(most(run, 'y') < 0.07 && most(run, 'x') < 0.05, 'nobody gets seasick');
  [walk, run, sneak].forEach((frames) => frames.slice(1).forEach((frame, i) => assert.ok(Math.abs(frame.y - frames[i].y) < 0.012)));
});

test('stopping eases out instead of freezing in mid-step', () => {
  const feel = createFeel();
  play(feel, 2, (time) => ({ phase: time * 11.2, speed: 6.25 }));
  const after = play(feel, 1.2, () => ({ phase: 22.4, speed: 0 }));
  assert.ok(Math.abs(after.at(-1).x) < 0.002 && Math.abs(after.at(-1).y) < 0.012);
  after.slice(1).forEach((frame, i) => assert.ok(Math.abs(frame.y - after[i].y) < 0.006));
});

test('hurt players breathe harder, and crouching lands softly', () => {
  const calm = play(createFeel(), 6, () => ({}));
  const hurt = play(createFeel(), 6, () => ({ hurt: 1 }));
  assert.ok(most(hurt, 'y') > most(calm, 'y') * 1.8 && most(hurt, 'y') < 0.03);
  const feel = createFeel();
  play(feel, 1, () => ({}));
  const down = play(feel, 1.2, () => ({ crouching: true }));
  assert.ok(Math.min(...down.map(({ y }) => y)) < -0.03, 'the knees give');
  assert.ok(Math.abs(down.at(-1).y) < 0.012, 'and recover');
});

test('the option switches every movement of the eyes off', () => {
  const frames = play(createFeel(), 3, (time) => ({ phase: time * 11.2, speed: 6.25, bob: false }));
  assert.equal(most(frames, 'y'), 0);
  assert.equal(most(frames, 'x'), 0);
});

test('hands follow a quick turn late, stay on the screen and come back', () => {
  const feel = createFeel();
  const turning = play(feel, 0.3, (time) => ({ yaw: time * 9 }));
  assert.ok(most(turning, 'handX') > 0.02 && most(turning, 'handX') < 0.06);
  const after = play(feel, 1.5, () => ({ yaw: 2.7 }));
  assert.ok(Math.abs(after.at(-1).handX) < 0.002);
  const slow = createFeel();
  play(slow, 0.1, () => ({ yaw: 3.13 }));
  assert.ok(most(play(slow, 0.1, () => ({ yaw: -3.13 })), 'handX') < 0.02, 'crossing half a turn is not a whole turn');
});

test('it feels the same at 30 and at 144 frames a second', () => {
  const at = (time) => ({ phase: time * 11.2, speed: 6.25, strafe: 1 });
  const low = play(createFeel(), 2, at, 1 / 30).at(-1);
  const high = play(createFeel(), 2, at, 1 / 144).at(-1);
  assert.ok(Math.abs(low.roll - high.roll) < 0.002 && Math.abs(low.y - high.y) < 0.02);
});
