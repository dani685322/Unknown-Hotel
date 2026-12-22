import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';

const layout = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/dawn-layout.json', import.meta.url), 'utf8'));
const source = fs.readFileSync(new URL('../src/dawnMethods.js', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const start = source.indexOf('export function shapeStays');
const shapeStays = new Function(`return ${source.slice(start + 7, source.indexOf('\n}\n', start) + 2)}`)();

test('the way from the front door to the gate is open, on both sides of the middle', () => {
  const { width, length } = layout.size;
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: layout.colliders }, 0.4);
  const end = findPath(grid, { x: 0, z: -1.8 }, { x: 0, z: layout.gate.z + 1.2 }).at(-1);
  assert.ok(Math.hypot(end.x, end.z - (layout.gate.z + 1.2)) < 0.7, JSON.stringify(end));
});

test('the gate, the window and the turret are where the game expects them', () => {
  const bytes = fs.readFileSync(new URL('../src/assets/rooms/dawn.glb', import.meta.url));
  const { nodes, scenes } = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  const names = new Set(scenes[0].nodes.map((index) => nodes[index].name));
  [...layout.placements, ...(layout.moving ?? [])].forEach(({ piece }) => assert.ok(names.has(piece), `${piece} is missing`));
  ['gate_leaf_left', 'gate_leaf_right', 'shape'].forEach((piece) => {
    assert.ok(names.has(piece), piece);
  });
  const { gate, window: friendly, shape } = layout;
  assert.ok(gate.leftX < 0 && gate.rightX > 0 && gate.z < -40);
  assert.ok(friendly.y > 2 && shape.y > friendly.y);
});

test('the shape in the turret stays until somebody has seen it and looks away', () => {
  const state = {};
  for (let i = 0; i < 300; i++) assert.equal(shapeStays(state, 0.3, 0.1), true);
  for (let i = 0; i < 20; i++) assert.equal(shapeStays(state, 0.999, 0.05), true);
  assert.equal(shapeStays(state, 0.95, 0.05), true, 'still in the corner of your eye');
  assert.equal(shapeStays(state, 0.2, 0.05), false);
  assert.equal(shapeStays(state, 0.999, 0.05), false, 'and it does not come back');
});
