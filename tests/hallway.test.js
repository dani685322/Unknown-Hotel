import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { baysOf, besideDoors, planHallway, thingInfo } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';
import { footOf } from '../src/world/furnishings.js';

const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];
const piecesOf = (file) => {
  const bytes = fs.readFileSync(new URL(`../src/assets/rooms/${file}.glb`, import.meta.url));
  return JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString()).nodes.map(({ name }) => `${file}:${name}`);
};
const kit = ['hall', 'parts', 'service'].flatMap(piecesOf);

function* hallways(seeds) {
  for (let seed = 1; seed <= seeds; seed++) {
    const hotel = layOutHotel(seed * 97);
    for (const { roomNum, roomType, entranceX, exitX } of hotel) {
      if (!ORDINARY.includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed * 97);
      const input = { ...plan, seed: seed * 97, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] };
      yield { input, hall: planHallway(input) };
    }
  }
}

test('bays fill a wall exactly, and end walls leave their doors free', () => {
  for (const length of [19, 22, 24, 25]) {
    const { pitch, pilasters, middles } = baysOf(length);
    assert.ok(pitch > 2.9 && pitch < 3.6);
    assert.equal(middles.length, pilasters.length + 1);
    assert.ok(Math.abs(middles.at(-1) - pitch / 2 + length) < 1e-9);
  }
  assert.deepEqual(besideDoors(10.5, [0]), [[-5.25, -1.52], [1.52, 5.25]]);
  assert.equal(besideDoors(10.5, [-2.4, 2.4]).length, 3);
});

test('every hallway can be crossed, and its wardrobes and dressers can be used', () => {
  let looked = 0;
  for (const { input, hall } of hallways(15)) { // about 65 of them stand in a hotel with 100 doors
    const { width, length, roomNum, roomType, entranceX } = input;
    const boxes = [...hall.colliders, ...hall.wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...hall.dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 })), ...hall.furniture.map(footOf)];
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: boxes }, 0.4);
    const reaches = (to, slack, what) => { const end = findPath(grid, { x: entranceX, z: -1.2 }, to).at(-1); assert.ok(Math.hypot(end.x - to.x, end.z - to.z) <= slack, `${what} in room ${roomNum} (${roomType}, seed ${input.seed})`); };
    input.exitDoors.forEach((x) => reaches({ x, z: -length + 1.1 }, 0.6, 'an exit'));
    [hall.lever, hall.niche].forEach((spot) => { if (spot) reaches({ x: spot.x - Math.sign(spot.x) * 1.1, z: spot.z }, 0.8, 'a lever or a niche'); });
    [...hall.wardrobes, ...hall.dressers].forEach(({ x, z }) => reaches({ x: x - Math.sign(x) * 1.35, z }, 0.7, 'a wardrobe or dresser'));
    boxes.forEach((a, i) => boxes.slice(i + 1).forEach((b) => assert.ok(!(a.maxX - 0.02 > b.minX && a.minX + 0.02 < b.maxX && a.maxZ - 0.02 > b.minZ && a.minZ + 0.02 < b.maxZ), `things overlap in room ${roomNum} (${roomType}, seed ${input.seed})`)));
    looked++;
  }
  assert.ok(looked > 900, `only ${looked}`);
});

test('hallways are the same for everyone, use only modelled pieces and differ from each other', () => {
  const used = new Set();
  const looks = new Set();
  for (const { input, hall } of hallways(4)) {
    assert.deepEqual(hall, planHallway(input));
    hall.placements.forEach(({ piece, file = 'hall', sx = 1 }) => {
      used.add(`${file}:${piece}`);
      if (/wainscot|cornice|beam|coffer/.test(piece)) assert.ok(sx > (hall.niche ? 0.2 : 0.4) && sx < 1.45, `${piece} stretched by ${sx}`);
    });
    looks.add(hall.placements.map(({ piece }) => piece).join());
  }
  used.forEach((piece) => assert.ok(kit.includes(piece), `${piece} is not modelled`));
  assert.ok(looks.size > 250, `${looks.size} different hallways`);
  assert.ok(thingInfo('guestdoor_a').number);
});

test('a run has some barred doors, each with a lever, and some niches behind pictures', () => {
  let gates = 0;
  let niches = 0;
  for (const { input, hall } of hallways(20)) {
    assert.equal(Boolean(hall.lever), input.gate, `the lever in room ${input.roomNum}`);
    if (hall.lever) { gates++; assert.ok(hall.lever.z < -2.5 && hall.lever.z > -input.length * 0.7); }
    if (!hall.niche) continue;
    niches++;
    assert.ok(['crucifix', 'vitamins', 'lockpicks', 'coins_large'].includes(hall.niche.find.kind));
    const { side, z } = hall.niche;
    const inTheWay = hall.placements.filter((at) => at.piece !== 'cornice' && Math.sign(at.x) === side && Math.abs(Math.abs(at.x) - input.width / 2) < 0.3 && Math.abs(at.z - z) < 0.6);
    assert.deepEqual(inTheWay, [], `something hangs before the niche in room ${input.roomNum}`);
  }
  assert.ok(gates / 20 > 2 && gates / 20 < 8, `${gates / 20} gates in a run`);
  assert.ok(niches / 20 > 2 && niches / 20 < 10, `${niches / 20} niches in a run`);
});
