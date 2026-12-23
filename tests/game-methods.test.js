// Every method of the game is written in one place only. The game's class (legacyGame.js) gets its methods from many files with
// Object.assign, and a later file silently takes the place of an earlier one with the same name. That is how the unused switchboard's
// showBoard (checkoutMethods.js) once stood in for the lever board's (leverMethods.js): at the last door a teammate's main lever,
// a teammate's lever, a late join, a resumed save and the Admin's solve all stopped with "events is not iterable".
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
const { FUSES } = await import('../src/core/puzzles.js');
const { seedForFloor } = await import('../src/world/floors.js');

const read = (file) => fs.readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const GAME = read('legacyGame.js');
/** Two of the files bring a style sheet or a floor plan along, which node does not load: their names are read from their text. */
const NOT_FOR_NODE = new Set(['ERR_UNKNOWN_FILE_EXTENSION', 'ERR_IMPORT_ATTRIBUTE_MISSING']);

/** The installers called on the game's class, in the order of legacyGame.js, with the file each one comes from. */
const INSTALLERS = [...GAME.matchAll(/^\s*(install\w+)\(DoorsHotelGame\);/gm)].map(([, name]) => ({ name, from: new RegExp(`import \\{[^}]*\\b${name}\\b[^}]*\\} from '\\./([^']+)'`).exec(GAME)?.[1] }));

/** The members of `export const <object> = {` in a file, read from its text. */
function membersByText(file, object) {
  const source = read(file);
  const start = source.indexOf(`export const ${object} = {\n`);
  assert.ok(start >= 0, `${object} in ${file}`);
  const body = source.slice(start, source.indexOf('\n};\n', start));
  const indent = /\n( +)\S/.exec(body)[1];
  return [...body.matchAll(new RegExp(`^${indent}(?:async |get |set )*([A-Za-z_$][\\w$]*)\\s*(?:\\(|:)`, 'gm'))].map(([, name]) => name);
}

/** Every name an installer puts onto the class, in that order: a name that comes twice counts twice. */
async function namesOf({ name, from }) {
  try {
    const module = await import(`../src/${from}`);
    const names = [];
    module[name]({ prototype: new Proxy({}, { set: (target, key, value) => { names.push(String(key)); target[key] = value; return true; } }) });
    return names;
  } catch (error) {
    if (!NOT_FOR_NODE.has(error.code)) throw error;
    const call = new RegExp(`export function ${name}\\(\\w+\\) \\{\\s*Object\\.assign\\(\\w+\\.prototype, ([^)]+)\\);`).exec(read(from));
    assert.ok(call, `${name} in ${from}`);
    return call[1].split(',').map((object) => object.trim()).flatMap((object) => membersByText(from, object));
  }
}

/** The methods written in the class itself (a mixin with the same name would replace them). */
function ownMethods() {
  const start = GAME.indexOf('\n        class DoorsHotelGame {');
  const body = GAME.slice(start, GAME.indexOf('\n        }\n', start));
  return [...body.matchAll(/^ {12}(?:static |async |get |set )*([A-Za-z_$][\w$]*)\s*\([^\n]*\)\s*\{/gm)].map(([, name]) => name).filter((name) => name !== 'constructor');
}

test('every method of the game is written in one place only, so that no file takes the place of another', async () => {
  assert.ok(INSTALLERS.length >= 13 && INSTALLERS.every(({ from }) => from), JSON.stringify(INSTALLERS));
  const puzzles = INSTALLERS.findIndex(({ name }) => name === 'installPuzzles');
  const checkout = INSTALLERS.findIndex(({ name }) => name === 'installCheckout');
  assert.ok(puzzles >= 0 && checkout > puzzles, 'the switchboard is put onto the game after the lever board');
  const where = new Map();
  const own = ownMethods();
  assert.ok(own.length > 100, `${own.length} methods of the class itself`);
  own.forEach((name) => where.set(name, ['the class in legacyGame.js']));
  for (const installer of INSTALLERS) {
    for (const name of await namesOf(installer)) {
      if (!where.has(name)) where.set(name, []);
      where.get(name).push(`${installer.name} (${installer.from})`);
    }
  }
  const twice = [...where].filter(([, places]) => places.length > 1).map(([name, places]) => `${name}: ${places.join(', ')}`);
  assert.deepEqual(twice, []);
  assert.ok(where.has('showBoard') && where.has('showSwitchboard'));
});

/** A sound engine that only writes down what it was asked to play. */
const recorder = () => { const heard = []; return { heard, sound: new Proxy({}, { get: (_, name) => (level) => heard.push({ name, level }) }) }; };

/** The game's class with every method node can load, put on in the game's own order. */
class Game {}
for (const installer of INSTALLERS) {
  try { (await import(`../src/${installer.from}`))[installer.name](Game); } catch (error) { if (!NOT_FOR_NODE.has(error.code)) throw error; } // the guest register and the morning take no part here
}

/** A player in the hotel's Power House, with the real fuse box and its board, and the methods the game really has. */
function powerHouse() {
  const { heard, sound } = recorder();
  const layout = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/exit-layout.json', import.meta.url), 'utf8'));
  const origin = new THREE.Vector3(0, 0, -1700);
  const room = { roomNum: 100, roomType: 'finale', setting: 'finale', plan: layout, origin, width: 22, length: 28, roomLights: [], colliders: [], interactables: [] };
  const game = Object.assign(Object.create(Game.prototype), {
    heard, sound, sent: [], floorNow: 1, sessionSeed: seedForFloor(1203, 1), currentRoomNum: 100, currentRoomData: room, isAlive: true, isHiding: false, isCrouching: false, godmode: true, lockView: null, screenShake: 0,
    playerPos: new THREE.Vector3(0, 1.7, origin.z - 3), camHeight: 1.72, yaw: 0, pitch: 0, camera: new THREE.PerspectiveCamera(75, 16 / 9, 0.05, 100), scene: new THREE.Scene(),
    moveState: { forward: false, backward: false, left: false, right: false }, movingGates: [], hotelRooms: new Map([[100, room]]), interactables: room.interactables,
    multiplayer: { mode: 'client', party: { leader: 'mate', send() {} }, botId: 'bot', remotePlayers: new Map(), broadcast(message) { game.sent.push(message); } },
    showBanner() {}, updateHUD() {}, reachFor() {}, nextEntityId: (kind) => `${kind}-1`,
  });
  game.setupPowerHouse(new THREE.Group(), origin, room.interactables, () => {}, () => 0.4, layout, null);
  return game;
}
const levers = (game) => [...game.fuses.up];

test('at the last door the fuse box shows its board without the animation, for a late join, a resumed save, a teammate and the Admin', () => {
  const late = powerHouse();
  late.restorePuzzles({ fuses: { taken: [0, 1, 2, 3, 4], placed: true, levers: [true, false, true, false], on: false, liftIn: null } }, 'mate');
  assert.equal(late.fuses.placed, FUSES);
  assert.deepEqual(levers(late), [true, false, true, false], 'the levers stand as the others left them');
  assert.equal(late.fuses.reveal, 1, 'the board is bare, the shutter up');
  assert.equal(late.heard.filter(({ name }) => name === 'playPickupChime').length, 0, 'without a chime for each fuse');
  assert.match(document.getElementById('library-books-found').textContent, /2 of 4 levers/);

  const resumed = powerHouse();
  resumed.restoreFuses({ taken: [0, 1, 2, 3, 4], placed: true, levers: [true, true, false, true], on: false, liftIn: null });
  assert.deepEqual(levers(resumed), [true, true, false, true]);
  assert.equal(resumed.fuses.on, false);

  const thrown = powerHouse();
  thrown.receivePuzzle({ type: 'puzzle', what: 'switch', room: 100 }, 'mate');
  assert.equal(thrown.fuses.on, true, 'a teammate has pulled the main lever: the power is on here too');
  assert.equal(thrown.fuses.liftIn, 5);
  assert.deepEqual(levers(thrown), [true, true, true, true]);
  assert.equal(thrown.sent.length, 0, 'and nobody is told again');

  const flicked = powerHouse();
  flicked.receivePuzzle({ type: 'puzzle', what: 'breaker', index: 2, room: 100 }, 'mate');
  assert.equal(flicked.fuses.placed, FUSES, 'whoever flicks a lever has put the fuses in');
  assert.deepEqual(levers(flicked), [false, false, true, false]);

  const solved = powerHouse();
  solved.solveRoom();
  assert.equal(solved.fuses.on, true);
  assert.equal(solved.liftReady(), true, 'the Admin\'s solve frees the lift at once');
});
