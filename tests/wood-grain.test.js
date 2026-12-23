import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { addGrain, findGrain, hasGrain, setWoodGrain } from '../src/graphics/woodGrain.js';
import { setPlainSurfaces } from '../src/graphics/plainSurfaces.js';

/** Boards that do not share corners, each given by its size in x, y and z (one of them 0). */
function boards(...sizes) {
  const corners = [], index = [];
  sizes.forEach(([x, y, z], i) => {
    const at = i * 10, first = corners.length / 3;
    const [a, b] = x === 0 ? [[0, y, 0], [0, 0, z]] : y === 0 ? [[x, 0, 0], [0, 0, z]] : [[x, 0, 0], [0, y, 0]];
    for (const [s, t] of [[0, 0], [1, 0], [1, 1], [0, 1]]) corners.push(at + a[0] * s + b[0] * t, a[1] * s + b[1] * t, a[2] * s + b[2] * t);
    index.push(first, first + 1, first + 2, first, first + 2, first + 3);
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(corners, 3));
  geometry.setIndex(index);
  return geometry;
}

test('the grain runs along the longest side of every board', () => {
  const { grainBoard } = findGrain(boards([2, 0.1, 0], [0.1, 3, 0], [0.2, 0, 4], [0, 1, 1])).attributes;
  assert.deepEqual([0, 4, 8, 12].map((i) => grainBoard.getX(i)), [0, 1, 2, 1], 'across, upwards, into the depth; a square board stands');
  for (let board = 0; board < 4; board++) for (let i = 1; i < 4; i++) assert.equal(grainBoard.getX(board * 4 + i), grainBoard.getX(board * 4), 'one direction for the whole board');
});

test('small parts such as books and knobs stay smooth, measured in metres', () => {
  const { grainBoard } = findGrain(boards([2, 0.1, 0], [0.3, 0.2, 0])).attributes;
  assert.deepEqual([0, 4].map((i) => grainBoard.getY(i)), [1, 0], 'a board has a grain, a book does not');
  assert.equal(findGrain(boards([0.3, 0.2, 0]), 2).attributes.grainBoard.getY(0), 1, 'twice the size in the room');
});

test('a geometry is measured once, and works without an index', () => {
  const geometry = boards([2, 0.1, 0]).toNonIndexed();
  const { grainBoard } = findGrain(geometry).attributes;
  assert.equal(grainBoard.count, geometry.attributes.position.count);
  assert.equal(findGrain(geometry).attributes.grainBoard, grainBoard);
});

test('only wood gets a grain, and none on simple surfaces or where it is switched off', () => {
  assert.deepEqual(['wood', 'darkwood', 'walnut', 'brass', 'glow-lamp', 'cloth'].map((name) => hasGrain({ name })), [true, true, true, false, false, false]);
  const material = new THREE.MeshStandardMaterial();
  addGrain(material);
  const source = () => ({ uniforms: {}, vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader });
  const full = source();
  material.onBeforeCompile(full);
  assert.ok(full.uniforms.grainPicture.value.isTexture);
  assert.match(full.vertexShader, /vGrainBoard = grainBoard/);
  assert.match(full.fragmentShader, /texture2D\( grainPicture/);
  const key = material.customProgramCacheKey();
  setPlainSurfaces(true);
  try {
    const plain = source();
    material.onBeforeCompile(plain);
    assert.doesNotMatch(plain.fragmentShader, /grainPicture/);
    assert.notEqual(material.customProgramCacheKey(), key, 'both kinds of shader have a name of their own');
  } finally { setPlainSurfaces(false); }
  setWoodGrain(false);
  try {
    const off = source();
    material.onBeforeCompile(off);
    assert.doesNotMatch(off.fragmentShader, /grainPicture/);
    assert.notEqual(material.customProgramCacheKey(), key);
  } finally { setWoodGrain(true); }
});
