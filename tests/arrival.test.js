import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { ARRIVAL_SECONDS, doorsBehind, liftArrival } from '../src/arrivalMethods.js';

test('the lift rides, stops, opens, and only then you step out', () => {
  assert.equal(liftArrival(0).doors, 0);
  assert.equal(liftArrival(3).needle, 1, 'the needle has arrived when the bell rings');
  for (let time = 0; time <= ARRIVAL_SECONDS; time += 0.05) {
    const { doors, out, shake } = liftArrival(time);
    if (out > 0.02) assert.ok(doors > 0.75, `at ${time.toFixed(2)} s you walk through a shut door`);
    assert.ok(shake < 0.06);
  }
  assert.deepEqual([liftArrival(ARRIVAL_SECONDS).out, liftArrival(ARRIVAL_SECONDS).done], [1, true]);
  assert.equal(doorsBehind(ARRIVAL_SECONDS), 1);
  assert.equal(doorsBehind(ARRIVAL_SECONDS + 2.6), 0);
});

test('the lift has its moving parts', () => {
  const bytes = fs.readFileSync(new URL('../src/assets/rooms/arrival.glb', import.meta.url));
  const names = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString()).nodes.map(({ name }) => name);
  ['lift_front', 'lift_cabin', 'doorLeft', 'doorRight', 'needle'].forEach((name) => assert.ok(names.includes(name), name));
});
