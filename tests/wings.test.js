import assert from 'node:assert/strict';
import test from 'node:test';
import { WINGS, newWing, wingOf, wingOrder } from '../src/world/wings.js';
import { FLOORS, lastRoomOf } from '../src/world/floors.js';
import { hoursGone } from '../src/core/nightHours.js';

const { starts } = FLOORS[1];

test('every run visits all the wings, starting and ending in the crimson one', () => {
  const orders = new Set();
  for (let seed = 1; seed < 200; seed++) {
    const order = wingOrder(seed);
    assert.equal(order.length, starts.length);
    assert.equal(order[0], 'crimson');
    assert.equal(order.at(-1), 'crimson');
    assert.deepEqual([...new Set(order)].sort(), Object.keys(WINGS).sort());
    order.slice(1).forEach((wing, i) => assert.notEqual(wing, order[i], 'a new wing always looks different'));
    orders.add(order.join());
  }
  assert.ok(orders.size > 15, 'the order changes from run to run');
});

test('a wing is two hours of the night long, and only its first room announces it', () => {
  assert.deepEqual(starts, [0, 17, 34, 50, 67, 84]);
  assert.deepEqual(starts.map((start) => hoursGone(start, FLOORS[1])), [0, 2, 4, 6, 8, 10], 'each wing starts when the clock strikes an even hour');
  for (let room = 0; room <= lastRoomOf(4242); room++) {
    assert.equal(wingOf(room, 4242), wingOrder(4242)[starts.findLastIndex((start) => room >= start)], `Door ${room}`);
    assert.equal(newWing(room, 7), room > 0 && starts.includes(room) ? WINGS[wingOf(room, 7)].name : null, `Door ${room}`);
  }
  assert.equal(wingOf(16, 7), 'crimson');
  assert.notEqual(wingOf(17, 7), 'crimson');
});
