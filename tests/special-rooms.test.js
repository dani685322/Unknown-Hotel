import assert from 'node:assert/strict';
import test from 'node:test';
import { createRoomPlan, specialRoomsOf } from '../src/world/legacyRoomGeneration.js';
import { SPECIAL_ROOMS, roamingRooms } from '../src/world/specialRooms.js';
import { FLOORS, lastRoomOf, seedForFloor } from '../src/world/floors.js';

for (const floor of [1, 2, 3]) test(`every run on floor ${floor} meets each big room, as often as there are rounds, and never two close together`, () => {
  const KINDS = roamingRooms(floor);
  const { fixed, deal } = FLOORS[floor];
  let seen = 0;
  for (let n = 1; n <= 400; n++) {
    const seed = seedForFloor(n, floor);
    const rooms = [...specialRoomsOf(seed)];
    const doors = rooms.map(([room]) => room).sort((a, b) => a - b);
    KINDS.forEach((kind) => assert.ok(rooms.some(([, name]) => name === kind), `seed ${seed} has no ${kind}`));
    doors.slice(1).forEach((door, i) => assert.ok(door - doors[i] >= 3, `seed ${seed}: doors ${doors[i]} and ${door}`));
    rooms.forEach(([room, kind]) => {
      assert.ok(room >= SPECIAL_ROOMS[kind].from && room >= deal.first && room <= deal.last && !deal.clear.includes(room) && !Object.hasOwn(fixed, room), `${kind} behind Door ${room}`);
      assert.equal(createRoomPlan(room, seed).roomType, kind);
      assert.notEqual(createRoomPlan(room - 1, seed).roomType, 'dupe', 'they are entered through the middle of the wall');
    });
    seen += rooms.length;
  }
  const wanted = KINDS.reduce((sum, kind) => sum + (SPECIAL_ROOMS[kind].half ? 1 : deal.rounds), 0);
  assert.ok(seen / 400 > wanted * 0.85, `only ${seen / 400} big rooms in a run, of ${wanted}`);
});

test('the other rooms stay as they were, and every player gets the same building', () => {
  // How many of each ordinary kind a run has at least; there are fewer doors than there once were, and only halls with a light can become big rooms.
  const least = { 1: { dark: 5, locked: 4, dupe: 1, standard: 18 }, 2: { dark: 3, locked: 2, dupe: 0, standard: 12 } };
  for (const floor of [1, 2]) {
    const sum = {};
    for (let n = 1; n <= 40; n++) {
      const seed = seedForFloor(n, floor);
      const typesOf = () => Array.from({ length: lastRoomOf(seed) + 1 }, (_, room) => createRoomPlan(room, seed).roomType);
      const types = typesOf();
      assert.deepEqual(types, typesOf());
      for (const [room, { roomType }] of Object.entries(FLOORS[floor].fixed)) assert.equal(types[room], roomType);
      // The rooms with one place in the building are entered in the middle, so no hall with two doors stands before them, and none of them comes twice.
      for (const room of Object.keys(FLOORS[floor].fixed)) if (room > 0) assert.notEqual(types[room - 1], 'dupe', `before Door ${room} of seed ${seed}`);
      for (const { roomType } of Object.values(FLOORS[floor].fixed)) assert.equal(types.filter((one) => one === roomType).length, 1, roomType);
      for (const [type, few] of Object.entries(least[floor])) { const count = types.filter((one) => one === type).length; assert.ok(count >= few, `${count} ${type} in seed ${seed}`); sum[type] = (sum[type] ?? 0) + count / 40; }
    }
    const share = (type) => sum[type] / Object.values(sum).reduce((all, count) => all + count, 0);
    assert.ok(share('dark') > 0.15 && share('locked') > 0.15 && share('dupe') > 0.06 && share('standard') > 0.4, JSON.stringify(sum));
  }
});
