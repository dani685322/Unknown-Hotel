import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import {
  FUSES, FUSE_BOX, FUSE_SPOTS, PAPER_SPOTS, POWER_PATROL, RIDE_SECONDS, SYMBOLS, WHEELS,
  chooseFuseSpots, choosePaperSpot, liftRide, makePadlock, padlockNotes, padlockOpens, turnWheel,
} from '../src/core/puzzles.js';
import { createSeededRng } from '../src/world/legacyRoomGeneration.js';
import { createWalkGrid, findPath, lineClear } from '../src/entities/pathing.js';

const layoutOf = (file) => JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${file}-layout.json`, import.meta.url), 'utf8'));
const withFurniture = (layout, extra = []) => {
  const box = ({ x, z, rotY }, along, deep) => { const [a, b] = Math.abs(Math.sin(rotY)) > 0.5 ? [deep, along] : [along, deep]; return { minX: x - a, maxX: x + a, minZ: z - b, maxZ: z + b }; };
  return [...layout.colliders, ...layout.wardrobes.map((w) => box(w, 1.02, 0.72)), ...layout.dressers.map((d) => box(d, 1.16, 0.6)), ...extra];
};

test('the padlock opens with the digits of the books in the order on the paper', () => {
  for (let seed = 1; seed <= 200; seed++) {
    const lock = makePadlock(createSeededRng(seed));
    assert.deepEqual(lock, makePadlock(createSeededRng(seed)), 'every player gets the same lock');
    assert.equal(new Set(lock.books.map(({ symbol }) => symbol)).size, WHEELS, 'no sign twice');
    assert.deepEqual([...lock.order].sort(), [0, 1, 2, 3, 4]);
    const all = new Set([0, 1, 2, 3, 4]);
    assert.ok(padlockOpens(lock, padlockNotes(lock, all, true).map(({ digit }) => digit)));
    lock.books.forEach(({ symbol, digit }) => assert.ok(SYMBOLS[symbol] && digit >= 0 && digit <= 9));
  }
});

test('the notes show only what has been found', () => {
  const lock = makePadlock(createSeededRng(9));
  assert.deepEqual(padlockNotes(lock, new Set(), false), []);
  assert.deepEqual(padlockNotes(lock, new Set([3, 1]), false), [lock.books[1], lock.books[3]]);
  const ordered = padlockNotes(lock, new Set([3]), true);
  assert.equal(ordered.length, WHEELS);
  assert.equal(ordered.filter(({ digit }) => digit !== null).length, 1);
  assert.equal(padlockOpens(lock, ordered.map(({ digit }) => digit)), false);
});

test('the wheels turn both ways and round and round', () => {
  assert.deepEqual(turnWheel([0, 0, 0, 0, 0], 2, 1), [0, 0, 1, 0, 0]);
  assert.deepEqual(turnWheel([0, 0, 0, 0, 0], 0, -1), [9, 0, 0, 0, 0]);
  assert.deepEqual(turnWheel([0, 0, 0, 0, 9], 4, 1), [0, 0, 0, 0, 0]);
});

test('the paper always lies on a table', () => {
  const tables = layoutOf('library').placements.filter(({ piece }) => piece === 'table');
  PAPER_SPOTS.forEach((spot) => assert.ok(tables.some(({ x, z }) => Math.abs(x - spot.x) < 1.2 && Math.abs(z - spot.z) < 0.5), `${spot.x}, ${spot.z}`));
  assert.ok(PAPER_SPOTS.includes(choosePaperSpot(createSeededRng(3))));
  const { bookSpots } = layoutOf('library');
  PAPER_SPOTS.forEach((spot) => assert.ok(!bookSpots.some(({ x, z }) => Math.hypot(x - spot.x, z - spot.z) < 0.5), `a book may lie on the paper at ${spot.x}, ${spot.z}`));
});

test('every fuse can be fetched, and the Figure can walk his round', () => {
  const layout = layoutOf('exit');
  const box = { minX: FUSE_BOX.x - FUSE_BOX.half, maxX: FUSE_BOX.x + FUSE_BOX.half, minZ: FUSE_BOX.z - 0.1, maxZ: FUSE_BOX.z + FUSE_BOX.deep };
  const colliders = withFurniture(layout, [box]);
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...layout.size, colliders }, 0.4);
  const reaches = (to, slack, what) => { const end = findPath(grid, { x: 0, z: -2 }, to).at(-1); assert.ok(Math.hypot(end.x - to.x, end.z - to.z) <= slack, `${what} at ${to.x}, ${to.z}: ${end.x.toFixed(1)}, ${end.z.toFixed(1)}`); };
  FUSE_SPOTS.forEach((spot) => {
    assert.ok(!colliders.some((c) => spot.x > c.minX && spot.x < c.maxX && spot.z > c.minZ && spot.z < c.maxZ), `a fuse inside a machine at ${spot.x}, ${spot.z}`);
    reaches(spot, 0.9, 'a fuse');
  });
  reaches({ x: FUSE_BOX.x, z: FUSE_BOX.z + 1.2 }, 0.6, 'the fuse box');
  POWER_PATROL.forEach((point, i) => assert.ok(lineClear(colliders, point, POWER_PATROL[(i + 1) % POWER_PATROL.length], 0.55), `the round is blocked after point ${i}`));
});

test('five fuses in both halves of the room', () => {
  for (let seed = 1; seed <= 60; seed++) {
    const spots = chooseFuseSpots(createSeededRng(seed));
    assert.equal(new Set(spots).size, FUSES);
    assert.ok(spots.filter(({ x }) => x < 0).length >= 2 && spots.filter(({ x }) => x > 0).length >= 2);
  }
});

test('the lift ride steps in, closes, climbs and ends in white', () => {
  assert.deepEqual(liftRide(0), { inside: 0, turned: 0, gate: 0, height: 0, white: 0, done: false });
  assert.equal(liftRide(1).gate, 1, 'open while you step in');
  assert.equal(liftRide(2.2).gate, 0);
  assert.equal(liftRide(2.2).height, 0, 'it leaves only once the gate is shut');
  let before = 0;
  for (let time = 0; time <= RIDE_SECONDS; time += 0.05) { const { height } = liftRide(time); assert.ok(height >= before && height - before < 0.4); before = height; }
  assert.deepEqual([liftRide(RIDE_SECONDS).white, liftRide(RIDE_SECONDS).done], [1, true]);
});
