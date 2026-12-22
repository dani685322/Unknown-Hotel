import assert from 'node:assert/strict';
import test from 'node:test';
import { createRoomPlan, specialRoomsOf } from '../src/world/legacyRoomGeneration.js';
import { SPECIAL_ROOMS, roamingRooms } from '../src/world/specialRooms.js';
import { seedForFloor } from '../src/world/floors.js';

for (const floor of [1, 2]) test(`every run on floor ${floor} meets each big room, usually twice, and never two close together`, () => {
  const KINDS = roamingRooms(floor);
  let seen = 0;
  for (let n = 1; n <= 400; n++) {
    const seed = seedForFloor(n, floor);
    const rooms = [...specialRoomsOf(seed)];
    const doors = rooms.map(([room]) => room).sort((a, b) => a - b);
    KINDS.forEach((kind) => assert.ok(rooms.some(([, name]) => name === kind), `seed ${seed} has no ${kind}`));
    doors.slice(1).forEach((door, i) => assert.ok(door - doors[i] >= 3, `seed ${seed}: doors ${doors[i]} and ${door}`));
    rooms.forEach(([room, kind]) => {
      assert.ok(room >= SPECIAL_ROOMS[kind].from && room < 99 && ![34, 35, 50, 52, 90].includes(room));
      assert.equal(createRoomPlan(room, seed).roomType, kind);
      assert.notEqual(createRoomPlan(room - 1, seed).roomType, 'dupe', 'they are entered through the middle of the wall');
    });
    seen += rooms.length;
  }
  const wanted = KINDS.reduce((sum, kind) => sum + (SPECIAL_ROOMS[kind].half || SPECIAL_ROOMS[kind].once ? 1 : 2), 0);
  assert.ok(seen / 400 > wanted * 0.85, `only ${seen / 400} big rooms in a run, of ${wanted}`);
});

test('the other rooms stay as they were, and every player gets the same hotel', () => {
  for (let seed = 1; seed <= 40; seed++) {
    const typesOf = () => Array.from({ length: 101 }, (_, room) => createRoomPlan(room, seed).roomType);
    const types = typesOf();
    assert.deepEqual(types, typesOf());
    assert.deepEqual([0, 35, 50, 90, 100].map((room) => types[room]), ['reception', 'seek', 'library', 'courtyard', 'finale']);
    [['dark', 6], ['locked', 6], ['dupe', 2], ['standard', 25]].forEach(([type, least]) => assert.ok(types.filter((one) => one === type).length >= least, `${type} in seed ${seed}`));
  }
});
