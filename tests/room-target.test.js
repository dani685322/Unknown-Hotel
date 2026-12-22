import test from 'node:test';
import assert from 'node:assert/strict';
import { resolveRoomTarget } from '../src/core/roomTarget.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';

const planAt = (room) => createRoomPlan(room, 8675309);

test('room targets accept numbers, padding and room/door prefixes', () => {
  for (const text of ['12', '012', 'door 12', 'Room 012', 'door012']) assert.equal(resolveRoomTarget(text), 12, text);
  assert.equal(resolveRoomTarget('0'), 0);
  assert.equal(resolveRoomTarget('100'), 100);
});

test('room targets reject blanks, unknown words and rooms outside the hotel', () => {
  for (const text of ['', '   ', undefined, null, '101', '-1', 'attic', '1.5', 'constructor']) {
    assert.equal(resolveRoomTarget(text, { planAt }), -1, String(text));
  }
});

test('relative targets move from the current room and stop at both ends', () => {
  const at = (text, current, previous) => resolveRoomTarget(text, { current, previous });
  assert.equal(at('next', 41), 42);
  assert.equal(at('prev', 41), 40);
  assert.equal(at('+5', 41), 46);
  assert.equal(at('-1', 41), 40);
  assert.equal(at('back', 41, 7), 7);
  assert.equal(at('back', 41), -1);
  assert.equal(at('next', 100), -1);
  assert.equal(at('prev', 0), -1);
});

test('landmarks match the room plan and type searches find the next match', () => {
  for (const type of ['seek', 'library', 'courtyard', 'finale']) assert.equal(planAt(resolveRoomTarget(type)).roomType, type);
  const dark = resolveRoomTarget('dark', { current: 10, planAt });
  assert.equal(planAt(dark).roomType, 'dark');
  for (let room = 11; room < dark; room++) assert.notEqual(planAt(room).roomType, 'dark');
  assert.ok(resolveRoomTarget('gallery', { current: 100, planAt }) >= 1);
});
