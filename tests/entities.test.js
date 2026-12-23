import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';
import { coverMethods } from '../src/entities/coverMethods.js';
import { createRosace } from '../src/entities/coverRules.js';

const element = () => ({ classList: { add() {}, remove() {}, toggle() {} } });
globalThis.document = { getElementById: element };

// Just enough of DoorsHotelGame to run the entity update loop without a browser.
function createGame({ x = 0, z = 0 } = {}) {
  const hits = [];
  const silent = new Proxy({}, { get: () => () => {} });
  return Object.assign(Object.create({ ...coverMethods, ...legacyEntityMethods }), {
    hits, multiplayer: {},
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

const run = (game, seconds, step = 0.05) => {
  for (let t = 0; t < seconds && !game.hits.length; t += step) game.updateEntities(step, t, new THREE.Vector3(0, 0, -1));
};
const at = (x, y, z) => { const mesh = new THREE.Group(); mesh.position.set(x, y, z); return mesh; };

test('the Latchkey keeps to its own hall: anywhere else it moves nowhere and touches nobody (its chase is in seek-entrance.test.js)', () => {
  const game = createGame({ z: -5 });
  game.seekEntity = { mesh: at(0, 0, -3), creature: puppet() };
  run(game, 4);
  assert.deepEqual(game.hits, []);
  assert.equal(game.seekEntity.mesh.position.z, -3);
});

/** The Rosace in a hall without any cover, about to break out. The rest of it stands in cover-connected.test.js. */
const rosace = (startZ = 20, creature = puppet()) => {
  const state = Object.assign(createRosace({ startZ, endZ: -30 }), { time: 3 });
  return { kind: 'rush', mesh: at(0, 4, startZ), creature, state, cover: { frames: [], arches: [] }, way: [{ x: 0, y: 4, z: startZ }, { x: 0, y: 4, z: -30 }], leg: 1, warning: 3, delayTimer: 0.1 };
};

test('the Rosace hits a player at the wall as well, but not one inside a wardrobe', () => {
  const charge = (game) => {
    game.rushEntity = rosace();
    run(game, 5, 0.1);
  };
  const exposed = createGame({ x: 4.35 });
  charge(exposed);
  assert.deepEqual(exposed.hits, [['The Rosace', 70]]);

  const hidden = createGame({ x: 4.35 });
  hidden.isHiding = true;
  charge(hidden);
  assert.deepEqual(hidden.hits, []);
  assert.equal(hidden.rushEntity, null, 'it leaves after its pass');
});

test('the Gazelier, the Butler and the Latchling do not follow the player through a door; the Latchkey ends by its own rules, because a friend may still be in there with it', () => {
  const game = createGame();
  const ring = { mesh: at(0, 0, 0) };
  Object.assign(game, { seekEntity: ring, eyesEntity: { mesh: at(0, 0, 0) }, figureEntity: { mesh: at(0, 0, 0) }, screechEntity: { mesh: at(0, 0, 0) } });
  game.clearRoomBoundEntities();
  assert.deepEqual([game.eyesEntity, game.figureEntity, game.screechEntity], [null, null, null]);
  assert.equal(game.seekEntity, ring);
});

const puppet = () => ({ played: [], play(clip) { this.played.push(clip); }, update() {} });
const holdCrucifix = (game) => {
  game.tryCrucifixBanish = () => { game.used = (game.used ?? 0) + 1; return true; };
  return game;
};

test('whoever walks through a room goes round the shelves, step by step', () => {
  const shelf = { minX: -2, maxX: 2, minZ: -12, maxZ: -9.5 };
  const game = createGame();
  game.currentRoomData.colliders = [shelf];
  const walker = { mesh: at(0, 0, -6) };
  const spot = walker.mesh.position;
  let there = false;
  for (let t = 0; t < 6 && !there; t += 0.03) {
    const before = spot.clone();
    there = game.walkFigure(walker, { x: 0, z: -13 }, 6, 0.03);
    assert.ok(before.distanceTo(spot) <= 0.03 * 6 + 1e-6, 'no step is longer than a walk');
    assert.ok(!(spot.x > shelf.minX && spot.x < shelf.maxX && spot.z > shelf.minZ && spot.z < shelf.maxZ), 'inside the shelf');
  }
  assert.ok(there);
});

test('a banished monster is harmless at once, plays its clip, and is then thrown away', () => {
  const game = holdCrucifix(createGame());
  const creature = puppet();
  const mesh = at(0, 1.9, 1);
  const scene = new THREE.Scene();
  scene.add(mesh);
  game.rushEntity = { ...rosace(1, creature), mesh };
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

/** The Gazelier three metres before the player, with a beam on them. */
const gazelier = (game, age) => ({ mesh: at(0, 2.9, -3), creature: puppet(), state: { age, start: 0, way: 1 }, spot: { x: 0, z: -3 }, room: game.currentRoomData, glow: { intensity: 0 }, singed: 0 });

test('the Gazelier cannot hurt anyone while it comes down', () => {
  const game = createGame();
  game.eyesEntity = gazelier(game, 0);
  run(game, 0.9);
  assert.deepEqual(game.hits, []);
  run(game, 0.5);
  assert.equal(game.hits[0]?.[0], 'The Gazelier');
});

test('god mode: monsters neither hurt nor use up the crucifix', () => {
  const game = holdCrucifix(createGame());
  game.godmode = true;
  game.rushEntity = rosace(5);
  game.eyesEntity = gazelier(game, 1);
  run(game, 3);
  assert.equal(game.used, undefined);
  assert.deepEqual(game.hits, []);
  assert.equal(game.rushEntity, null, 'it has flown over them'); // the Latchling has a test of its own
});
