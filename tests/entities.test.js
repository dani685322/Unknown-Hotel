import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';

const element = () => ({ classList: { add() {}, remove() {}, toggle() {} } });
globalThis.document = { getElementById: element };

// Just enough of DoorsHotelGame to run the entity update loop without a browser.
function createGame({ x = 0, z = 0 } = {}) {
  const hits = [];
  const silent = new Proxy({}, { get: () => () => {} });
  return Object.assign(Object.create(legacyEntityMethods), {
    hits,
    sound: silent,
    playerPos: new THREE.Vector3(x, 1.7, z),
    camera: new THREE.PerspectiveCamera(),
    moveState: { forward: false, backward: false, left: false, right: false },
    inventory: [], selectedSlot: 0, screenShake: 0, isHiding: false, isCrouching: false,
    currentRoomData: { roomType: 'standard', roomLights: [], colliders: [], origin: new THREE.Vector3(), width: 10.5, length: 22 },
    damagePlayer: (amount, by) => hits.push([by, amount]),
    showBanner() {}, updateHUD() {}, triggerJumpscareVisual() {},
  });
}

const limbs = () => ({ leftArm: new THREE.Object3D(), rightArm: new THREE.Object3D(), leftLeg: new THREE.Object3D(), rightLeg: new THREE.Object3D() });
const run = (game, seconds, step = 0.05) => {
  for (let t = 0; t < seconds && !game.hits.length; t += step) game.updateEntities(step, t, new THREE.Vector3(0, 0, -1));
};
const at = (x, y, z) => { const mesh = new THREE.Group(); mesh.position.set(x, y, z); return mesh; };

test('Seek catches a player who stands still', () => {
  const game = createGame({ z: -5 });
  game.seekEntity = { mesh: at(0, 0, 5), limbs: limbs(), chaseTime: 0, arms: [] };
  run(game, 10);
  assert.deepEqual(game.hits, [['Seek', 100]]);
});

test('Rush hits a player at the wall, but not one inside a wardrobe', () => {
  const charge = (game) => {
    game.rushEntity = { mesh: at(0, 1.9, 20), face: new THREE.Group(), startZ: 20, endZ: -30, dir: -1, reboundsLeft: 0, speed: 21, delayTimer: 0 };
    run(game, 5, 0.1);
  };
  const exposed = createGame({ x: 4.35 });
  charge(exposed);
  assert.deepEqual(exposed.hits, [['Rush', 100]]);

  const hidden = createGame({ x: 4.35 });
  hidden.isHiding = true;
  charge(hidden);
  assert.deepEqual(hidden.hits, []);
  assert.equal(hidden.rushEntity, null, 'Rush leaves after its pass');
});

test('the Figure walks back to its route instead of jumping', () => {
  const game = createGame({ x: 8, z: 20 });
  game.figureEntity = { mesh: at(-5, 0, 9), limbs: limbs(), next: 0 };
  let last = game.figureEntity.mesh.position.clone();
  for (let t = 0; t < 12; t += 0.05) {
    game.updateEntities(0.05, t, new THREE.Vector3(0, 0, -1));
    assert.ok(last.distanceTo(game.figureEntity.mesh.position) <= 0.05 * 4.8 + 1e-6, 'no step is longer than a walk');
    last = game.figureEntity.mesh.position.clone();
  }
  assert.ok(game.figureEntity.next > 0, 'and then it patrols again');
});

test('Seek, Eyes and the Figure do not follow the player through a door', () => {
  const game = createGame();
  Object.assign(game, { seekEntity: { mesh: at(0, 0, 0) }, eyesEntity: { mesh: at(0, 0, 0) }, figureEntity: { mesh: at(0, 0, 0) }, screechEntity: { mesh: at(0, 0, 0) } });
  game.clearRoomBoundEntities();
  assert.deepEqual([game.seekEntity, game.eyesEntity, game.figureEntity, game.screechEntity], [null, null, null, null]);
});

const puppet = () => ({ played: [], play(clip) { this.played.push(clip); }, update() {}, stareAt() {} });
const holdCrucifix = (game) => {
  game.tryCrucifixBanish = () => { game.used = (game.used ?? 0) + 1; return true; };
  return game;
};

test('the Figure goes round shelves, and cannot grab through one', () => {
  const shelf = { minX: -2, maxX: 2, minZ: -12, maxZ: -9.5 };
  const game = createGame({ x: 0, z: -13 });
  game.currentRoomData.colliders = [shelf];
  game.moveState.forward = true;
  game.figureEntity = { mesh: at(0, 0, -6) };
  const spot = game.figureEntity.mesh.position;
  for (let t = 0; t < 6 && !game.hits.length; t += 0.03) {
    game.updateEntities(0.03, t, new THREE.Vector3(0, 0, -1));
    assert.ok(!(spot.x > shelf.minX && spot.x < shelf.maxX && spot.z > shelf.minZ && spot.z < shelf.maxZ), 'inside the shelf');
  }
  assert.deepEqual(game.hits, [['Figure', 100]], 'it still gets you by walking round');

  const thin = createGame({ x: 0, z: -10.5 });
  thin.currentRoomData.colliders = [{ minX: -4, maxX: 4, minZ: -10.1, maxZ: -9.9 }];
  thin.figureEntity = { mesh: at(0, 0, -9.3), stagger: 0, pause: 99, listenIn: 99 };
  run(thin, 1);
  assert.deepEqual(thin.hits, []);
});

test('the crucifix leaves the Figure reeling: no steps and no grab until it recovers', () => {
  const game = holdCrucifix(createGame({ z: -5 }));
  game.figureEntity = { mesh: at(0, 0, -4), creature: puppet(), listenIn: 99 };
  game.moveState.forward = true;
  run(game, 0.05);
  assert.equal(game.used, 1);
  game.tryCrucifixBanish = () => false;
  const before = game.figureEntity.mesh.position.clone();
  run(game, 2.2);
  assert.deepEqual(game.hits, []);
  assert.ok(before.equals(game.figureEntity.mesh.position));
  run(game, 1);
  assert.deepEqual(game.hits, [['Figure', 100]]);
});

test('a banished monster is harmless at once, plays its clip, and is then thrown away', () => {
  const game = holdCrucifix(createGame());
  const creature = puppet();
  const mesh = at(0, 1.9, 1);
  const scene = new THREE.Scene();
  scene.add(mesh);
  game.rushEntity = { mesh, creature, face: new THREE.Group(), startZ: 20, endZ: -30, dir: -1, reboundsLeft: 0, speed: 21, delayTimer: 0 };
  run(game, 0.05);
  assert.equal(game.rushEntity, null);
  assert.deepEqual(creature.played, ['banish']);
  assert.equal(scene.children.length, 1, 'its body is still there');
  run(game, 1.1);
  assert.equal(scene.children.length, 0);
  assert.equal(game.leavingEntities.length, 0);
});

test('clearing a room also clears what is still leaving', () => {
  const game = createGame();
  const scene = new THREE.Scene();
  const mesh = at(0, 0, 0);
  scene.add(mesh);
  game.eyesEntity = { mesh, creature: puppet() };
  game.sendOff('eyesEntity', 'eyes');
  game.clearRoomBoundEntities();
  assert.equal(scene.children.length, 0);
});

test('Eyes cannot hurt anyone while they come down', () => {
  const game = createGame();
  game.eyesEntity = { mesh: at(0, 0, -5), creature: puppet(), baseY: 0, age: 0 };
  run(game, 0.9);
  assert.deepEqual(game.hits, []);
  run(game, 0.5);
  assert.equal(game.hits[0]?.[0], 'Eyes');
});

test('Seek reaches out when it is close', () => {
  const game = createGame({ z: -20 });
  const creature = puppet();
  game.seekEntity = { mesh: at(0, 0, -8), creature, chaseTime: 0, arms: [] };
  run(game, 10);
  assert.equal(creature.played[0], 'run');
  assert.equal(creature.played.at(-1), 'reach');
  assert.equal(creature.played.join(' ').split('run reach').length, 2, 'it switches once');
});

test('Ambush turns round in a quarter of a second, not in one frame', () => {
  const game = createGame({ z: 100 });
  const face = new THREE.Group();
  face.rotation.y = Math.PI;
  game.rushEntity = { isAmbush: true, mesh: at(0, 1.9, -29.9), face, startZ: 20, endZ: -30, dir: -1, reboundsLeft: 1, speed: 28, delayTimer: 0 };
  run(game, 0.09);
  assert.ok(face.rotation.y > 0.5 && face.rotation.y < Math.PI);
  run(game, 0.3);
  assert.ok(Math.abs(face.rotation.y) < 1e-9);
});

test('god mode: monsters neither hurt nor use up the crucifix', () => {
  const game = holdCrucifix(createGame());
  game.godmode = true;
  game.rushEntity = { mesh: at(0, 1.9, 5), face: new THREE.Group(), startZ: 20, endZ: -30, dir: -1, reboundsLeft: 0, speed: 21, delayTimer: 0 };
  game.eyesEntity = { mesh: at(0, 0, -5), creature: puppet(), baseY: 0, age: 5 };
  game.screechEntity = { mesh: at(0, 0, 3), creature: puppet(), timer: 0.2, stareProgress: 0 };
  run(game, 3);
  assert.equal(game.used, undefined);
  assert.deepEqual(game.hits, []);
  assert.equal(game.screechEntity, null);
});
