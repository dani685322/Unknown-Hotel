// The Run Chase (Doors 040 to 048) connected to the game: the trigger, the run, the ending, the door of the Key Office and the saves.
// The rules themselves are in key-run.test.js.
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';
import { keyRunMethods } from '../src/entities/keyRunMethods.js';
import { KEY_RUN } from '../src/entities/keyRun.js';
import { placeAlong } from '../src/entities/chase.js';
import { layOutHotel } from '../src/world/hotelLayout.js';

const pen = new Proxy({}, { get: (_, name) => (name === 'createRadialGradient' ? () => ({ addColorStop() {} }) : () => {}), set: () => true });
globalThis.document = { getElementById: () => ({ classList: { add() {}, remove() {}, toggle() {} } }), createElement: () => ({ getContext: () => pen }) };

const SEED = 1;
const hotel = layOutHotel(SEED);
const OFFICE = { hooks: Array.from({ length: 40 }, (_, i) => ({ x: 2 + (i % 10) * 0.2, y: 2.4 - Math.floor(i / 10) * 0.3, z: -0.3 })), board: { x: 3, y: 2, z: -0.3, rotY: Math.PI }, arrive: { x: 0, z: -5 }, halt: { x: 0, z: -0.6 } };

/** Just enough of the game to run from Door 045 to the Key Office. */
function game(over = {}) {
  const log = { banners: [], hits: [], sounds: [], music: 'standard', saves: 0 };
  const rooms = new Map();
  const createRoom = (n) => {
    if (rooms.has(n)) return rooms.get(n);
    const door = { type: 'door', title: `Door ${n + 1}`, desc: 'Open', onInteract: () => {} };
    const room = { roomNum: n, roomType: n === KEY_RUN.office ? 'keyoffice' : 'keyrun', origin: new THREE.Vector3(0, 0, hotel[n].originZ), width: hotel[n].width, length: hotel[n].length, interactables: [door], colliders: [], tickers: [], group: new THREE.Group(), mainDoorPivot: { userData: {}, visible: true }, plan: n === KEY_RUN.office ? OFFICE : null };
    room.group.position.copy(room.origin);
    rooms.set(n, room);
    return room;
  };
  const g = Object.assign(Object.create({ ...legacyEntityMethods, ...keyRunMethods }), {
    log, hotel, sessionSeed: SEED, currentRoomNum: KEY_RUN.wakes, isAlive: true, godmode: false, mercy: 0, screenShake: 0, inventory: [], moveState: {},
    playerPos: new THREE.Vector3(0, 1.7, hotel[KEY_RUN.wakes].originZ - 2), yaw: 0, pitch: 0, camera: new THREE.PerspectiveCamera(), scene: new THREE.Scene(),
    hotelRooms: rooms, createRoom, multiplayer: { party: null, mode: 'solo' }, difficulty: {},
    sound: new Proxy({}, { get: (_, name) => (name === 'musicName' ? log.music : name === 'setMusic' ? (mood) => { log.music = mood; } : () => { log.sounds.push(name); }) }),
    showBanner: (text) => log.banners.push(text), updateHUD() {}, maybeShowHint() {}, triggerJumpscareVisual() {}, tryCrucifixBanish: () => false,
    damagePlayer(amount, by) { log.hits.push(by); this.isAlive = false; }, nextEntityId: (kind) => `${kind}-1`, saveRunSnapshot() { log.saves += 1; }, toggleCrouch() {}, clearAllEntities() {}, halt() {},
    openNextDoor(pivot) { pivot.userData.opened = true; this.currentRoomNum += 1; this.currentRoomData = createRoom(this.currentRoomNum); }, doorNo: (n) => String(n).padStart(3, '0'),
    ...over,
  });
  g.currentRoomData = createRoom(KEY_RUN.wakes);
  g.setupKeyOffice(createRoom(KEY_RUN.office));
  g.openKeyRun(null, 0);
  return g;
}
const step = (g, seconds, dt = 1 / 30) => { for (let t = 0; t < seconds; t += dt) { g.updateKeyRun(dt); if (g.keyRunEnding) g.updateKeyRunScene(dt); g.updateLeavingEntities(dt); } };
const pastMiddle = (g) => { g.playerPos.z = hotel[KEY_RUN.wakes].originZ - hotel[KEY_RUN.wakes].length / 2 - 0.5; };
const officeDoor = (g) => g.hotelRooms.get(KEY_RUN.office).interactables[0];

test('nothing wakes before the middle of Door 045, and the office is shut meanwhile', () => {
  const g = game();
  step(g, 2);
  assert.equal(g.seekEntity ?? null, null);
  assert.equal(officeDoor(g).locked, true);
  pastMiddle(g);
  step(g, 0.1);
  assert.ok(g.seekEntity, 'the keys are gathering');
  assert.ok(g.log.banners.some((text) => text.includes('Run Chase') && text.includes('Shift')));
  assert.equal(g.log.music, 'chase');
  assert.equal(g.keyRunBreath(), true, 'endless breath');
  assert.equal(g.keyRunSave().currentRoomNum, KEY_RUN.wakes, 'a save in the middle stands at Door 045');
});

test('running through to the office ends it: the keys go home, the door opens, and it stays over', () => {
  const g = game();
  pastMiddle(g);
  step(g, 0.1);
  let along = g.keyRunAlong;
  for (let t = 0; t < 30 && !g.keyRunEnding; t += 1 / 30) {
    if (t > 3.6) { along += 8.8 / 30; const at = placeAlong(g.keyRunWay, along); g.playerPos.x = at.x; g.playerPos.z = at.z; }
    if (along > g.keyRunWay.total - 2) g.playerPos.z = hotel[KEY_RUN.office].originZ - 2;
    if (g.currentRoomNum < KEY_RUN.last && g.playerPos.z < hotel[g.currentRoomNum].endZ) { g.currentRoomNum += 1; g.currentRoomData = g.createRoom(g.currentRoomNum); }
    g.updateKeyRun(1 / 30);
  }
  assert.ok(g.keyRunEnding, 'the ending has begun');
  assert.deepEqual(g.log.hits, []);
  assert.equal(g.playerPos.z, hotel[KEY_RUN.office].originZ + OFFICE.arrive.z, 'set down in the office, facing the door');
  assert.equal(g.yaw, Math.PI);
  step(g, 8);
  assert.equal(g.keyRunDone, true);
  assert.equal(g.seekEntity ?? null, null);
  assert.equal(officeDoor(g).locked, false);
  assert.ok(g.log.banners.includes('✨ Every key is back on its hook.'));
  assert.equal(g.hotelRooms.get(KEY_RUN.office).keyOffice.board.count, 40, 'forty keys on their hooks');
  assert.deepEqual(g.keyRunSave(), { keyRun: 'done' });
});

test('standing still gets you caught, and a revival alone puts the keys back for another go', () => {
  const g = game();
  pastMiddle(g);
  step(g, 8);
  assert.deepEqual(g.log.hits, ['The Turnkey']);
  g.resetKeyRun(g.keyRunDone);
  assert.equal(g.seekEntity ?? null, null);
  assert.equal(g.keyRunDone, false);
  g.isAlive = true;
  pastMiddle(g);
  step(g, 0.1);
  assert.ok(g.seekEntity, 'it happens again');
});

test('teleports, resumed runs and an administrator end it as they should', () => {
  const g = game();
  g.keyRunArrive(46);
  assert.equal(g.keyRunDone, true);
  assert.equal(officeDoor(g).locked, false);
  g.keyRunArrive(40);
  assert.equal(g.keyRunDone, false);
  g.openKeyRun({ keyRun: 'done', currentRoomNum: 30 }, 0);
  assert.equal(g.keyRunDone, true);
  g.openKeyRun({ currentRoomNum: 45 }, 0);
  assert.equal(g.keyRunDone, false);
  pastMiddle(g);
  step(g, 0.1);
  g.seekEntity = null; // /kill seek
  step(g, 0.1);
  assert.equal(g.keyRunDone, true);
  assert.equal(officeDoor(g).locked, false);
});

test('a Night Lamp and a reload do not skip the run, a kill command ends it, and in a party a fall ends it', () => {
  const g = game();
  g.currentRoomNum = KEY_RUN.wakes + 2; // caught in 047 and woken further back by the lamp: not over
  assert.equal(g.keyRunSave().currentRoomNum, KEY_RUN.wakes, 'a resumed game stands at 045 again');
  g.openKeyRun(g.keyRunSave(), 0);
  assert.equal(g.keyRunDone, false);

  const sent = game();
  pastMiddle(sent);
  step(sent, 0.1);
  sent.seekEntity = null; sent.keyRunEntity = null; // all that /kill turnkey leaves
  step(sent, 0.1);
  assert.equal(sent.keyRunDone, true);
  assert.equal(officeDoor(sent).locked, false);

  const party = game({ multiplayer: { party: { leader: 'ann' }, mode: 'client' } });
  pastMiddle(party);
  step(party, 8);
  assert.deepEqual(party.log.hits, ['The Turnkey']);
  assert.equal(party.keyRunDone, true, 'whoever has fallen is done with it');
  assert.equal(party.seekEntity ?? null, null);
});
