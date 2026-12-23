// The floor shadows must never lie across a doorway: one box round both posts of a casing did that, as a black band.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { shadeRoom } from '../src/graphics/contactShade.js';

const block = (wide, high, deep, x, y) => {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(wide, high, deep), new THREE.MeshBasicMaterial());
  mesh.position.set(x, y, 0);
  return mesh;
};

test('a door casing gets no floor shadow, a dresser beside the wall keeps its own', () => {
  const casing = new THREE.Group();
  casing.add(block(0.3, 3.4, 0.4, -1.3, 1.7), block(0.3, 3.4, 0.4, 1.3, 1.7), block(2.9, 0.3, 0.4, 0, 3.55));
  casing.position.set(0, 0, -19.86);
  const dresser = new THREE.Group();
  dresser.add(block(2.2, 1, 0.7, 0, 0.5));
  dresser.position.set(-3.4, 0, -8);
  dresser.rotation.y = Math.PI / 2;
  const room = new THREE.Group();
  room.add(casing, dresser);

  shadeRoom(room, { width: 8, length: 20, height: 4.6, walls: false });

  const sheets = room.children.filter((child) => child.geometry?.attributes.aShape);
  assert.equal(sheets.length, 1);
  const { position } = sheets[0].geometry.attributes;
  assert.equal(position.count, 4, 'one shadow only, the dresser\'s');
  for (let i = 0; i < position.count; i++) assert.ok(position.getX(i) < -1.1, 'it stays clear of the way through');
});
