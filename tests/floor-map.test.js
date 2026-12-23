// The floor of a big room seen from above: where there is floor, what stands on it, and the shadows that follow from it.
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { cornerShade, createFloorMap, distances, isFloor } from '../src/graphics/floorMap.js';
import { shadeRoom } from '../src/graphics/contactShade.js';

const material = new THREE.MeshBasicMaterial();
/** A flat slab of floor, its top at `y`. */
function slab(wide, deep, x, z, y = 0) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(wide, 0.02, deep), material);
  mesh.position.set(x, y - 0.01, z);
  return mesh;
}
/** A room 8 by 10 with floor on its two sides and water (nothing) down the middle, and a pillar near the left wall. */
function room() {
  const root = new THREE.Group();
  const pillar = new THREE.Mesh(new THREE.BoxGeometry(0.4, 3, 0.4), material);
  pillar.position.set(-2.5, 1.5, -5);
  root.add(slab(3, 10, -2.5, -5), slab(3, 10, 2.5, -5), pillar);
  return root;
}

test('the map knows floor from water and what stands on it', () => {
  const map = createFloorMap(room(), { width: 8, length: 10 });
  assert.equal(isFloor(map, -2, -2), true);
  assert.equal(isFloor(map, 2, -8), true);
  assert.equal(isFloor(map, 0, -5), false, 'the water in the middle');
  assert.equal(isFloor(map, -0.9, -5), false, 'right beside it');
  assert.equal(isFloor(map, 4.6, -5), false, 'outside');
  const far = distances(map.stands, map.cols, map.rows);
  const at = (x, z) => far[Math.floor((z - map.minZ) / 0.1) * map.cols + Math.floor((x - map.minX) / 0.1)];
  assert.ok(at(-2.3, -5) < 0.1 && at(-2.5, -5) < 0.25, 'at the pillar, and under it');
  assert.ok(Math.abs(at(-1.8, -5) - 0.5) < 0.12, `half a metre from the pillar, not ${at(-1.8, -5)}`);
});

test('grout between tiles is floor, a wide gap is not', () => {
  const root = new THREE.Group();
  root.add(slab(2, 2, -1.01, -1), slab(2, 2, 1.01, -1), slab(2, 2, -1.01, -4), slab(2, 2, 1.6, -4));
  const map = createFloorMap(root, { width: 6, length: 6 });
  for (let x = -1.9; x < 1.9; x += 0.05) assert.ok(isFloor(map, x, -1), `a crack at ${x.toFixed(2)}`);
  assert.equal(isFloor(map, 0.3, -4), false);
});

test('corner shade lies only near things and never over the water', () => {
  const map = createFloorMap(room(), { width: 8, length: 10 });
  const { position, near, index } = cornerShade(map, 0.7, 0.028);
  assert.ok(index.length > 0);
  for (let i = 0; i < near.length; i++) {
    const [x, y, z] = position.slice(i * 3, i * 3 + 3);
    assert.equal(y, 0.028);
    assert.ok(Math.abs(x) >= 1 - 1e-6, `a shadow over the water at ${x}, ${z}`);
    assert.ok(Math.hypot(x + 2.5, z + 5) < 1.6, `a shadow far from the pillar at ${x}, ${z}`);
  }
});

test('in a room with water the furniture shadows stop where the floor stops', () => {
  const chest = new THREE.Group();
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.8, 0.8), material);
  body.position.y = 0.4;
  chest.add(body);
  chest.position.set(-1.3, 0, -3); // its shadow would reach over the water
  const group = new THREE.Group();
  group.add(chest);
  const map = createFloorMap(room(), { width: 8, length: 10 });
  shadeRoom(group, { width: 8, length: 10, height: 4, walls: false, map, drop: true });
  const sheets = group.children.filter((child) => child.geometry?.attributes.aShape);
  assert.equal(sheets.length, 1);
  const { position } = sheets[0].geometry.attributes;
  assert.ok(position.count > 0);
  for (let i = 0; i < position.count; i++) assert.ok(position.getX(i) <= -1 + 1e-6, `over the water at ${position.getX(i)}`);
  assert.equal(group.children.filter((child) => child.geometry?.attributes.aNear).length, 1, 'and the corner shade');
});
