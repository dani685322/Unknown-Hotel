import fs from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';
import { createWalkGrid, defaultPatrol, findPath, lineClear, walkPath } from '../src/entities/pathing.js';

const box = (x, z, hx, hz) => ({ minX: x - hx, maxX: x + hx, minZ: z - hz, maxZ: z + hz });
const inside = (colliders, { x, z }) => colliders.some((b) => x > b.minX && x < b.maxX && z > b.minZ && z < b.maxZ);

// About the size of the big library: 34 x 46 m with 60 shelves in rows.
const colliders = [];
for (let row = 0; row < 10; row++) for (let col = 0; col < 6; col++) colliders.push(box(-13 + col * 5.2, -5 - row * 4, 1.6, 0.6));
const library = { origin: { x: 0, z: 0 }, width: 34, length: 46, colliders };

test('a line of reach stops at a shelf', () => {
  assert.equal(lineClear([box(0, 0, 1, 1)], { x: -3, z: 0 }, { x: 3, z: 0 }), false);
  assert.equal(lineClear([box(0, 0, 1, 1)], { x: -3, z: 2 }, { x: 3, z: 2 }), true);
  assert.equal(lineClear([box(0, 0, 1, 1)], { x: -3, z: 1.3 }, { x: 3, z: 1.3 }, 0.6), false);
  assert.equal(lineClear([], { x: 0, z: 0 }, { x: 1, z: 1 }), true);
});

test('walking through a big library never touches a shelf and always arrives', () => {
  const grid = createWalkGrid(library);
  const at = { x: 0, z: -2 };
  for (const goal of [{ x: 14, z: -43 }, { x: -13, z: -22.9 }, { x: 15, z: -9 }, { x: -13, z: -41 }, { x: 0, z: -2 }]) {
    const path = findPath(grid, at, goal);
    let steps = 0;
    while (!walkPath(at, path, 0.1)) {
      assert.ok(!inside(colliders, at), `inside a shelf at ${at.x}, ${at.z}`);
      assert.ok(++steps < 2000, 'it must arrive');
    }
    assert.ok(Math.hypot(at.x - goal.x, at.z - goal.z) < 1.8, 'as near to the goal as there is room to stand');
  }
});

test('a goal that is walled in is approached, not reached through the wall', () => {
  const walls = [box(0, -10, 3, 0.2), box(0, -16, 3, 0.2), box(-3, -13, 0.2, 3.2), box(3, -13, 0.2, 3.2)];
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width: 20, length: 30, colliders: walls });
  const path = findPath(grid, { x: 0, z: -2 }, { x: 0, z: -13 });
  assert.ok(path.length);
  assert.ok(path.every((point) => point.z > -9.5 || point.z < -16.5 || Math.abs(point.x) > 3.5));
});

test('planning in the big library is quick', () => {
  const grid = createWalkGrid(library);
  const start = performance.now();
  for (let i = 0; i < 20; i++) findPath(grid, { x: -15, z: -2 }, { x: 15, z: -44 });
  assert.ok((performance.now() - start) / 20 < 60);
});

test('every room has a round to walk', () => {
  for (const { x, z } of defaultPatrol({ width: 10, length: 22 })) assert.ok(Math.abs(x) < 5 && z < 0 && z > -22);
});

test('looking only round the furniture finds exactly the same free places as looking everywhere', () => {
  const CELL = 0.4;
  const rooms = new URL('../src/assets/rooms/', import.meta.url);
  for (const file of fs.readdirSync(rooms).filter((name) => name.endsWith('-layout.json'))) {
    const { size, colliders } = JSON.parse(fs.readFileSync(new URL(file, rooms), 'utf8'));
    for (const clearance of [0.4, 0.6, 0.95]) {
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...size, colliders }, clearance);
      grid.open.forEach((free, cell) => {
        const x = grid.minX + (cell % grid.cols) * CELL;
        const z = grid.minZ + Math.floor(cell / grid.cols) * CELL;
        const blocked = colliders.some((box) => Math.hypot(x - Math.max(box.minX, Math.min(x, box.maxX)), z - Math.max(box.minZ, Math.min(z, box.maxZ))) < clearance);
        if (Boolean(free) === blocked) assert.fail(`${file}, ${clearance} m: cell at ${x.toFixed(1)}, ${z.toFixed(1)}`);
      });
    }
  }
});
