import assert from 'node:assert/strict';
import test from 'node:test';
import { RIDE_SECONDS, SYMBOLS, liftRide } from '../src/core/puzzles.js';
import { SIGNS } from '../src/core/errandRooms.js';

test('every sign on a book and on a brass plate has a picture, and nothing in it looks at you', () => {
  SIGNS.forEach((sign) => assert.match(SYMBOLS[sign], /^M[\d.]/));
  assert.deepEqual(Object.keys(SYMBOLS).sort(), [...SIGNS].sort());
});

test('the lift ride steps in, closes, climbs and ends in white', () => {
  assert.deepEqual(liftRide(0), { inside: 0, turned: 0, gate: 0, height: 0, white: 0, done: false });
  assert.equal(liftRide(1).gate, 1, 'open while you step in');
  assert.equal(liftRide(2.2).gate, 0);
  assert.equal(liftRide(2.2).height, 0, 'it leaves only once the gate is shut');
  let before = 0;
  for (let time = 0; time <= RIDE_SECONDS; time += 0.05) { const { height } = liftRide(time); assert.ok(height >= before && height - before < 0.4); before = height; }
  assert.deepEqual([liftRide(RIDE_SECONDS).white, liftRide(RIDE_SECONDS).done], [1, true]);
});
