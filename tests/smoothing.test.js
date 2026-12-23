import assert from 'node:assert/strict';
import test from 'node:test';
import {
  DOOR_SECONDS, approach, doorSwing, fallen, firstStep, footfalls, glide, settle, slideDrawer, spring, stepOver, tremor,
} from '../src/core/smoothing.js';

const near = (a, b, within, note) => assert.ok(Math.abs(a - b) <= within, note ?? `${a} is not within ${within} of ${b}`);
const frames = (seconds, hz) => Math.round(seconds * hz);
const after = (seconds, hz, step) => { for (let i = 0; i < frames(seconds, hz); i++) step(1 / hz); };

test('blends and springs come to the same place at 30, 60 and 144 frames a second', () => {
  const at = (hz) => {
    let value = 0;
    const calm = { at: 0, speed: 0 };
    const lively = { at: 0, speed: 0 };
    after(0.5, hz, (dt) => { value = approach(value, 1, dt, 6); spring(calm, 1, dt, 9); spring(lively, 1, dt, 9, 0.7); });
    return [value, calm.at, lively.at];
  };
  [at(30), at(144)].forEach((other) => other.forEach((value, i) => near(value, at(60)[i], 1e-9)));
});

test('a settling value starts from rest, and starts again when somebody else sets it', () => {
  const memory = {};
  const first = settle(memory, 1.72, 1.05, 1 / 60, 14);
  assert.ok(1.72 - first > 0 && 1.72 - first < 0.03, 'no snap on the first frame');
  let height = first;
  after(1, 60, (dt) => { height = settle(memory, height, 1.05, dt, 14); });
  assert.equal(height, 1.05);
  near(settle(memory, 0.34, 1.72, 1 / 60, 8), 0.34, 0.02, 'set from outside: it rises from there, from rest');
});

test('walking gets going and stops over a few frames, never at once', () => {
  const velocity = { x: 0, z: 0 };
  let gone = 0;
  const speeds = [];
  after(0.5, 60, (dt) => { gone += glide(velocity, 0, -6.25, dt).z; speeds.push(-velocity.z); });
  assert.ok(speeds[0] > 1 && speeds[0] < 2, 'under a third of full speed after one frame');
  assert.ok(speeds[10] > 5.6, 'and nearly there within a fifth of a second');
  near(-gone, 6.25 * 0.5 - 6.25 / 15, 0.02);
  const stopping = [];
  after(0.5, 60, (dt) => { glide(velocity, 0, 0, dt); stopping.push(-velocity.z); });
  assert.ok(stopping[0] > 3.5, 'still going on the first frame without a key');
  assert.ok(stopping[11] < 0.2 && Math.abs(stopping.at(-1)) === 0, 'at rest within a fifth of a second, and truly at rest');
});

test('the way walked does not depend on the frame rate', () => {
  const way = (hz) => {
    const velocity = { x: 0, z: 0 };
    let x = 0;
    after(1, hz, (dt) => { x += glide(velocity, 6.25, 0, dt).x; });
    return x;
  };
  near(way(30), way(144), 0.001);
});

test('a foot lands once in each turn of the step cycle, and the first one comes at once', () => {
  assert.equal(footfalls(6.2, 6.3), true);
  assert.equal(footfalls(6.3, 12.5), false);
  const phase = firstStep(41);
  assert.ok(phase >= 41 - 1.6 && footfalls(phase, phase + 1.7) && !footfalls(phase, phase + 1.5));
});

test('a heavy door gets going, arrives within half a second, knocks back once and ends open', () => {
  const swing = Array.from({ length: 60 }, (_, i) => doorSwing(i / 60));
  assert.equal(swing[0], 0);
  assert.ok(swing[1] < 0.04, 'it does not jump open');
  assert.ok(doorSwing(0.3) > 0.9, 'open enough to walk through');
  assert.ok(Math.max(...swing) <= 1, 'never beyond its stop');
  assert.equal(doorSwing(DOOR_SECONDS), 1);
  swing.slice(1).forEach((open, i) => assert.ok(Math.abs(open - swing[i]) < 0.09));
});

test('a drawer slides out softly, comes to rest, and never goes back through the dresser', () => {
  const drawer = { slide: 0 };
  const seen = [];
  let rest = false;
  for (let i = 0; i < 90 && !rest; i++) { rest = slideDrawer(drawer, 0.42, 1 / 60); seen.push(drawer.slide); }
  assert.ok(rest && drawer.slide === 0.42 && seen[0] < 0.04);
  rest = false;
  for (let i = 0; i < 90 && !rest; i++) { rest = slideDrawer(drawer, 0, 1 / 30); assert.ok(drawer.slide >= 0); }
  assert.ok(rest && drawer.slide === 0);
});

test('a fall gathers speed, hits the floor and stays down', () => {
  assert.equal(fallen(0), 0);
  assert.ok(fallen(0.1) < 0.06 && fallen(0.4) - fallen(0.3) > fallen(0.2) - fallen(0.1));
  assert.equal(fallen(0.45), 1);
  assert.ok(fallen(0.56) < 0.99, 'a small bounce');
  near(fallen(3), 1, 0.001);
});

test('climbing into a wardrobe dips on landing and ends level', () => {
  assert.equal(stepOver(0), 0);
  near(stepOver(1), 0, 1e-12);
  assert.ok(stepOver(0.4) > 0.03 && stepOver(0.8) < -0.04);
  for (let i = 1; i <= 57; i++) assert.ok(Math.abs(stepOver(i / 57) - stepOver((i - 1) / 57)) < 0.012);
});

test('a tremor stays inside its size', () => {
  for (let i = 0; i < 600; i++) {
    const { x, y } = tremor(i / 60, 0.2);
    assert.ok(Math.abs(x) <= 0.1 && Math.abs(y) <= 0.1);
  }
  assert.ok(tremor(3, 0).x === 0 && tremor(3, 0).y === 0);
});
