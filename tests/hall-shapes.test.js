import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { HALL_SHAPES, hallShapesOf } from '../src/world/hallShapes.js';
import { planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { innerWalls } from '../src/entities/LegacyEntitySystem.js';
import { lineClear } from '../src/entities/pathing.js';
import { FLOORS } from '../src/world/floors.js';
import { footOf } from '../src/world/furnishings.js';

const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];
const piecesOf = (file) => {
  const bytes = fs.readFileSync(new URL(`../src/assets/rooms/${file}.glb`, import.meta.url));
  return JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString()).nodes.map(({ name }) => name);
};
const KITS = { hall: piecesOf('hall'), parts: piecesOf('parts'), service: piecesOf('service') };

function* hallways(seeds) {
  for (let s = 1; s <= seeds; s++) {
    const seed = s * 131;
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      if (!ORDINARY.includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed);
      yield { seed, plan, roomNum, roomType, entranceX, exitX, hall: planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] }) };
    }
  }
}

test('every run has nearly all shapes of hallways, and none comes again within three', () => {
  for (let seed = 1; seed <= 60; seed++) {
    const kinds = Array.from({ length: FLOORS[1].rooms + 1 }, (_, room) => createRoomPlan(room, seed).roomType);
    const met = [...hallShapesOf(seed, (room) => kinds[room]).values()].map(({ shape }) => shape);
    const often = Object.keys(HALL_SHAPES).map((name) => met.filter((one) => one === name).length);
    assert.ok(often.filter(Boolean).length >= 8, `seed ${seed} has only ${often}`);
    assert.ok(Math.max(...often) <= met.length * 0.34, `seed ${seed} repeats itself: ${often}`);
    met.forEach((shape, i) => { if (i > 3) assert.ok(shape !== met[i - 1] || shape === 'corridor', `seed ${seed}: ${shape} twice in a row`); });
  }
});

test('a shape is the same for all players and follows its own rules', () => {
  for (const { seed, plan, roomNum, roomType } of hallways(8)) {
    assert.deepEqual({ ...plan, rng: 0 }, { ...createRoomPlan(roomNum, seed), rng: 0 });
    const { width, kinds } = HALL_SHAPES[plan.variation];
    assert.equal(plan.width, width);
    assert.ok(plan.length >= 16 && plan.length <= 30);
    assert.ok(!kinds || kinds.includes(roomType), `${plan.variation} as ${roomType}`);
    assert.equal(plan.floor === 'stone', plan.variation === 'service');
    if (roomType === 'dark') assert.notEqual(plan.floor, 'wood');
  }
});

test('hallways only use pieces that exist in their kits', () => {
  const used = new Set();
  for (const { hall } of hallways(12)) hall.placements.forEach(({ piece, file = 'hall' }) => used.add(`${file}:${piece}`));
  used.forEach((name) => { const [file, piece] = name.split(':'); assert.ok(KITS[file].includes(piece), `${name} is not modelled`); });
  assert.ok([...used].filter((name) => name.startsWith('parts:')).length >= 12, [...used].join(' '));
  assert.ok([...used].filter((name) => name.startsWith('service:')).length >= 14, [...used].join(' '));
});

test('the middle stays free for whoever runs, and a wardrobe is never far', () => {
  for (const { plan: { variation, length, width }, roomNum, roomType, entranceX, exitX, hall } of hallways(12)) {
    const where = `room ${roomNum} (${variation}, ${roomType})`;
    if (variation !== 'salon' && roomType !== 'dark') {
      const doorAt = (z) => entranceX + ((roomType === 'dupe' ? 0 : exitX) - entranceX) * Math.min(1, Math.max(0, -z / length));
      [...hall.colliders, ...hall.furniture.map(footOf)].forEach((c) => [c.minZ, c.maxZ].forEach((z) => assert.ok(c.maxX < doorAt(z) - 0.45 || c.minX > doorAt(z) + 0.45, `something stands in the way in ${where}`)));
    }
    for (let z = -1; z > -length + 1; z -= 1) {
      const nearest = Math.min(...hall.wardrobes.map((w) => Math.hypot(Math.abs(w.x) - 1.35, w.z - z)));
      assert.ok(nearest < 12, `${nearest.toFixed(1)} m to a wardrobe in ${where}`);
    }
    assert.notEqual(Math.sign(hall.wardrobes[0].x), Math.sign(hall.wardrobes[1].x));
    [...hall.wardrobes, ...hall.dressers].forEach(({ x }) => assert.ok(Math.abs(x) < width / 2));
    assert.ok(hall.hanging.length >= 2 && hall.hanging.every(({ z }) => z < -1 && z > -length + 1), `the lamps of ${where}`);
  }
});

test('a barred door has its lever in every hotel', () => {
  let barred = 0;
  for (const { plan: { gate, length }, roomNum, seed, hall } of hallways(120)) {
    assert.equal(Boolean(hall.lever), gate, `room ${roomNum} of seed ${seed}`);
    if (gate) { barred++; assert.ok(hall.lever.z > -length * 0.7 && hall.lever.z < -2.5); }
  }
  assert.ok(barred > 300);
});

test('nobody looks through arches and screens, but over the furniture', () => {
  const met = new Set();
  for (const { plan: { variation, width, length }, roomType, hall } of hallways(6)) {
    const walls = innerWalls({ roomType, variation, colliders: hall.colliders });
    if (!['arches', 'screens'].includes(variation)) { assert.deepEqual(walls, []); continue; }
    met.add(variation);
    assert.ok(walls.length >= (variation === 'arches' ? 4 : 2), `${walls.length} walls in ${variation}`);
    const eyes = { x: 0, z: -length * 0.55 };
    const behind = walls.map((wall) => ({ x: Math.sign(wall.minX + wall.maxX) * (width / 2 - 1.2), z: (wall.minZ + wall.maxZ) / 2 + (wall.minZ > eyes.z ? 0.9 : -0.9) }));
    assert.ok(behind.some((spot) => !lineClear(walls, eyes, spot)), `they see through the walls of ${variation}`);
    assert.ok(lineClear(walls, eyes, { x: 0, z: -2 }), 'down the middle they see you');
  }
  assert.equal(met.size, 2);
});

test('wardrobes no longer stand in the same bay of every room', () => {
  const places = new Set();
  for (const { hall } of hallways(3)) places.add(hall.wardrobes.map(({ x, z }) => `${Math.sign(x)}${Math.round(z)}`).join());
  assert.ok(places.size >= 20, `${places.size} different places`);
});
