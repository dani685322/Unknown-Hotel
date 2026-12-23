import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { WARES, canUse } from '../src/data/lostProperty.js';
import { shopRoom } from '../src/core/lostThings.js';
import { seedForFloor } from '../src/world/floors.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { chooseEntityEncounter, createRoomPlan } from '../src/world/legacyRoomGeneration.js';

const layout = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/lostproperty-layout.json', import.meta.url), 'utf8'));
const ware = (id) => WARES.find((one) => one.id === id);
const lighter = (charges) => ({ id: 'lighter', charges, maxCharges: 100 });

test('the office always lies behind Door 025 and Door C17, is entered through the middle, and nobody hunts there', () => {
  for (const [floor, door] of [[1, 25], [2, 17]]) for (let i = 1; i <= 100; i++) {
    const seed = seedForFloor(i, floor);
    assert.equal(shopRoom(seed), door);
    assert.equal(createRoomPlan(door, seed).roomType, 'lostproperty');
    assert.equal(layOutHotel(seed)[door].entranceX, 0);
    assert.equal(chooseEntityEncounter({ roomType: 'lostproperty', roomNum: door, sessionSeed: seed, lastEntityRoom: -10, chance: 1.8 }), null);
  }
  assert.equal(shopRoom(seedForFloor(1, 3)), null, 'nobody has time for him on the Back Stairs');
});

test('there is a place on the counter for everything, within reach', () => {
  assert.equal(layout.wares.length, WARES.length);
  layout.wares.forEach(({ x, y, z }, i) => {
    assert.ok(y > 0.9 && y < 1.3, 'on the counter');
    layout.wares.slice(i + 1).forEach((other) => assert.ok(Math.hypot(x - other.x, z - other.z) > 0.45, 'two things in one place'));
  });
  assert.ok(layout.keeper && layout.bell);
});

test('nobody swaps for what they cannot use, and gold plays no part in it', () => {
  const customer = { hp: 60, inventory: [lighter(20)] };
  WARES.forEach((one) => assert.deepEqual(canUse(one, customer), { ok: true }, one.id));
  assert.equal(canUse(ware('bandage'), { ...customer, hp: 100 }).ok, false);
  assert.equal(canUse(ware('battery'), { ...customer, inventory: [lighter(99)] }).ok, false);
  assert.equal(canUse(ware('battery'), { ...customer, inventory: [] }).ok, false, 'no light that it would fit');
  assert.equal(canUse(ware('crucifix'), { ...customer, inventory: [{ id: 'crucifix', charges: 50, maxCharges: 50 }] }).ok, false, 'fifty of a kind fill a slot');
  assert.equal(canUse(ware('lockpick'), { ...customer, inventory: [{ id: 'lockpick', charges: 49, maxCharges: 50 }] }).ok, true);
  assert.equal(canUse(ware('vitamins'), { ...customer, inventory: Array.from({ length: 6 }, (_, i) => ({ id: `x${i}`, charges: 1, maxCharges: 1 })) }).ok, false, 'the bag is full');
  const all = [...WARES.map(({ words }) => words), canUse(ware('bandage'), { ...customer, hp: 100 }).why];
  assert.ok(all.every((text) => !/gold|price/i.test(text)));
});
