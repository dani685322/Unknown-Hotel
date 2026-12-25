import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { ShaderWarmup } from '../src/graphics/ShaderWarmup.js';

// Shared by every set of samples, as the hotel's models are.
const box = new THREE.BoxGeometry(1, 1, 1);
const big = () => new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(250_000), 1)); // 1 MB
const shapes = Array.from({ length: 30 }, () => new THREE.BoxGeometry(1, 1, 1));
const large = Array.from({ length: 6 }, big);
const painted = new THREE.MeshStandardMaterial({ vertexColors: true });
const textured = new THREE.MeshStandardMaterial({ map: new THREE.Texture() });
const flat = new THREE.MeshBasicMaterial();

function samples() {
  const casting = (mesh) => { mesh.castShadow = true; return mesh; };
  const room = new THREE.Group();
  room.add(...shapes.map((shape) => casting(new THREE.Mesh(shape, painted))), new THREE.Object3D());
  room.add(new THREE.InstancedMesh(shapes[0], painted, 1), casting(new THREE.Mesh(shapes[0], textured)));
  const hidden = new THREE.Mesh(box, flat);
  hidden.visible = false;
  return [
    room, hidden, new THREE.Mesh(box, flat), casting(new THREE.Mesh(shapes[0], painted)), // the last two have been seen before
    ...large.map((shape) => new THREE.Mesh(shape, textured)),
    new THREE.Points(box, new THREE.PointsMaterial()), new THREE.Sprite(new THREE.SpriteMaterial()),
  ];
}

/** Runs a whole warm-up and tells what was in view in each frame. */
function warm(warmup, pace) {
  const frames = [];
  for (let i = 0; i < 500 && !warmup.done; i++) {
    warmup.next(pace);
    frames.push(warmup.current ? [...warmup.current.children] : []);
  }
  return frames;
}

const make = (scene) => new ShaderWarmup({ shadowMap: { enabled: true }, info: {} }, scene, new THREE.PerspectiveCamera(), samples);
// The kinds of shader in these samples: painted, painted instanced, textured casting and not, flat, points, sprite.
const shaderOf = (mesh) => [mesh.type, mesh.isInstancedMesh, mesh.material.uuid].join();
const shape = (mesh) => [mesh.type, mesh.geometry.uuid, mesh.material.uuid, mesh.isInstancedMesh].join();

test('every shape in every material is drawn once, however often the samples hold it', () => {
  const scene = new THREE.Scene();
  const warmup = make(scene);
  const drawn = warm(warmup).flat();
  assert.equal(drawn.length, 30 + 1 + 1 + 1 + 6 + 1 + 1, 'thirty shapes, an instanced and a textured one, one flat box, six large ones, points and a sprite');
  assert.equal(new Set(drawn.map(shape)).size, drawn.length);
  assert.ok(drawn.every((mesh) => mesh.visible && !mesh.frustumCulled));
  assert.ok(warmup.done);
  assert.equal(scene.children.length, 0, 'nothing of it stays in the scene');
});

test('a frame builds at most one new shader, and fewer of them while somebody plays or the models load', () => {
  for (const [pace, apart, most] of [['title', 1, 48], ['playing', 3, 12], ['loading', 6, 12]]) {
    const built = new Set();
    let last = -9;
    warm(make(new THREE.Scene()), pace).forEach((frame, at) => {
      const fresh = new Set(frame.map(shaderOf).filter((shader) => !built.has(shader)));
      assert.ok(fresh.size <= 1, `frame ${at} needs ${fresh.size} new shaders`);
      if (fresh.size) { assert.ok(at - last >= apart, `${pace}: frames ${last} and ${at}`); last = at; }
      fresh.forEach((shader) => built.add(shader));
      assert.ok(frame.length <= most);
      assert.ok(frame.filter((mesh) => large.includes(mesh.geometry)).length <= 2, 'two large shapes are enough for one frame');
    });
  }
});

test('every shape that casts a shadow keeps it in the warm-up, so no room builds a shadow the first time', () => {
  const drawn = warm(make(new THREE.Scene())).flat();
  const cast = drawn.filter((mesh) => mesh.castShadow);
  assert.equal(cast.length, 31, 'the thirty painted shapes and the textured one, each once');
  assert.equal(new Set(cast).size, cast.length);
});

test('it starts over after a setting that changes the shaders', () => {
  const warmup = make(new THREE.Scene());
  const first = warm(warmup).flat().length;
  warmup.restart();
  assert.equal(warmup.done, false);
  assert.equal(warm(warmup).flat().length, first);
});
