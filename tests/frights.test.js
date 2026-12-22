import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { creeperSpots, isTaken, someoneAtWindow, windowInSight } from '../src/entities/frightRules.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';
import { createSeededRng } from '../src/world/legacyRoomGeneration.js';

const garden = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/glasshouse-layout.json', import.meta.url), 'utf8'));

test('the vines lie on the ways of the winter garden, but there is always a way round them', () => {
  const { width, length } = garden.size;
  let laid = 0;
  for (let seed = 1; seed <= 60; seed++) {
    const spots = creeperSpots(garden, createSeededRng(seed));
    assert.deepEqual(spots, creeperSpots(garden, createSeededRng(seed)), 'the same for every player');
    laid += spots.length;
    for (const { x, z } of spots) {
      assert.ok(z < -4.9 && z > -length + 4.9, 'not at the doors');
      for (const spot of [...garden.wardrobes, ...garden.dressers]) assert.ok(Math.hypot(spot.x + Math.sin(spot.rotY) * 1.4 - x, spot.z + Math.cos(spot.rotY) * 1.4 - z) >= 2.2, 'not where people run to');
    }
    const colliders = [...garden.colliders, ...spots.map(({ x, z }) => ({ minX: x - 0.55, maxX: x + 0.55, minZ: z - 0.55, maxZ: z + 0.55 }))];
    const end = findPath(createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, 0.4), { x: 0, z: -2 }, { x: 0, z: -length + 1.6 }).at(-1);
    assert.ok(Math.hypot(end.x, end.z + length - 1.6) < 0.8, `seed ${seed}`);
  }
  assert.ok(laid / 60 > 2.5, `${laid / 60} in a garden`);
});

test('about one wardrobe in fifteen is taken, and none in the first rooms', () => {
  let taken = 0; let all = 0; let without = 0;
  for (let seed = 1; seed <= 300; seed++) {
    let here = 0;
    for (let room = 1; room < 100; room++) for (let i = 0; i < 2; i++) {
      const yes = isTaken(room, i, seed);
      if (room < 12) assert.equal(yes, false);
      else { all += 1; if (yes) here += 1; }
    }
    taken += here;
    if (!here) without += 1;
  }
  assert.ok(taken / all > 0.05 && taken / all < 0.09, `${taken / all}`);
  assert.equal(without, 0);
});

test('somebody stands at every fourth window that lights up, and only at one you are looking at', () => {
  assert.deepEqual([1, 2, 3, 4, 5, 6].map(someoneAtWindow), [false, true, false, false, false, true]);
  const windows = [{ x: 4, z: -6, id: 'right' }, { x: -4, z: -6, id: 'left' }, { x: 4, z: -40, id: 'far' }, { x: 0.5, z: -1, id: 'close' }];
  assert.equal(windowInSight(windows, { x: 0, z: 0 }, { x: 0.55, z: -0.83 }).id, 'right');
  assert.equal(windowInSight(windows, { x: 0, z: 0 }, { x: 0, z: 1 }), null);
  assert.equal(windowInSight([], { x: 0, z: 0 }, { x: 0, z: 1 }), null);
});
