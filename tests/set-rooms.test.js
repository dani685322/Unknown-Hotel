import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { lightning, sparking } from '../src/graphics/flashes.js';
import { createRoomPlan, specialRoomsOf } from '../src/world/legacyRoomGeneration.js';
import { SPECIAL_ROOMS, isOnFloor } from '../src/world/specialRooms.js';
import { lastRoomOf, placeOf, sceneOf, seedForFloor } from '../src/world/floors.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';

const asset = (name) => new URL(`../src/assets/rooms/${name}`, import.meta.url);
const contentsOf = (file) => {
  const bytes = fs.readFileSync(asset(file));
  return JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
};

const SEED = 1;
const BELOW = seedForFloor(SEED, 2);
const STAIRS = seedForFloor(SEED, 3);
const special = Object.keys(SPECIAL_ROOMS).map((kind) => { const seed = isOnFloor(kind, 1) ? SEED : BELOW; return [SPECIAL_ROOMS[kind].placed ? placeOf(kind, seed) : [...specialRoomsOf(seed)].find(([, name]) => name === kind)[0], kind, seed]; });

for (const [roomNum, file, seed = SEED] of [[0, 'lobby'], [0, 'lowerlobby', BELOW], [17, 'courtyard'], [50, 'library'], [100, 'exit'], [37, 'railway', BELOW], [77, 'boilerhouse', BELOW], [100, 'winder', BELOW], [0, 'backhall', STAIRS], [36, 'timeoffice', STAIRS], ...special]) {
  const layout = JSON.parse(fs.readFileSync(asset(`${file}-layout.json`), 'utf8'));
  const { nodes, scenes } = contentsOf(`${file}.glb`);

  test(`the ${file} fits its room and all its pieces exist`, () => {
    const plan = createRoomPlan(roomNum, seed);
    assert.deepEqual({ width: plan.width, length: plan.length, height: plan.height }, layout.size);
    const names = new Set(scenes[0].nodes.map((index) => nodes[index].name));
    [...layout.placements, ...(layout.moving ?? [])].filter(({ piece }) => !(file === 'railway' && /^eyes_/.test(piece))).forEach(({ piece }) => assert.ok(names.has(piece), `${piece} is missing from ${file}.glb`)); // setRooms.js leaves those out as well
    const hasPart = (piece, part) => nodes.find(({ name }) => name === piece).children.some((index) => nodes[index].name === part);
    layout.moving?.forEach(({ piece, node, axis }) => {
      assert.ok(hasPart(piece, node), `${piece} has no part called ${node}`);
      assert.ok(['x', 'y', 'z'].includes(axis));
    });
    const { eyes } = layout;
    if (eyes) assert.ok(!layout.colliders.some((c) => c.minX < eyes.x + 0.5 && c.maxX > eyes.x - 0.5 && c.minZ < eyes.z + 0.5 && c.maxZ > eyes.z - 0.5), 'the Eyes hang over the way');
    if (layout.lift) assert.ok(hasPart('lift', 'gate'));
    assert.ok(layout.lights.length > 0 && layout.lights.length <= 8);
  });

  test(`players can reach the way out, the wardrobes and the dressers of the ${file}`, () => {
    const footprint = ({ x, z, rotY }, along, deep) => {
      const [a, b] = Math.abs(Math.sin(rotY)) > 0.5 ? [deep, along] : [along, deep];
      return { minX: x - a, maxX: x + a, minZ: z - b, maxZ: z + b };
    };
    const colliders = [...layout.colliders, ...layout.wardrobes.map((spot) => footprint(spot, 1.02, 0.72)), ...layout.dressers.map((spot) => footprint(spot, 1.16, 0.6))];
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...layout.size, colliders }, 0.4);
    const reaches = (to, slack, what) => {
      const end = findPath(grid, { x: 0, z: -2 }, to).at(-1);
      assert.ok(Math.hypot(end.x - to.x, end.z - to.z) <= slack, `${what} at ${to.x}, ${to.z}`);
    };
    reaches({ x: 0, z: -layout.size.length + 1.6 }, 0.6, 'the way out');
    layout.wardrobes.forEach(({ x, z, rotY }) => reaches({ x: x + Math.sin(rotY) * 1.4, z: z + Math.cos(rotY) * 1.4 }, 0.9, 'a wardrobe'));
    layout.dressers.forEach(({ x, z, rotY }) => reaches({ x: x + Math.sin(rotY) * 1.3, z: z + Math.cos(rotY) * 1.3 }, 0.9, 'a dresser'));
    assert.ok(!layout.colliders.some((c) => c.maxX > -1.1 && c.minX < 1.1 && c.maxZ > -3), 'nothing stands in the entrance');
  });
}

test('the hotel ends in the Power House with its lift, and the Cellars in the Winding House with the coal cage', () => {
  assert.deepEqual([lastRoomOf(SEED), sceneOf('finale', SEED), lastRoomOf(BELOW), sceneOf('finale', BELOW)], [100, 'finale', 100, 'winder']);
  const source = fs.readFileSync(new URL('../src/world/setRooms.js', import.meta.url), 'utf8');
  assert.match(source, /finale: \{ file: 'exit', plan: exit \}/);
  assert.match(fs.readFileSync(new URL('../src/props/hotelModels.js', import.meta.url), 'utf8'), /exit\.glb/, 'the Power House is loaded with the hotel');
  // The switchboard's lobby stays in the project, unused, so that it can come back.
  assert.match(source, /checkout: \{ file: 'lobby', plan: turned\(withDoor\(lobby\)\) \}/);
  for (const file of ['exit', 'winder']) assert.ok(JSON.parse(fs.readFileSync(asset(`${file}-layout.json`), 'utf8')).lift, `${file} has its way out`);
});

/** The most times a light gets clearly brighter within any one second. */
const flashesPerSecond = (level) => {
  const rises = [];
  let low = level(0);
  let climbing = false;
  for (let time = 0; time < 120; time += 1 / 60) {
    const now = level(time);
    if (now > low + 0.1 && !climbing) { rises.push(time); climbing = true; }
    if (now < level(time - 1 / 60)) { low = now; climbing = false; }
    low = Math.min(low, now);
  }
  return Math.max(0, ...rises.map((from) => rises.filter((time) => time >= from && time < from + 1).length));
};

test('lightning is rare and soft, and sparking lamps never flash more than three times in a second', () => {
  assert.equal(flashesPerSecond(lightning), 1);
  for (let seed = 0; seed < 8; seed++) {
    const most = flashesPerSecond((time) => sparking(time, seed));
    assert.ok(most >= 1 && most <= 3, `lamp ${seed} flashes ${most} times`);
  }
});
