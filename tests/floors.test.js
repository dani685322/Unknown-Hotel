import assert from 'node:assert/strict';
import test from 'node:test';
import { CELLAR_SEED, castOf, doorName, floorOfRun, readFloor, sceneOf, seedForFloor } from '../src/world/floors.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { DEPTHS, WINGS, WING_STARTS, newWing, styleOf, wingOf } from '../src/world/wings.js';
import { planHallway, belowThings } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';
import { resolveRoomTarget } from '../src/core/roomTarget.js';
import { rulesInWords } from '../src/data/houseRules.js';
import { isSpentKey, keyFits, roomKey } from '../src/core/runRules.js';
import { findLabel } from '../src/core/closeUp.js';
import { slotNote } from '../src/ui/hudParts.js';
import { recordRunResult } from '../src/data/savedata.js';

test('the seed says which floor a run is on, and the hotel keeps every seed it had', () => {
  for (const seed of [1, 4242, 999_999, 0xffffffff]) {
    assert.equal(floorOfRun(seed), 1);
    const below = seedForFloor(seed, 2);
    assert.equal(floorOfRun(below), 2);
    assert.ok(Number.isSafeInteger(below) && below > CELLAR_SEED - 1);
    assert.equal(seedForFloor(below, 1), seed);
    assert.equal(seedForFloor(below, 2), below);
  }
  assert.deepEqual([undefined, null, '2', 2, 3, {}].map(readFloor), [1, 1, 2, 2, 1, 1]);
  assert.deepEqual([doorName(7, 5), doorName(7, seedForFloor(5, 2)), doorName(100, seedForFloor(5, 2))], ['007', '107', '200']);
  assert.deepEqual([sceneOf('library', 5), sceneOf('library', seedForFloor(5, 2)), sceneOf('dark', seedForFloor(5, 2))], ['library', 'boilerhouse', 'dark']);
  assert.deepEqual([castOf('figure', 5), castOf('figure', seedForFloor(5, 2)), castOf('eyes', seedForFloor(5, 2))], ['figure', 'stoker', 'eyes']);
});

test('the Cellars go down through six depths, always in the same order', () => {
  const names = new Set();
  for (const n of [3, 77, 4242]) {
    const seed = seedForFloor(n, 2);
    assert.deepEqual(WING_STARTS.map((start) => wingOf(start, seed)), Object.keys(DEPTHS));
    WING_STARTS.slice(1).forEach((start) => names.add(newWing(start, seed)));
    assert.equal(createRoomPlan(5, seed).kit, 'vault');
    assert.equal(createRoomPlan(5, n).kit, null);
  }
  assert.equal(names.size, 5);
  Object.values(DEPTHS).forEach((depth) => { assert.ok(belowThings(depth.kit)); assert.equal(depth.tones.length, 3); });
  Object.keys({ ...WINGS, ...DEPTHS }).forEach((name) => assert.ok(styleOf(name).lamp));
});

test('every hall of the Cellars can be crossed, and its wardrobes, dressers and levers can be used', () => {
  let looked = 0;
  const shapes = new Set();
  for (let n = 1; n <= 12; n++) {
    const seed = seedForFloor(n * 97, 2);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      if (!['standard', 'dark', 'locked', 'dupe'].includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed);
      const { width, length, variation } = plan;
      const hall = planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] });
      const where = `room ${roomNum} (${variation}, ${roomType}, seed ${n * 97})`;
      shapes.add(variation);
      hall.placements.forEach(({ piece, file }) => assert.ok(file === plan.kit, `${piece} from ${file} in ${where}`));
      const boxes = [...hall.colliders, ...hall.wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...hall.dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 }))];
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: boxes }, 0.4);
      const reaches = (to, slack, what) => { const end = findPath(grid, { x: entranceX, z: -1.2 }, to).at(-1); assert.ok(Math.hypot(end.x - to.x, end.z - to.z) <= slack, `${what} in ${where}`); };
      (roomType === 'dupe' ? [-2.4, 2.4] : [exitX]).forEach((x) => reaches({ x, z: -length + 1.1 }, 0.6, 'an exit'));
      if (hall.lever) reaches({ x: hall.lever.x - Math.sign(hall.lever.x) * 1.1, z: hall.lever.z }, 0.8, 'a lever');
      [...hall.wardrobes, ...hall.dressers].forEach(({ x, z }) => reaches({ x: x - Math.sign(x) * 1.35, z }, 0.7, 'a wardrobe or dresser'));
      boxes.forEach((a, i) => boxes.slice(i + 1).forEach((b) => assert.ok(!(a.maxX - 0.02 > b.minX && a.minX + 0.02 < b.maxX && a.maxZ - 0.02 > b.minZ && a.minZ + 0.02 < b.maxZ), `things overlap in ${where}`)));
      looked++;
    }
  }
  assert.ok(looked > 900);
  assert.ok(['corridor', 'narrow', 'arches', 'screens', 'columns', 'salon', 'drift'].every((shape) => shapes.has(shape)) && !shapes.has('service') && !shapes.has('gallery'));
});

test('a key carries the number of its door, and fits it on both floors', () => {
  const seed = seedForFloor(5, 2);
  assert.equal(roomKey(7, seed).name, 'Key 107');
  assert.equal(slotNote(roomKey(7, seed)), '107');
  assert.equal(findLabel({ kind: 'roomkey', door: 7 }, seed), 'Key to Door 107');
  assert.ok(keyFits(roomKey(7, seed), 7) && !isSpentKey(roomKey(7, seed), 6) && isSpentKey(roomKey(7, seed), 7));
  assert.equal(roomKey(7, 5).name, 'Key 007');
});

test('each floor has a best door of its own', () => {
  const store = {};
  globalThis.localStorage = { getItem: (key) => store[key] ?? null, setItem: (key, value) => { store[key] = String(value); }, removeItem: (key) => { delete store[key]; } };
  assert.deepEqual([recordRunResult({ door: 4, below: true }), recordRunResult({ door: 3 })].map(({ isNewBest }) => isNewBest), [true, true]);
  const { stats, isNewBest } = recordRunResult({ door: 2 });
  assert.deepEqual([stats.bestDoor, stats.bestBelow, isNewBest], [3, 4, false]);
});

test('tp understands the numbers on the doors of both floors, and the names down there', () => {
  const below = { floor: 2, current: 10 };
  assert.equal(resolveRoomTarget('150', below), 50);
  assert.equal(resolveRoomTarget('50', below), 50);
  assert.equal(resolveRoomTarget('200', below), 100);
  assert.equal(resolveRoomTarget('100', below), 0, 'the Lower Reception');
  assert.equal(resolveRoomTarget('201', below), -1);
  assert.equal(resolveRoomTarget('boilerhouse', below), 50);
  assert.equal(resolveRoomTarget('150', { current: 10 }), -1);
  assert.equal(resolveRoomTarget('boilerhouse', { current: 10 }), -1);
  assert.equal(rulesInWords('Normal', [], 2), 'Cellars');
  assert.equal(rulesInWords('Hard', ['thin_skin'], 2), 'Cellars, Hard, 1 rule');
  assert.equal(rulesInWords('Normal', []), 'Normal');
});
