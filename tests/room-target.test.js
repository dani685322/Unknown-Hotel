import test from 'node:test';
import assert from 'node:assert/strict';
import { ROOM_KEYWORDS, resolveRoomTarget } from '../src/core/roomTarget.js';
import { FLOORS, seedForFloor } from '../src/world/floors.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';

const LAST = FLOORS[1].rooms;
const planAt = (room) => createRoomPlan(room, 8675309);

test('room targets accept numbers, padding and room/door prefixes', () => {
  for (const text of ['12', '012', 'door 12', 'Room 012', 'door012']) assert.equal(resolveRoomTarget(text), 12, text);
  assert.equal(resolveRoomTarget('0'), 0);
  assert.equal(resolveRoomTarget('100'), LAST);
});

test('room targets reject blanks, unknown words and rooms outside the hotel', () => {
  for (const text of ['', '   ', undefined, null, '101', '102', '-1', 'attic', '1.5', 'constructor', 'C07']) {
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
  assert.equal(at('next', LAST), -1);
  assert.equal(at('+5', LAST - 4), -1);
  assert.equal(at('prev', 0), -1);
});

test('landmarks match the room plan and type searches find the next match', () => {
  for (const type of ['seek', 'library', 'courtyard', 'dining', 'longhall', 'lostproperty', 'reception', 'finale']) assert.equal(planAt(resolveRoomTarget(type)).roomType, type);
  assert.deepEqual(['lobby', 'shop', 'dinner', 'concierge', 'chase', 'switchboard'].map((word) => resolveRoomTarget(word)), [0, 25, 37, 50, 71, 100]);
  const dark = resolveRoomTarget('dark', { current: 10, planAt });
  assert.equal(planAt(dark).roomType, 'dark');
  for (let room = 11; room < dark; room++) assert.notEqual(planAt(room).roomType, 'dark');
  const gallery = resolveRoomTarget('gallery', { current: LAST, planAt });
  assert.ok(gallery >= 1 && gallery < LAST, 'the search goes on at the front');
  assert.equal(planAt(gallery).variation, 'gallery');
});

test('every name of a place that is offered on a floor leads there', () => {
  for (const floor of [1, 2, 3]) {
    const seed = seedForFloor(8675309, floor);
    for (const [room, { roomType }] of Object.entries(FLOORS[floor].fixed)) assert.equal(resolveRoomTarget(roomType, { floor, current: 5 }), Number(room), `${roomType} on floor ${floor}`);
    const plan = (room) => createRoomPlan(room, seed);
    for (const word of ROOM_KEYWORDS) { const room = resolveRoomTarget(word, { floor, current: 5, previous: 4, planAt: plan }); assert.ok(room >= -1 && room <= FLOORS[floor].rooms, word); }
  }
});
