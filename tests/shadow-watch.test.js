import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { LightPool, RoomLight } from '../src/graphics/LightPool.js';

/** A hanging lamp over a cupboard, a door and a clock. */
function room() {
  const scene = new THREE.Scene();
  const lamp = new RoomLight(0xffffff, 1, 18);
  lamp.wantsShadow = true;
  lamp.position.set(0, 3.8, -8);
  const caster = (x, z, size = 1) => {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(size, size, size));
    mesh.geometry.computeBoundingSphere();
    mesh.castShadow = true;
    mesh.position.set(x, 0, z);
    scene.add(mesh);
    return mesh;
  };
  const cupboard = caster(-3, -6);
  const door = caster(0, -18);
  const pendulum = caster(2, -10, 0.4);
  scene.add(lamp);
  scene.updateMatrixWorld(true);
  const pool = new LightPool(scene, 4);
  const { shadow } = pool.slots[0].light;
  const viewer = new THREE.Vector3(0, 1.7, -2);
  /** One frame; tells whether the shadow map was drawn. */
  const frame = () => {
    scene.updateMatrixWorld(true);
    pool.update(viewer, 1 / 60);
    const drawn = shadow.autoUpdate || shadow.needsUpdate;
    shadow.needsUpdate = false; // three.js does this when it has drawn
    return drawn;
  };
  const drawn = (frames, move) => { let n = 0; for (let i = 0; i < frames; i++) { move?.(i); if (frame()) n++; } return n; };
  return { scene, lamp, cupboard, door, pendulum, caster, pool, frame, drawn };
}

test('a shadow map is drawn when the lamp is lit and then left alone while nothing moves', () => {
  const { frame, drawn } = room();
  assert.ok(frame(), 'at once');
  assert.ok(drawn(600) <= 5, 'only now and then, just in case');
});

test('a door that swings is followed every other frame, and ends up where it stops', () => {
  const { door, drawn, pool } = room();
  drawn(5);
  const swinging = drawn(40, (i) => { door.rotation.y = (i + 1) * 0.05; });
  assert.ok(swinging >= 19 && swinging <= 21, `${swinging} maps in 40 frames`);
  drawn(10);
  assert.equal(pool.watches[0].drift(door), 0, 'the map shows the door where it stopped');
  assert.equal(drawn(60), 0);
});

test('something that only stirs does not cost a map every other frame', () => {
  const { pendulum, drawn } = room();
  drawn(5);
  const count = drawn(160, (i) => { pendulum.rotation.z = Math.sin(i / 20) * 0.08; });
  assert.ok(count >= 10 && count <= 40, `${count} maps in 160 frames`);
});

test('a thing that appears, hides or comes into reach is drawn at the next chance', () => {
  const { caster, cupboard, drawn } = room();
  drawn(5);
  cupboard.visible = false;
  assert.ok(drawn(2) === 1, 'gone');
  const thing = caster(1, -5);
  assert.ok(drawn(2) === 1, 'new');
  thing.position.set(0, 0, -200);
  drawn(4);
  assert.ok(drawn(40, (i) => { thing.position.x = i; }) === 0, 'what moves far out of the lamp\'s reach is nothing to it');
});

test('nothing is drawn for a dark lamp, and a fresh map as soon as it is lit again', () => {
  const { lamp, door, drawn, frame } = room();
  drawn(5);
  lamp.intensity = 0;
  drawn(30);
  assert.equal(drawn(30, (i) => { door.rotation.y = i * 0.05; }), 0);
  lamp.intensity = 1;
  assert.ok(frame());
});

test('a second light, such as the flashlight, is watched by the same rules', () => {
  const { pool, frame } = room();
  const beam = new THREE.SpotLight(0xffffff, 3, 28);
  beam.castShadow = true;
  pool.watch(beam);
  const drawn = () => { frame(); const was = beam.shadow.needsUpdate; beam.shadow.needsUpdate = false; return was; };
  assert.ok(drawn(), 'at once');
  assert.ok(!drawn() && !drawn() && !drawn(), 'held still');
  let count = 0;
  for (let i = 0; i < 20; i++) { beam.target.position.x = i * 0.1; if (drawn()) count++; }
  assert.equal(count, 10, 'turned');
});
