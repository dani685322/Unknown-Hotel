import assert from 'node:assert/strict';
import test from 'node:test';
import { STEAM, steamAt, steamBurns, steamSpots } from '../src/entities/steamRules.js';
import { planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan, createSeededRng } from '../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../src/world/floors.js';

test('steam hisses before it blows, and rests long enough to walk through', () => {
  const modes = [];
  for (let time = 0; time < 9; time += 0.05) { const { mode, strength } = steamAt(time); if (modes.at(-1) !== mode) modes.push(mode); assert.ok(strength >= 0 && strength <= 1); }
  assert.deepEqual(modes.slice(0, 4), ['warns', 'blows', 'rests', 'warns']);
  // Walking (6.25 m a second when standing up, 3 at least) through a jet takes far less than a rest.
  assert.ok((STEAM.deep * 2 + 0.6) / 3 < STEAM.rests);
});

test('it burns whoever stands in it, but nobody who crouches', () => {
  const blowing = steamAt(STEAM.warns + 1);
  assert.equal(steamBurns({ z: -9 }, { z: -9.2, crouching: false }, blowing), true);
  assert.equal(steamBurns({ z: -9 }, { z: -9.2, crouching: true }, blowing), false);
  assert.equal(steamBurns({ z: -9 }, { z: -10, crouching: false }, blowing), false);
  assert.equal(steamBurns({ z: -9 }, { z: -9, crouching: false }, steamAt(0.2)), false);
  assert.equal(steamBurns({ z: -9 }, { z: -9, crouching: false }, steamAt(STEAM.warns + STEAM.blows + 0.5)), false);
});

test('some halls leak, never at a door or beside a wall across the hall, the same for everybody', () => {
  let halls = 0; let leaking = 0;
  for (let n = 1; n <= 30; n++) {
    const seed = seedForFloor(n * 97, 2);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      const plan = createRoomPlan(roomNum, seed);
      if (plan.kit !== 'works' || !['standard', 'dark', 'locked', 'dupe'].includes(roomType)) continue;
      const hall = planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] });
      const spots = steamSpots({ length: plan.length, colliders: hall.colliders }, createSeededRng(n + roomNum));
      assert.deepEqual(spots, steamSpots({ length: plan.length, colliders: hall.colliders }, createSeededRng(n + roomNum)));
      halls++; if (spots.length) leaking++;
      spots.forEach(({ z, side }) => { assert.ok(z < -5 && z > -plan.length + 4 && Math.abs(side) === 1); assert.ok(!hall.colliders.some((c) => c.maxX - c.minX > 1.4 && z > c.minZ - 0.5 && z < c.maxZ + 0.5)); });
    }
  }
  assert.ok(leaking / halls > 0.25 && leaking / halls < 0.5, `${leaking} of ${halls}`);
});
