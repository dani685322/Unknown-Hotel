import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import { gathered } from '../src/props/hotelModels.js';
import { FURNITURE, ROOM_FURNITURE, footOf, furnished } from '../src/world/furnishings.js';
import { planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../src/world/floors.js';
import { createWalkGrid, findPath, lineClear } from '../src/entities/pathing.js';
import { DINNER, createErrandRoom } from '../src/core/errandRooms.js';

const read = (name) => fs.readFileSync(new URL(`../src/assets/rooms/${name}`, import.meta.url));
const layout = (room) => JSON.parse(read(`${room}-layout.json`).toString('utf8'));
const boxOf = (x, z, along, deep) => ({ minX: x - along, maxX: x + along, minZ: z - deep, maxZ: z + deep });
/** A wardrobe or dresser as the game blocks the way with it: turned against a side wall or not. */
const sideways = (rotY) => Math.abs(Math.sin(rotY)) > 0.5;
const wardrobeBox = ({ x, z, rotY }) => boxOf(x, z, sideways(rotY) ? 0.72 : 1.02, sideways(rotY) ? 1.02 : 0.72);
const dresserBox = ({ x, z, rotY }) => boxOf(x, z, sideways(rotY) ? 0.6 : 1.16, sideways(rotY) ? 1.16 : 0.6);
const overlaps = (a, b) => a.maxX - 0.02 > b.minX && a.minX + 0.02 < b.maxX && a.maxZ - 0.02 > b.minZ && a.minZ + 0.02 < b.maxZ;
const at = (spot) => `${spot.piece} at ${spot.x}, ${spot.z}`;
/** The floor in front of a wardrobe, a dresser, a lever or a niche. */
const before = ({ x, z, rotY }, far) => ({ x: x + Math.sin(rotY) * far, z: z + Math.cos(rotY) * far });

test('the eight newer pieces are as big as furnishings.js says, and are loaded with the hotel', () => {
  const data = read('furniture-more.glb');
  const gltf = JSON.parse(data.subarray(20, 20 + data.readUInt32LE(12)).toString());
  const bounds = {};
  for (const root of gltf.scenes[0].nodes) {
    const low = [Infinity, Infinity, Infinity];
    const high = [-Infinity, -Infinity, -Infinity];
    const walk = (index, above) => {
      const node = gltf.nodes[index];
      assert.ok(!node.rotation && !node.scale, `${node.name} is only moved, never turned`);
      const here = above.map((value, i) => value + (node.translation?.[i] ?? 0));
      if (node.mesh !== undefined) for (const part of gltf.meshes[node.mesh].primitives) {
        const { min, max } = gltf.accessors[part.attributes.POSITION];
        [0, 1, 2].forEach((axis) => { low[axis] = Math.min(low[axis], here[axis] + min[axis]); high[axis] = Math.max(high[axis], here[axis] + max[axis]); });
      }
      (node.children ?? []).forEach((child) => walk(child, here));
    };
    walk(root, [0, 0, 0]);
    bounds[gltf.nodes[root].name] = { low, high };
  }
  assert.deepEqual(Object.keys(bounds).sort(), Object.keys(FURNITURE).sort());
  for (const [piece, { foot: [minX, maxX, minZ, maxZ], high }] of Object.entries(FURNITURE)) {
    const real = bounds[piece];
    const off = Math.max(Math.abs(real.low[0] - minX), Math.abs(real.high[0] - maxX), Math.abs(real.low[2] - minZ), Math.abs(real.high[2] - maxZ), Math.abs(real.high[1] - high));
    assert.ok(off <= 0.035, `${piece} is ${real.low.map((v) => v.toFixed(2))} to ${real.high.map((v) => v.toFixed(2))}`);
    assert.ok(Math.abs(real.low[1]) < 0.02, `${piece} stands on the floor`);
  }
  assert.match(fs.readFileSync(new URL('../src/props/hotelModels.js', import.meta.url), 'utf8'), /more: new URL\('\.\.\/assets\/rooms\/furniture-more\.glb'/);
});

test('the gramophone\'s record turns without a shadow, so a standing shadow lamp is not drawn anew for it', () => {
  const material = new THREE.MeshStandardMaterial();
  const mesh = (name, x) => {
    const made = Object.assign(new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.2, 0.2), material), { name, castShadow: true });
    made.position.set(x, 0.5, 0);
    return made;
  };
  const piece = Object.assign(new THREE.Group(), { name: 'gramophone' });
  const disc = Object.assign(new THREE.Group(), { name: 'gramophoneDisc' });
  disc.add(mesh('gramophoneDisc_mesh', 0));
  piece.add(mesh('cabinet', -0.2), mesh('horn', 0.2), disc);
  gathered(piece);
  const casters = [];
  piece.traverse((part) => { if (part.isMesh && part.castShadow) casters.push(part); });
  assert.equal(casters.length, 1, 'what stands still is one mesh that casts');
  assert.ok(!casters.some((part) => part.parent === disc), 'the record casts none');
  assert.equal(disc.children.length, 1, 'and stays on its own, to turn');
});

test('a turned piece blocks what it covers', () => {
  const [a, b] = [footOf({ piece: 'cardtable', x: 0, z: 0, rotY: 0 }), footOf({ piece: 'cardtable', x: 0, z: 0, rotY: Math.PI / 2 })];
  assert.ok(Math.abs((a.maxZ - a.minZ) - (b.maxX - b.minX)) < 0.01 && Math.abs((a.maxX - a.minX) - (b.maxZ - b.minZ)) < 0.01);
  const mirror = footOf({ piece: 'foldingmirror', x: 12, z: -3, rotY: -Math.PI / 2 }); // its back to the right wall
  assert.ok(mirror.maxX < 12.1 && mirror.minX < 11.8 && mirror.maxZ - mirror.minZ > 1.4);
});

const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];
function* halls(floor, seeds) {
  for (let n = 1; n <= seeds; n++) {
    const seed = seedForFloor(n * 97, floor);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      if (!ORDINARY.includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed);
      const exits = roomType === 'dupe' ? [-2.4, 2.4] : [exitX];
      yield { seed, roomNum, roomType, plan, entranceX, exits, hall: planHallway({ ...plan, seed, entranceX, exitDoors: exits }) };
    }
  }
}

test('in the halls of the hotel it stands against a wall, never in the way, and everything can still be reached', () => {
  const seen = new Map();
  let halls101 = 0;
  for (const { seed, roomNum, roomType, plan, entranceX, exits, hall } of halls(1, 25)) {
    halls101 += 1;
    if (!hall.furniture.length) continue;
    const { width, length } = plan;
    const where = `room ${roomNum} (${plan.variation}, seed ${seed})`;
    const boxes = hall.furniture.map(footOf);
    const solid = [...hall.colliders, ...hall.wardrobes.map(wardrobeBox), ...hall.dressers.map(dresserBox)];
    hall.furniture.forEach((spot, i) => {
      const box = boxes[i];
      seen.set(spot.piece, (seen.get(spot.piece) ?? 0) + 1);
      assert.ok(box.minX >= -width / 2 && box.maxX <= width / 2 && box.minZ >= -length && box.maxZ <= 0, `${at(spot)} is outside ${where}`);
      assert.ok(Math.min(width / 2 - box.maxX, box.minX + width / 2) < 0.35 || Math.min(-box.maxZ, box.minZ + length) < 0.35, `${at(spot)} stands free in ${where}`);
      assert.ok(![...solid, ...boxes.filter((_, j) => j !== i)].some((other) => overlaps(box, other)), `${at(spot)} is inside something in ${where}`);
      for (const [x, z] of [[entranceX, -1.2], ...exits.map((exit) => [exit, -length + 1.2])]) assert.ok(Math.hypot(Math.max(box.minX - x, x - box.maxX, 0), Math.max(box.minZ - z, z - box.maxZ, 0)) > 0.9, `${at(spot)} stands by a door of ${where}`);
      for (const tall of [...hall.wardrobes, ...hall.dressers]) {
        const step = before(tall, 1.3);
        assert.ok(!(step.x > box.minX - 0.3 && step.x < box.maxX + 0.3 && step.z > box.minZ - 0.3 && step.z < box.maxZ + 0.3), `${at(spot)} stands before a wardrobe or a dresser in ${where}`);
      }
    });
    assert.equal(new Set(hall.furniture.map(({ piece }) => piece)).size, hall.furniture.length, `twice the same in ${where}`);
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: [...solid, ...boxes] }, 0.4);
    const reaches = (to, slack, what) => { const end = findPath(grid, { x: entranceX, z: -1.2 }, to).at(-1); assert.ok(Math.hypot(end.x - to.x, end.z - to.z) <= slack, `${what} in ${where}`); };
    exits.forEach((x) => reaches({ x, z: -length + 1.1 }, 0.6, 'an exit'));
    [hall.lever, hall.niche].forEach((spot) => { if (spot) reaches({ x: spot.x - Math.sign(spot.x) * 1.1, z: spot.z }, 0.8, 'a lever or a niche'); });
    [...hall.wardrobes, ...hall.dressers].forEach(({ x, z }) => reaches({ x: x - Math.sign(x) * 1.35, z }, 0.7, 'a wardrobe or dresser'));
    assert.ok(['standard', 'locked', 'dark', 'dupe'].includes(roomType));
  }
  assert.deepEqual([...seen.keys()].sort(), Object.keys(FURNITURE).sort(), 'each piece stands somewhere');
  const all = [...seen.values()].reduce((sum, n) => sum + n, 0);
  assert.ok(all / halls101 > 0.3 && all / halls101 < 1.2, `${all} pieces in ${halls101} halls`);
});

test('nothing new stands in the Cellars or on the Back Stairs', () => {
  for (const floor of [2, 3]) for (const { hall } of halls(floor, 6)) assert.deepEqual(hall.furniture, []);
});

/** The big rooms that are furnished: what the game blocks in them, without and with the new pieces. */
const ROOMS = Object.keys(ROOM_FURNITURE).map((room) => {
  const plan = layout(room);
  const full = furnished(plan, room);
  const solid = [...plan.colliders, ...plan.wardrobes.map(wardrobeBox), ...plan.dressers.map(dresserBox)];
  return { room, plan, full, solid };
});

test('in the big rooms it stands clear of everything, and in the Long Corridor only on the ledge where nobody walks', () => {
  for (const { room, plan, full, solid } of ROOMS) {
    const boxes = ROOM_FURNITURE[room].map(footOf);
    assert.equal(full.colliders.length, plan.colliders.length + boxes.length, room);
    assert.deepEqual(full.furniture, ROOM_FURNITURE[room]);
    assert.equal(new Set(full.furniture.map(({ piece }) => piece)).size, full.furniture.length, `no piece twice in the ${room}`);
    ROOM_FURNITURE[room].forEach((spot, i) => {
      const box = boxes[i];
      const where = `${at(spot)} in the ${room}`;
      assert.ok(box.minX >= -plan.size.width / 2 && box.maxX <= plan.size.width / 2 && box.minZ >= -plan.size.length && box.maxZ <= 0, where);
      assert.ok(!boxes.some((other, j) => j !== i && overlaps(box, other)), `${where} is inside another`);
      if (room === 'longhall') { assert.ok(Math.min(Math.abs(box.minX), Math.abs(box.maxX)) >= 2.6, `${where} is in the walkway`); return; }
      assert.ok(!solid.some((other) => overlaps(box, other)), `${where} is inside something`);
      for (const tall of [...plan.wardrobes, ...plan.dressers]) {
        const step = before(tall, 1.3);
        assert.ok(!(step.x > box.minX - 0.4 && step.x < box.maxX + 0.4 && step.z > box.minZ - 0.4 && step.z < box.maxZ + 0.4), `${where} stands before a wardrobe or a dresser`);
      }
    });
    assert.ok(!full.colliders.some((c) => c.maxX > -1.1 && c.minX < 1.1 && c.maxZ > -3), `nothing stands in the entrance of the ${room}`);
  }
});

test('everything in the furnished rooms can still be reached', () => {
  for (const { room, plan, solid } of ROOMS) {
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...plan.size, colliders: [...solid, ...ROOM_FURNITURE[room].map(footOf)] }, 0.4);
    const without = createWalkGrid({ origin: { x: 0, z: 0 }, ...plan.size, colliders: solid }, 0.4);
    const far = (from, to) => { const end = findPath(from, { x: 0, z: -2 }, to).at(-1); return Math.hypot(end.x - to.x, end.z - to.z); };
    const reaches = (to, what) => assert.ok(far(grid, to) <= far(without, to) + 0.05, `${what} of the ${room} at ${to.x}, ${to.z}`);
    reaches({ x: 0, z: -plan.size.length + 1.6 }, 'the way out');
    plan.wardrobes.forEach((one) => reaches(before(one, 1.4), 'a wardrobe'));
    plan.dressers.forEach((one) => reaches(before(one, 1.3), 'a dresser'));
    (plan.bookSpots ?? []).concat(plan.gapSpots ?? []).forEach((one) => reaches({ x: one.faceX, z: one.faceZ }, 'a book'));
    if (plan.keeper) reaches({ x: plan.bell.x - 1, z: plan.bell.z }, 'the counter');
    (plan.wares ?? []).forEach((ware) => reaches({ x: ware.x - 1, z: ware.z }, 'a thing on the counter'));
    if (plan.timeclock) reaches({ x: plan.timeclock.x, z: plan.timeclock.z + 1.2 }, 'the time clock');
  }
});

test('the errands of the library and the dining hall are laid as before, and the Butler walks his round', () => {
  for (const [kind, room] of [['library', 'library'], ['dinner', 'dining']]) {
    const plan = layout(room);
    const full = furnished(plan, room);
    for (let seed = 1; seed <= 40; seed++) {
      const [was, now] = [createErrandRoom(kind, seed * 77, plan).layout, createErrandRoom(kind, seed * 77, full).layout];
      assert.deepEqual([now.things, now.places, now.chairs], [was.things, was.places, was.chairs], `${kind} ${seed}`);
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...plan.size, colliders: now.ground.colliders }, 0.4);
      for (const { stand } of [...now.things, ...now.places, ...(now.chairs ?? [])]) {
        const end = findPath(grid, { x: 0, z: -1.5 }, stand).at(-1);
        assert.ok(Math.hypot(end.x - stand.x, end.z - stand.z) < 0.05, `${kind} ${seed}: nobody gets to ${stand.x}, ${stand.z}`);
      }
    }
    const round = kind === 'dinner' ? DINNER.round : plan.patrol;
    if (!round) continue;
    const pieces = ROOM_FURNITURE[room].map(footOf);
    round.forEach((from, i) => assert.ok(lineClear(pieces, from, round[(i + 1) % round.length], 0.8), `his round in the ${room} goes past a piece between ${from.x},${from.z} and the next`));
  }
});
