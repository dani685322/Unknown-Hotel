// The Butler's entrance in the Hotel's library (entities/libraryScene.js): once a run, as you come in by the door.
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { LIBRARY_SCENE, libraryMethods } from '../src/entities/libraryScene.js';
import { mateSteps } from '../src/core/hearing.js';

function game(over = {}) {
  const log = { banners: [], sounds: [], clips: [] };
  const room = { errands: { kind: 'library' }, origin: new THREE.Vector3(0, 0, -900), width: 34 };
  const patrol = [{ x: 0, z: -905 }, { x: 13, z: -915 }, { x: -2, z: -935 }];
  const hunter = { mesh: new THREE.Group(), patrol, next: 0, heard: { x: 0 }, creature: { play: (clip) => log.clips.push(clip), update() {} } };
  const g = Object.assign(Object.create(libraryMethods), {
    log, room, currentRoomData: room, figureEntity: hunter, sessionSeed: 1, isAlive: true, mercy: 0, yaw: 0, pitch: 0, halted: 0,
    playerPos: new THREE.Vector3(0, 1.7, -902), camera: new THREE.PerspectiveCamera(), halt() { this.halted += 1; },
    walkFigure(f, to, speed, dt) { const step = Math.min(speed * dt, f.mesh.position.distanceTo(to)); f.mesh.position.add(to.clone().sub(f.mesh.position).normalize().multiplyScalar(step)); },
    sound: { playDeskBell: () => log.sounds.push('bell') }, showBanner: (text) => log.banners.push(text),
    ...over,
  });
  g.openLibraryScene(null);
  return g;
}
const step = (g, seconds) => { let had = false; for (let t = 0; t < seconds; t += 1 / 30) had = g.updateLibraryScene(1 / 30) || had; return had; };

test('coming in by the door he shows himself once, holds you still, and walks into the shelves', () => {
  const g = game();
  assert.equal(g.updateLibraryScene(1 / 30), false, 'the first frame only sets it up');
  assert.ok(g.libraryScene);
  assert.equal(g.halted, 1);
  assert.ok(g.mercy > LIBRARY_SCENE.over, 'he cannot hurt you meanwhile');
  assert.equal(g.figureEntity.heard, null);
  assert.equal(step(g, LIBRARY_SCENE.over + 0.2), true, 'the camera is his');
  assert.equal(g.libraryScene, null);
  assert.deepEqual(g.log.sounds, ['bell']);
  assert.deepEqual(g.log.clips, ['listen', 'listen', 'prowl', 'prowl']);
  assert.ok(g.figureEntity.mesh.position.x > 1, 'off to one side');
  assert.equal(g.room.dimTo, undefined, 'the lamps are back');
  assert.match(g.log.banners.at(-1), /cannot see/);
  assert.equal(step(g, 2), false, 'only once');
});

test('not for a resumed run past it, a fall, another floor or somebody who came in elsewhere', () => {
  const resumed = game();
  resumed.openLibraryScene({ currentRoomNum: 50 });
  step(resumed, 0.2);
  assert.equal(resumed.libraryScene ?? null, null);
  for (const over of [{ isAlive: false }, { down: true }, { sessionSeed: 2 ** 32 + 1 }, { playerPos: new THREE.Vector3(0, 1.7, -930) }]) {
    const g = game(over);
    step(g, 0.2);
    assert.equal(g.libraryScene ?? null, null, JSON.stringify(Object.keys(over)));
  }
  const skipped = game();
  step(skipped, 0.3);
  skipped.skipLibraryScene();
  step(skipped, 0.1);
  assert.equal(skipped.libraryScene, null, 'any key skips it');
});

test('not twice after rejoining the same hotel, still there for an old save at Door 050, and he listens only a moment later', () => {
  const g = game();
  step(g, LIBRARY_SCENE.over + 0.2);
  assert.equal(g.figureEntity.deaf, 3, 'a key still held does not bring him at once');
  g.openLibraryScene(null, true);
  assert.equal(g.libraryMet, true);
  g.openLibraryScene(null);
  assert.equal(g.libraryMet, false);
  g.openLibraryScene({ currentRoomNum: 50, libraryMet: false });
  assert.equal(g.libraryMet, false);
});

test('a teammate’s entrance keeps the hunter from hearing them for a while', () => {
  const mate = { id: 'bob', roomNum: 50, speed: 3, crouching: false, hiding: false, hp: 100, group: { position: { x: 1, z: -905 } } };
  const g = Object.assign(Object.create(libraryMethods), { multiplayer: { party: { leader: 'ann' }, remotePlayers: new Map([['bob', mate]]) }, currentRoomData: { errands: { kind: 'library' } }, figureEntity: { heard: { x: 1 } } });
  g.hearLibraryScene({}, 'bob');
  assert.equal(g.figureEntity.heard, null, 'and what it heard of them on the way in is forgotten');
  assert.deepEqual(mateSteps([mate], 50, 'bot'), []);
  mate.silentUntil = 0;
  assert.equal(mateSteps([mate], 50, 'bot').length, 1);
});
