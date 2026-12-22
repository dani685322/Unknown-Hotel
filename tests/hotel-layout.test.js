import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { LAST_ROOM, keepInside, layOutHotel, roomAt, throughDoor } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { createWalkGrid, findPath, lineClear } from '../src/entities/pathing.js';

const library = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/library-layout.json', import.meta.url), 'utf8'));
const pieceNames = (file) => {
  const bytes = fs.readFileSync(new URL(`../src/assets/rooms/${file}`, import.meta.url));
  return JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString()).nodes.map((node) => node.name);
};

test('the whole hotel stands end to end, with every door where the next room expects it', () => {
  for (let seed = 1; seed <= 300; seed++) {
    const hotel = layOutHotel(seed);
    assert.equal(hotel.length, LAST_ROOM + 1);
    hotel.slice(1).forEach((room, i) => {
      assert.equal(room.originZ, hotel[i].endZ);
      assert.equal(room.entranceX, hotel[i].exitX);
      assert.equal(Math.abs(hotel[i].exitX), hotel[i].roomType === 'dupe' ? 2.4 : 0);
    });
    assert.ok(hotel[LAST_ROOM].endZ > -3000, 'positions sent between players are limited to 3000 m');
    [50, 90, 100].forEach((roomNum) => assert.equal(hotel[roomNum].entranceX, 0, `room ${roomNum} is modelled with its entrance in the middle`));
  }
});

test('players walk through open doors both ways, but never through a wall', () => {
  const rooms = layOutHotel(7).slice(0, 3);
  const wall = rooms[1].originZ;
  const walk = (x, from, step) => { const p = { x, z: from }; for (let i = 0; i < 40; i++) { const before = p.z; p.z += step; keepInside(p, before, rooms); } return p.z; };
  assert.ok(walk(rooms[1].entranceX, wall + 4, -0.2) < wall - 2);
  assert.ok(walk(rooms[1].entranceX, wall - 4, 0.2) > wall + 2);
  assert.ok(walk(rooms[1].entranceX + 3, wall + 4, -0.2) >= wall + 0.9);
  assert.ok(walk(rooms[1].entranceX + 3, wall - 4, 0.2) <= wall - 0.55);
  assert.ok(walk(rooms[1].entranceX + 3, wall + 4, -5) >= wall + 0.9, 'not even at a very high speed');
  const last = { x: 0, z: rooms[2].endZ - 5 };
  keepInside(last, last.z, rooms);
  assert.equal(last.z, rooms[2].endZ + 0.9, 'a shut door stops everyone');
  assert.equal(roomAt(rooms, wall - 1).roomNum, 1);
});

test('the library plan fits its room and everything in it can be reached', () => {
  const plan = createRoomPlan(50, 1);
  assert.deepEqual({ width: plan.width, length: plan.length, height: plan.height }, library.size);
  const names = new Set(pieceNames('library.glb'));
  library.placements.forEach(({ piece }) => assert.ok(names.has(piece), `${piece} is missing from library.glb`));
  assert.ok(library.bookSpots.length >= 9);
  const furniture = [...library.wardrobes.map((w) => ({ ...w, hx: 1.02, hz: 0.72 })), ...library.dressers.map((d) => ({ ...d, hx: 1.16, hz: 0.6 }))].map(({ x, z, rotY, hx, hz }) => {
    const [a, b] = Math.abs(Math.sin(rotY)) > 0.5 ? [hz, hx] : [hx, hz];
    return { minX: x - a, maxX: x + a, minZ: z - b, maxZ: z + b };
  });
  const colliders = [...library.colliders, ...furniture];
  const player = createWalkGrid({ origin: { x: 0, z: 0 }, ...library.size, colliders }, 0.4);
  const reaches = (to, slack, what) => { const end = findPath(player, { x: 0, z: -2.5 }, to).at(-1); assert.ok(Math.hypot(end.x - to.x, end.z - to.z) <= slack, `${what} at ${to.x}, ${to.z}`); };
  library.bookSpots.forEach((spot) => reaches({ x: spot.faceX, z: spot.faceZ }, 0.8, 'a book'));
  library.wardrobes.forEach(({ x, z, rotY }) => reaches({ x: x + Math.sin(rotY) * 1.4, z: z + Math.cos(rotY) * 1.4 }, 0.9, 'a wardrobe'));
  reaches({ x: 0, z: -44.8 }, 0.6, 'the exit');
  library.patrol.forEach((point, i) => assert.ok(lineClear(colliders, point, library.patrol[(i + 1) % library.patrol.length], 0.55), `the Figure's round is blocked after point ${i}`));
});

test('every modelled piece of furniture is in its file', () => {
  const wood = pieceNames('furniture-wood.glb');
  const decor = pieceNames('furniture-decor.glb');
  ['wardrobe', 'dresser', 'topDrawer', 'doorframe', 'doorleaf', 'reception'].forEach((name) => assert.ok(wood.includes(name), name));
  ['chandelier', 'sconce', 'armchair', 'sidetable', 'clock', 'pendulum', 'floorlamp', 'plant', 'vase', 'tablelamp'].forEach((name) => assert.ok(decor.includes(name), name));
});

test('whoever is pushed into the wall beside a door stays there and is not snapped into the doorway', () => {
  const rooms = layOutHotel(4242).slice(8, 11);
  const wall = rooms[1].originZ;
  const corner = -Math.sign(rooms[1].entranceX || 1) * (Math.min(rooms[0].width, rooms[1].width) / 2 - 0.7); // the far one
  const p = { x: corner, z: wall - 0.3 };
  keepInside(p, wall - 0.4, rooms, p.x);
  assert.ok(Math.abs(p.x - corner) < 0.6 && Math.abs(p.x - rooms[1].entranceX) > 1.8, 'still in the corner');
  const inside = { x: rooms[1].entranceX + 1.1, z: wall };
  keepInside(inside, wall + 0.1, rooms, rooms[1].entranceX + 0.6);
  assert.ok(Math.abs(inside.x - rooms[1].entranceX) < 0.73, 'the door frame holds whoever walks through it');
});

test('a door that slams shut brings everybody into the doorway, wherever they stood', () => {
  for (const seed of [1, 77, 4242]) {
    for (const room of layOutHotel(seed).filter(({ sealed }) => sealed)) {
      for (let x = -5.4; x <= 5.4; x += 0.3) {
        const at = throughDoor({ x, z: room.originZ + 4 }, room);
        assert.ok(Math.abs(at.x - room.entranceX) <= 0.6 && at.z < room.originZ, `from ${x.toFixed(1)}`);
      }
      assert.deepEqual(throughDoor({ x: 3, z: room.originZ - 6 }, room), { x: 3, z: room.originZ - 6 }, 'whoever is inside stays where they are');
    }
  }
});
