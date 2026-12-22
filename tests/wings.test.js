import assert from 'node:assert/strict';
import test from 'node:test';
import { WINGS, WING_STARTS, newWing, wingOf, wingOrder } from '../src/world/wings.js';

test('every run visits all the wings, starting and ending in the crimson one', () => {
  const orders = new Set();
  for (let seed = 1; seed < 200; seed++) {
    const order = wingOrder(seed);
    assert.equal(order.length, WING_STARTS.length);
    assert.equal(order[0], 'crimson');
    assert.equal(order.at(-1), 'crimson');
    assert.deepEqual([...new Set(order)].sort(), Object.keys(WINGS).sort());
    order.slice(1).forEach((wing, i) => assert.notEqual(wing, order[i], 'a new wing always looks different'));
    orders.add(order.join());
  }
  assert.ok(orders.size > 15, 'the order changes from run to run');
});

test('a room always belongs to the same wing, and only the first room of a stretch announces it', () => {
  for (let room = 0; room <= 100; room++) assert.equal(wingOf(room, 4242), wingOf(room, 4242));
  assert.equal(newWing(0, 7), null);
  assert.equal(newWing(18, 7), null);
  assert.equal(newWing(17, 7), WINGS[wingOf(17, 7)].name);
  assert.equal(wingOf(16, 7), 'crimson');
});
