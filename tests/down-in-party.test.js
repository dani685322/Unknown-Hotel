// In a party the others play on while you lie on the floor waiting for help, and the room goes on with them. At the last door that once
// stopped: a teammate pulled the main lever, the lift came for everybody else, and in your own game it stood five seconds away until you
// were helped up, its gate still shut for you while it was open for them; the hunter stood frozen beside you all the while.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';

const element = () => ({ textContent: '', innerHTML: '', className: '', style: { setProperty() {} }, classList: { add() {}, remove() {}, toggle() {}, contains: () => false }, setAttribute() {}, append() {}, replaceChildren() {}, querySelector: () => ({ textContent: '' }), addEventListener() {} });
const parts = new Map();
globalThis.document = {
  getElementById: (id) => { if (!parts.has(id)) parts.set(id, element()); return parts.get(id); },
  createElement: (kind) => (kind === 'canvas' ? { width: 0, height: 0, getContext: () => new Proxy({}, { get: () => () => ({ addColorStop() {} }), set: () => true }) } : element()),
  createElementNS: () => element(),
};
globalThis.Path2D = class {};
const { seedForFloor } = await import('../src/world/floors.js');
const { HUNTER_SPEED } = await import('../src/core/hearing.js');

const read = (file) => fs.readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const GAME = read('legacyGame.js');
const NOT_FOR_NODE = new Set(['ERR_UNKNOWN_FILE_EXTENSION', 'ERR_IMPORT_ATTRIBUTE_MISSING']);
/** The game's class with every method node can load, put on in the game's own order (as in game-methods.test.js). */
class Game {}
for (const [, name] of GAME.matchAll(/^\s*(install\w+)\(DoorsHotelGame\);/gm)) {
  const from = new RegExp(`import \\{[^}]*\\b${name}\\b[^}]*\\} from '\\./([^']+)'`).exec(GAME)?.[1];
  try { (await import(`../src/${from}`))[name](Game); } catch (error) { if (!NOT_FOR_NODE.has(error.code)) throw error; }
}

/**
 * The very line of animate() that runs every frame while you are down in a party (legacyGame.js), as a function of the game.
 * cover-connected.test.js reads the same line for the residents of the halls.
 */
const LINE = GAME.match(/if \(this\.multiplayer\.party && this\.currentRoomData\) \{[^\n]*\}/)?.[0];
assert.ok(LINE, 'the line of animate() for whoever is down');
const keepUpWhileDown = new Function('dt', 'elapsed', LINE);

const STEP = 0.05;
const OTHERS = ['updateKeyRing', 'updateErrands', 'updateConcierge', 'updateBoard', 'updateCover', 'updateLeavingEntities'];

/**
 * A player of a party who lies on the floor of the last room, with the real fuse box, its board and the lift's gate. `floor` 2 is the
 * Winding House with its cage. The other rooms' updates are only counted here; they have tests of their own.
 */
function lyingInThePowerHouse(floor = 1) {
  const layout = JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${floor === 2 ? 'winder' : 'exit'}-layout.json`, import.meta.url), 'utf8'));
  const origin = new THREE.Vector3(0, 0, -1700);
  const gate = { type: 'door', title: 'The lift · Door 000', desc: 'The way out. It needs power' };
  const room = { roomNum: 100, roomType: 'finale', setting: floor === 2 ? 'winder' : 'finale', plan: layout, origin, width: 22, length: 28, roomLights: [], colliders: [], interactables: [gate] };
  const called = [];
  const game = Object.assign(Object.create(Game.prototype), {
    sound: new Proxy({}, { get: () => () => {} }), floorNow: floor, sessionSeed: seedForFloor(1203, floor), currentRoomNum: 100, currentRoomData: room,
    isAlive: false, down: { left: 25, time: 0, end: {} }, isHiding: false, isCrouching: false, godmode: false, mercy: 0, lockView: null, screenShake: 0, ride: null,
    playerPos: new THREE.Vector3(2, 1.7, origin.z - 6), camHeight: 1.72, yaw: 0, pitch: 0, camera: new THREE.PerspectiveCamera(75, 16 / 9, 0.05, 100), scene: new THREE.Scene(),
    moveState: { forward: true, backward: false, left: false, right: false }, // the key was still held when you fell
    movingGates: [], hotelRooms: new Map([[100, room]]), interactables: room.interactables,
    multiplayer: { mode: 'client', party: { leader: 'Ann', send() {} }, botId: 'bot', remotePlayers: new Map(), broadcast() {}, update() { called.push('multiplayer'); } },
    showBanner() {}, updateHUD() {}, reachFor() {}, nextEntityId: (kind) => `${kind}-1`,
  });
  OTHERS.forEach((name) => { game[name] = () => called.push(name); });
  const cage = floor === 2 ? { frame: new THREE.Group(), pivot: new THREE.Group() } : null;
  game.setupPowerHouse(new THREE.Group(), origin, room.interactables, () => {}, () => 0.4, layout, cage);
  const hunter = { kind: floor === 2 ? 'stoker' : 'figure', mesh: new THREE.Group(), creature: { play() {}, update() {} }, listenIn: 99, pause: 0, stagger: 0, next: 0, patrol: [{ x: -7, z: origin.z - 24 }, { x: 7, z: origin.z - 24 }] };
  hunter.mesh.position.set(-7, 0, origin.z - 24);
  game.figureEntity = hunter;
  return { game, room, gate, called, hunter, cage };
}
const lie = (game, seconds) => { for (let t = 0; t < seconds - 1e-9; t += STEP) keepUpWhileDown.call(game, STEP, t); };

test('lying on the floor, a teammate\'s main lever brings your lift as well, in the same five seconds', () => {
  const { game, gate, called } = lyingInThePowerHouse();
  game.receivePuzzle({ type: 'puzzle', what: 'switch', room: 100 }, 'Ann');
  assert.equal(game.fuses.on, true);
  assert.equal(game.fuses.liftIn, 5);
  lie(game, 2.5);
  assert.ok(Math.abs(game.fuses.liftIn - 2.5) < 1e-6, `half way (${game.fuses.liftIn})`);
  lie(game, 2.55);
  assert.ok(game.fuses.liftIn <= 0, 'it is there for you as it is for them');
  assert.equal(gate.desc, 'Pull the gate aside and step in');
  game.isAlive = true; // helped up
  assert.equal(game.liftReady(), true, 'and its gate opens at once when you are up');
  assert.equal(game.currentRoomData.dimTo, 1, 'the power is on in your room too');
  for (const name of ['multiplayer', ...OTHERS]) assert.equal(called.filter((one) => one === name).length, 101, `${name}: every frame, as before`);
});

test('the fuses a teammate puts in click home in your box while you lie there, and its shutter rolls up', () => {
  const { game } = lyingInThePowerHouse();
  for (let i = 0; i < 5; i++) game.receivePuzzle({ type: 'puzzle', what: 'fuse', index: i, room: 100 }, 'Ann');
  game.receivePuzzle({ type: 'puzzle', what: 'fuses', room: 100 }, 'Ann');
  assert.ok(game.fuses.seating.length > 0, 'they are on their way into the clips');
  lie(game, 6);
  assert.equal(game.fuses.seating.length, 0);
  assert.equal(game.fuses.reveal, 1, 'the board is bare');
});

test('below, the cage comes up out of the dark for whoever is down', () => {
  const { game, cage } = lyingInThePowerHouse(2);
  assert.equal(cage.frame.position.y, -9);
  game.receivePuzzle({ type: 'puzzle', what: 'switch', room: 100 }, 'Ann');
  lie(game, 2.5);
  assert.ok(cage.frame.position.y > -9 && cage.frame.position.y < 0, `on its way (${cage.frame.position.y.toFixed(2)})`);
  lie(game, 2.6);
  assert.equal(cage.frame.position.y, 0);
});

test('the hunter goes on: it walks its round, hears a teammate, and never the one on the floor, whatever key is still held', () => {
  const { game, room, hunter } = lyingInThePowerHouse();
  const start = hunter.mesh.position.clone();
  lie(game, 2);
  assert.equal(hunter.heard ?? null, null, 'your feet make no sound down there');
  const walked = hunter.mesh.position.distanceTo(start);
  assert.ok(Math.abs(walked - HUNTER_SPEED.round * 2) < 0.2, `on its round at its own pace (${walked.toFixed(2)} m in 2 s)`);

  const ann = { id: 'Ann', roomNum: 100, speed: 4, hp: 100, crouching: false, hiding: false, group: { position: new THREE.Vector3(-3, 0, room.origin.z - 14) } };
  game.multiplayer.remotePlayers.set('Ann', ann);
  lie(game, STEP);
  assert.equal(hunter.heard?.kind, 'steps');
  assert.deepEqual([hunter.heard.x, hunter.heard.z], [-3, room.origin.z - 14], 'it goes after her steps');

  game.down = null; // the run is over for you, and the party plays on
  game.multiplayer.remotePlayers.clear();
  hunter.heard = null;
  lie(game, 1);
  assert.equal(hunter.heard ?? null, null);
});
