import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { FLOORS, doorName, isOut, lastRoomOf, seedForFloor } from '../src/world/floors.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { chooseEntityEncounter, clockRooms, createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { planHallway, thingInfo } from '../src/world/hallway.js';
import { newWing, wingOf } from '../src/world/wings.js';
import { resolveRoomTarget } from '../src/core/roomTarget.js';

const SEEDS = Array.from({ length: 60 }, (_, n) => seedForFloor(n * 613 + 1, 3));
const planOf = (seed) => Array.from({ length: 37 }, (_, room) => createRoomPlan(room, seed));
const buildings = SEEDS.map((seed) => ({ seed, rooms: planOf(seed), hotel: layOutHotel(seed) }));

test('thirty-six doors between the Back Hall and the Time Office, and nothing from upstairs', () => {
  for (const { seed, rooms, hotel } of buildings) {
    assert.equal(hotel.length, 37);
    assert.deepEqual([rooms[0].roomType, rooms[36].roomType], ['backhall', 'timeoffice']);
    assert.ok(hotel[36].sealed);
    for (const { roomNum, roomType, variation, secret, gate } of rooms.slice(1, 36)) {
      assert.ok(['standard', 'dark', 'locked', 'kitchen', 'laundry'].includes(roomType), `${roomType} behind Door ${roomNum} of ${seed}`);
      if (!['kitchen', 'laundry'].includes(roomType)) assert.ok(FLOORS[3].shapes.includes(variation));
      assert.ok(!secret && !gate);
    }
    for (const kind of ['kitchen', 'laundry']) assert.ok(rooms.filter(({ roomType }) => roomType === kind).length <= 1);
    const long = -hotel[36].endZ;
    assert.ok(long > 640 && long < 900, `${long} m long`);
  }
  const mean = buildings.reduce((sum, { hotel }) => sum - hotel[36].endZ, 0) / buildings.length;
  assert.ok(mean > 720 && mean < 820, `${mean} m on average`);
  const locked = buildings.reduce((sum, { rooms }) => sum + rooms.filter(({ roomType }) => roomType === 'locked').length, 0) / buildings.length;
  assert.ok(locked > 1.5 && locked < 5.5, `${locked} locked doors`);
});

test('a clock to wind in every block of four doors, always in a hall', () => {
  for (const { seed, rooms } of buildings) {
    const clocks = [...clockRooms(seed)].sort((a, b) => a - b);
    assert.equal(clocks.length, 8);
    clocks.forEach((room, i) => { assert.equal(Math.floor((room - 3) / 4), i); assert.ok(!['kitchen', 'laundry'].includes(rooms[room].roomType)); });
    assert.deepEqual(rooms.filter(({ clock }) => clock).map(({ roomNum }) => roomNum), clocks);
  }
  assert.equal(clockRooms(77).size, 0, 'no clocks in the hotel');
  assert.equal(createRoomPlan(5, 77).clock, false);
});

test('every hall can be crossed, and its clock, wardrobes and dressers can be reached', () => {
  const kits = { service: 'service', backstairs: 'backstairs' };
  const pieces = Object.fromEntries(Object.keys(kits).map((kit) => {
    const bytes = fs.readFileSync(new URL(`../src/assets/rooms/${kit}.glb`, import.meta.url));
    return [kit, new Set(JSON.parse(bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12))).nodes.map(({ name }) => name))];
  }));
  const seen = new Set();
  for (const { seed, rooms } of buildings) for (const plan of rooms.slice(1, 36)) {
    if (['kitchen', 'laundry'].includes(plan.roomType)) continue;
    const hall = planHallway({ ...plan, seed });
    const { width, length } = plan;
    const where = `Door ${plan.roomNum} (${plan.variation}) of ${seed}`;
    hall.placements.forEach(({ piece, file }) => { seen.add(piece); if (kits[file]) assert.ok(pieces[file].has(piece), `${piece} is in ${file}.glb`); });
    assert.ok(!hall.placements.some(({ piece }) => piece === 'timeclock'), 'nothing else looks like a clock');
    assert.equal(Boolean(hall.clock), plan.clock, where);
    if (plan.variation === 'landing') assert.equal(hall.placements.filter(({ piece }) => piece === 'flight').length, 1, where);
    if (plan.variation === 'linenway') assert.equal(hall.placements.filter(({ piece }) => piece === 'curtain_strips').length, 2, where);
    // A walk on a grid of 25 cm, for somebody 35 cm wide on each side.
    const solid = [...hall.colliders, ...hall.wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...hall.dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 }))];
    const open = (x, z) => Math.abs(x) <= width / 2 - 0.9 + 1e-6 && z < -0.3 && z > -length + 0.3 && !solid.some((c) => x > c.minX - 0.35 && x < c.maxX + 0.35 && z > c.minZ - 0.35 && z < c.maxZ + 0.35);
    const step = 0.25; const reached = new Set(); const queue = [[0, -2]];
    while (queue.length) {
      const [i, j] = queue.pop(); const key = `${i},${j}`;
      if (reached.has(key) || !open(i * step, j * step)) continue;
      reached.add(key); queue.push([i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]);
    }
    const near = (x, z, reach) => [...reached].some((key) => { const [i, j] = key.split(',').map(Number); return Math.hypot(i * step - x, j * step - z) < reach; });
    assert.ok(near(0, -length + 0.8, 0.8), `the way out of ${where}`);
    for (const one of [...hall.wardrobes, ...hall.dressers]) assert.ok(near(one.x, one.z, 1.9), `something to open in ${where}`);
    if (hall.clock) assert.ok(near(hall.clock.x, hall.clock.z, 1.6), `the clock in ${where}`);
  }
  for (const piece of ['flight', 'boot_rack', 'livery_rack', 'ironing']) assert.ok(seen.has(piece) && thingInfo(piece), piece);
});

test('about two visitors in a run, and only those who belong here', () => {
  let met = 0; let screech = 0;
  for (const { seed, rooms } of buildings) {
    let lastEntityRoom = -10;
    for (const { roomNum, roomType, variation } of rooms.slice(1, 36)) {
      const kind = chooseEntityEncounter({ roomType, variation, roomNum, sessionSeed: seed, lastEntityRoom });
      if (kind === 'screech') { screech++; continue; }
      if (!kind) continue;
      assert.ok(['rush', 'eyes', 'porter'].includes(kind), kind);
      assert.ok(roomNum - Math.max(0, lastEntityRoom) >= 8);
      lastEntityRoom = roomNum; met++;
    }
  }
  assert.ok(met / 60 > 1.2 && met / 60 < 3.4, `${met / 60} a run`);
  assert.ok(screech / 60 > 0.5 && screech / 60 < 2.6, `${screech / 60} in the dark`);
});

test('names, stretches and tp', () => {
  const seed = seedForFloor(5, 3);
  assert.deepEqual([doorName(0, seed), doorName(7, seed), doorName(36, seed), doorName(37, seed)], ['S00', 'S07', 'S36', 'OUT']);
  assert.deepEqual([lastRoomOf(seed), isOut(36, seed), isOut(37, seed)], [36, false, true]);
  assert.deepEqual([wingOf(3, seed), wingOf(12, seed), wingOf(35, seed)], ['emerald', 'amber', 'midnight']);
  assert.deepEqual([newWing(0, seed), newWing(12, seed), newWing(13, seed), newWing(24, seed)], [null, 'The Linen Stair', null, 'The Coal Stair']);
  const planAt = (room) => createRoomPlan(room, seed);
  const tp = (text) => resolveRoomTarget(text, { current: 10, planAt, floor: 3 });
  assert.deepEqual(['S07', '7', 'exit', 'start', 'timeoffice', '37', 'library'].map(tp), [7, 7, 36, 0, 36, -1, -1]);
  assert.equal(createRoomPlan(tp('landing'), seed).variation, 'landing');
});
