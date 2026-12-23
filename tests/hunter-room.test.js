// The hunter of the last room (the Butler in the Power House, the Stoker in the Winding House) hears only steps in its own room.
// It once heard the player anywhere: alone in the Cellars the Night Lamp wakes you at C96 after a fall in C100, and the Stoker
// walked out of the Winding House through the walls of C99 to C97 after every step you took there.
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';

const element = () => ({ textContent: '', innerHTML: '', className: '', style: { setProperty() {} }, classList: { add() {}, remove() {}, toggle() {}, contains: () => false }, setAttribute() {}, append() {}, replaceChildren() {}, querySelector: () => ({ textContent: '' }), addEventListener() {} });
globalThis.document = {
  getElementById: () => element(),
  createElement: (kind) => (kind === 'canvas' ? { width: 0, height: 0, getContext: () => new Proxy({}, { get: () => () => ({ addColorStop() {} }), set: () => true }) } : element()),
  createElementNS: () => element(),
};
globalThis.Path2D = class {};
const { inRoom, mateSteps } = await import('../src/core/hearing.js');
const { legacyEntityMethods } = await import('../src/entities/LegacyEntitySystem.js');
const { lampDoor } = await import('../src/core/nightHours.js');
const { FLOORS, seedForFloor } = await import('../src/world/floors.js');

const STEP = 0.05;
/** The Winding House at C100, 22 by 28 m, with the Stoker on a round near its far end, and a player. */
function windingHouse() {
  const room = { roomNum: 100, roomType: 'finale', origin: new THREE.Vector3(0, 0, -1700), width: 22, length: 28, colliders: [], roomLights: [] };
  const puppet = { play() {}, update() {} };
  const game = Object.assign(Object.create(legacyEntityMethods), {
    sessionSeed: seedForFloor(1203, 2), currentRoomNum: 100, currentRoomData: room, isAlive: true, isHiding: false, isCrouching: false, lockView: null, godmode: true, mercy: 0, screenShake: 0,
    playerPos: new THREE.Vector3(0, 1.7, -1703), moveState: { forward: false, backward: false, left: false, right: false }, inventory: [], selectedSlot: 0,
    multiplayer: { botId: 'bot', remotePlayers: new Map() }, sound: new Proxy({}, { get: () => () => {} }),
  });
  const stoker = { kind: 'stoker', mesh: new THREE.Group(), creature: puppet, listenIn: 99, pause: 0, stagger: 0, next: 0, patrol: [{ x: -7, z: -1724 }, { x: 7, z: -1724 }] };
  stoker.mesh.position.set(0, 0, -1724);
  game.figureEntity = stoker;
  return { game, room, stoker };
}
const hunt = (game, seconds) => { for (let t = 0; t < seconds; t += STEP) game.updateHunter(STEP); };

test('a place is in the room when it lies on its floor, and not in the room before it or beyond its walls', () => {
  const { room } = windingHouse();
  assert.equal(inRoom(room, { x: 0, z: -1710 }), true);
  assert.equal(inRoom(room, { x: -10.9, z: -1727.9 }), true);
  assert.equal(inRoom(room, { x: 0, z: -1695 }), false, 'in the room before');
  assert.equal(inRoom(room, { x: 11.2, z: -1710 }), false, 'beyond a side wall');
  assert.equal(inRoom(room, { x: 0, z: -1728.5 }), false, 'beyond the far wall');
  assert.equal(inRoom(null, { x: 0, z: 0 }), false);
});

test('woken by the Night Lamp four doors back, you walk there unheard; back in its room every step counts again', () => {
  const cellars = FLOORS[2];
  assert.equal(lampDoor(100, cellars), 96, 'alone in the Cellars you wake at C96 after a fall at C100');
  const { game, room, stoker } = windingHouse();
  game.playerPos.set(0, 1.7, room.origin.z + 4 * 22); // somewhere in C96
  game.moveState.forward = true;
  let furthest = -Infinity;
  for (let t = 0; t < 30; t += STEP) {
    game.updateHunter(STEP);
    assert.equal(stoker.heard ?? null, null, 'not a step of yours reaches him from there');
    furthest = Math.max(furthest, stoker.mesh.position.z);
  }
  assert.ok(furthest <= room.origin.z, `he stays in the Winding House (${(furthest - room.origin.z).toFixed(1)} m)`);
  assert.ok(inRoom(room, stoker.mesh.position));

  game.playerPos.set(2, 1.7, room.origin.z - 2); // through its door again
  hunt(game, STEP);
  assert.ok(stoker.heard && stoker.heard.kind === 'steps', 'heard at once');
  assert.ok(Math.abs(stoker.heard.z - (room.origin.z - 2)) < 1e-9);
});

test('a teammate who has gone back into the room before is not heard there either, one in the room is', () => {
  const { game, room, stoker } = windingHouse();
  const mate = (id, z) => ({ id, roomNum: 100, speed: 4, hp: 100, crouching: false, hiding: false, group: { position: new THREE.Vector3(1, 0, z) } });
  game.multiplayer.remotePlayers.set('Ann', mate('Ann', room.origin.z + 6)); // still counted in C100, but standing in C99
  assert.equal(mateSteps(game.multiplayer.remotePlayers.values(), 100, 'bot').length, 1, 'by the rules of hearing alone she would be heard');
  assert.deepEqual(game.stepsInRoom(), []);
  hunt(game, 5);
  assert.equal(stoker.heard ?? null, null);
  game.multiplayer.remotePlayers.set('Bea', mate('Bea', room.origin.z - 10));
  assert.deepEqual(game.stepsInRoom(), [{ x: 1, z: room.origin.z - 10 }]);
});
