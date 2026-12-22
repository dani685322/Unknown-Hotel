import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { LOST_PROPERTY_DOOR, WARES, canBuy } from '../src/data/lostProperty.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { chooseEntityEncounter, createRoomPlan } from '../src/world/legacyRoomGeneration.js';

const layout = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/lostproperty-layout.json', import.meta.url), 'utf8'));
const ware = (id) => WARES.find((one) => one.id === id);
const lighter = (charges) => ({ id: 'lighter', charges, maxCharges: 100 });

test('the shop always lies behind Door 52, is entered through the middle, and nobody hunts there', () => {
  for (let seed = 1; seed <= 200; seed++) {
    assert.equal(createRoomPlan(LOST_PROPERTY_DOOR, seed).roomType, 'lostproperty');
    assert.equal(layOutHotel(seed)[LOST_PROPERTY_DOOR].entranceX, 0);
    assert.equal(chooseEntityEncounter({ roomType: 'lostproperty', roomNum: 52, sessionSeed: seed, lastEntityRoom: -10, chance: 1.8 }), null);
  }
});

test('there is a place on the counter for everything, within reach', () => {
  assert.equal(layout.wares.length, WARES.length);
  layout.wares.forEach(({ x, y, z }, i) => {
    assert.ok(y > 0.9 && y < 1.3, 'on the counter');
    layout.wares.slice(i + 1).forEach((other) => assert.ok(Math.hypot(x - other.x, z - other.z) > 0.45, 'two things in one place'));
  });
  assert.ok(layout.keeper && layout.bell);
});

test('nobody is sold what they cannot pay or use', () => {
  const rich = { gold: 500, hp: 60, inventory: [lighter(20)] };
  WARES.forEach((one) => assert.deepEqual(canBuy(one, rich), { ok: true }, one.id));
  WARES.forEach((one) => assert.equal(canBuy(one, { ...rich, gold: one.price - 1 }).poor, true, one.id));
  assert.equal(canBuy(ware('bandage'), { ...rich, hp: 100 }).ok, false);
  assert.equal(canBuy(ware('battery'), { ...rich, inventory: [lighter(99)] }).ok, false);
  assert.equal(canBuy(ware('crucifix'), { ...rich, inventory: [{ id: 'crucifix', charges: 50, maxCharges: 50 }] }).ok, false);
  assert.equal(canBuy(ware('lockpick'), { ...rich, inventory: [{ id: 'lockpick', charges: 49, maxCharges: 50 }] }).ok, true);
  assert.equal(canBuy(ware('vitamins'), { ...rich, inventory: Array.from({ length: 6 }, (_, i) => ({ id: `x${i}`, charges: 1, maxCharges: 1 })) }).ok, false, 'the bag is full');
  assert.ok(WARES.reduce((sum, { price }) => sum + price, 0) > 250, 'you have to choose');
});
