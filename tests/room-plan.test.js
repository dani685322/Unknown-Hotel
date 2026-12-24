import assert from 'node:assert/strict';
import test from 'node:test';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { FLOORS, seedForFloor } from '../src/world/floors.js';

test('seeded room plans remain reproducible and hold every fixed room of the floor', () => {
  for (const floor of [1, 2, 3]) {
    const seed = seedForFloor(8675309, floor);
    const { rooms, fixed } = FLOORS[floor];
    for (let room = 0; room <= rooms; room += 1) {
      const first = createRoomPlan(room, seed);
      const second = createRoomPlan(room, seed);
      assert.deepEqual({ ...first, rng: 0 }, { ...second, rng: 0 });
      assert.equal(first.rng(), second.rng());
      assert.ok(first.width > 0 && first.length > 0 && first.height > 0);
      assert.equal(first.roomNum, room);
    }
    for (const [room, { roomType, subtitle, width, length, height }] of Object.entries(fixed)) {
      const plan = createRoomPlan(Number(room), seed);
      assert.deepEqual([plan.roomType, plan.subtitle, plan.width, plan.length, plan.height], [roomType, subtitle, width, length, height]);
    }
  }
});

test('the rooms with a scene of their own stand where the night wants them', () => {
  const at = (floor, rooms) => rooms.map((room) => createRoomPlan(room, seedForFloor(8675309, floor)).roomType);
  assert.deepEqual(at(1, [0, 17, 25, 37, 50, 71, 85, 100]), ['reception', 'courtyard', 'lostproperty', 'dining', 'library', 'seek', 'longhall', 'finale']);
  assert.deepEqual(at(2, [0, 17, 37, 57, 77, 100]), ['reception', 'lostproperty', 'railway', 'lake', 'library', 'finale']);
  assert.deepEqual(at(3, [0, 36]), ['backhall', 'timeoffice']);
});
