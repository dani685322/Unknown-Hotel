// The open rooms behind you are drawn only where the doorways show them, and nothing that can be seen is left out.
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { DOORWAY, DoorwayCull } from '../src/graphics/doorwayCull.js';

const material = new THREE.MeshBasicMaterial();
const box = (name, x, y, z, wide = 0.6, deep = 0.6) => {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(wide, 1, deep), material);
  mesh.position.set(x, y, z);
  mesh.name = name;
  return mesh;
};
const LENGTH = 20;

/** Three rooms in a row along -z, 12 wide, their doors in the middle. Each gets things placed in the room's own measure. */
function hotel(things = [[], [], []], more = {}) {
  const scene = new THREE.Scene();
  const rooms = things.map((list, roomNum) => {
    const group = new THREE.Group();
    group.position.z = -roomNum * LENGTH;
    if (list.length) group.add(...list);
    scene.add(group);
    return { roomNum, origin: new THREE.Vector3(0, 0, -roomNum * LENGTH), width: 12, length: LENGTH, height: 5, group, ...more[roomNum] };
  });
  scene.updateMatrixWorld(true);
  return { scene, rooms, plan: rooms.map(({ origin }) => ({ entranceX: 0, originZ: origin.z })) };
}
/** A player at (x, z of the last room plus `into`) looking back through its entrance. */
function eye(rooms, x = 0, into = -4, yaw = Math.PI) {
  const camera = new THREE.PerspectiveCamera(72, 1.8, 0.08, 95);
  camera.position.set(x, 1.7, rooms[rooms.length - 1].origin.z + into);
  camera.rotation.y = yaw;
  camera.updateMatrixWorld(true);
  return camera;
}

test('looking back, what a doorway shows stays and what the wall beside it hides is left out, until restored', () => {
  const beside = box('beside', 5, 1, -15);
  const through = box('through', 0, 1, -10);
  const further = box('further', 0.4, 1, -12); // two doorways away
  const aside = box('aside', 3, 1, -12);
  const { rooms, plan } = hotel([[further, aside], [through, beside], []]);
  const cull = new DoorwayCull();
  cull.conceal(eye(rooms), rooms, plan);
  assert.deepEqual([through.visible, beside.visible], [true, false], 'one doorway');
  assert.deepEqual([further.visible, aside.visible], [true, false], 'two doorways, one behind the other');
  cull.restore();
  assert.ok([through, beside, further, aside].every((mesh) => mesh.visible));
});

test('something that reaches the wall on your side is never hidden, and neither are walls or a torch in the next room', () => {
  const handle = box('handle', 5, 1, -20 + 0.29, 0.1, 0.6); // pokes 1 cm through the far wall of room 1 into room 2
  const flat = box('flat', 5, 0, -20 + 0.3, 0.4, 0.6); // ends exactly in that wall
  const wall = box('wall', 5, 1, -15);
  wall.userData.shell = true;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial());
  sprite.position.set(5, 3, -18);
  const points = new THREE.Points(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(5, 1, -10)]), new THREE.PointsMaterial());
  const moved = box('moved', 5, 1, -10);
  moved.geometry.attributes.position.needsUpdate = true; // a shape that is worked on while the game runs
  const { rooms, plan } = hotel([[], [handle, flat, wall, sprite, points, moved], []]);
  const cull = new DoorwayCull();
  cull.conceal(eye(rooms), rooms, plan);
  assert.deepEqual([handle.visible, flat.visible, wall.visible, points.visible, moved.visible], [true, true, true, true, true]);
  assert.equal(sprite.visible, false, 'a glow behind the wall is left out');
});

test('many copies of a piece stay if any one of them can be seen', () => {
  const copies = (spots) => {
    const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(0.5, 1, 0.5), material, spots.length);
    const at = new THREE.Matrix4();
    spots.forEach(([x, z], i) => mesh.setMatrixAt(i, at.makeTranslation(x, 1, z)));
    return mesh;
  };
  const some = copies([[5, -15], [0, -10]]);
  const none = copies([[5, -15], [-5, -16]]);
  const { rooms, plan } = hotel([[], [some, none], []]);
  const cull = new DoorwayCull();
  cull.conceal(eye(rooms), rooms, plan);
  assert.deepEqual([some.visible, none.visible], [true, false]);
});

test('in the doorway itself, outside every room, or where water lets one see under the wall, everything is drawn', () => {
  const beside = box('beside', 5, 1, -15);
  const { rooms, plan } = hotel([[beside], []]);
  const cull = new DoorwayCull();
  const near = eye(rooms, DOORWAY.half - 0.5, -0.1);
  cull.conceal(near, rooms, plan);
  assert.equal(beside.visible, true, 'the lens may cut the wall there');
  cull.conceal(eye(rooms, 9), rooms, plan);
  assert.equal(beside.visible, true, 'outside the rooms');

  const under = hotel([[box('low', 5, -1, -15)], []], { 0: { sunk: true }, 1: { sunk: true } });
  cull.conceal(eye(under.rooms), under.rooms, under.plan);
  assert.equal(under.rooms[0].group.children[0].visible, true);
});

test('walking back, the rooms ahead are judged through their doorways too', () => {
  const beside = box('beside', 5, 1, -5);
  const through = box('through', 0, 1, -5);
  const { rooms, plan } = hotel([[], [beside, through]]);
  const cull = new DoorwayCull();
  const camera = eye(rooms, 0, 0, 0);
  camera.position.z = -16; // in room 0, 4 m before its far door, looking ahead
  camera.updateMatrixWorld(true);
  cull.conceal(camera, rooms, plan);
  assert.deepEqual([beside.visible, through.visible], [false, true]);
});
