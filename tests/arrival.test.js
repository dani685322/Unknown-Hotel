// How a run begins: through the revolving door and into the guest book, or down the laundry chute.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';

const element = () => ({ textContent: '', style: { setProperty() {} }, classList: { add() {}, remove() {}, toggle() {} }, setAttribute() {}, append() {}, after() {}, replaceChildren() {} });
const written = []; // everything that is drawn into the guest book
const pen = new Proxy({}, { get: (_, what) => (what === 'fillText' ? (text) => written.push(text) : what === 'clearRect' ? () => { written.length = 0; } : () => ({ width: 10, addColorStop() {} })), set: () => true });
globalThis.document = { getElementById: element, createElement: (kind) => (kind === 'canvas' ? { width: 0, height: 0, getContext: () => pen } : element()) };

const { ARRIVAL_SECONDS, BOOK_WORDS, STANDS_AT, arrivalMethods, comeIn, fallIn, readNames } = await import('../src/arrivalMethods.js');
const { DRUM, leavesFor } = await import('../src/props/lobbyPieces.js');
const { puzzleMethods } = await import('../src/puzzleMethods.js');
const { checkoutMethods } = await import('../src/checkoutMethods.js');
const { floorRecord, seedForFloor } = await import('../src/world/floors.js');

const asset = (name) => new URL(`../src/assets/rooms/${name}`, import.meta.url);
const layout = JSON.parse(fs.readFileSync(asset('lobby-layout.json'), 'utf8'));
// setRooms.js loads its layouts as modules, which only the page can do, so the function is taken out of its text.
const source = fs.readFileSync(new URL('../src/world/setRooms.js', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const start = source.indexOf('function withDoor');
const withDoor = new Function(`return ${source.slice(start, source.indexOf('\n}\n', start) + 2)}`)();
const lobby = withDoor(layout);
const free = (x, z, room = 0.38) => !lobby.colliders.some((c) => x > c.minX - room && x < c.maxX + room && z > c.minZ - room && z < c.maxZ + room);

test('you walk through the revolving door between two of its leaves, without a jump, and stand still at the end', () => {
  let before = comeIn(0);
  for (let time = 0; time <= ARRIVAL_SECONDS[1]; time += 1 / 60) {
    const now = comeIn(time);
    assert.ok(Math.hypot(now.x - before.x, now.z - before.z) < 0.03, `a jump at ${time.toFixed(2)} s`);
    if (now.way !== null) {
      const away = Math.hypot(now.x, now.z - DRUM.z);
      assert.ok(away < DRUM.radius - 0.4 && away > 0.4, 'inside the drum, but not in its axle');
      // The leaves stand at 22 degrees and every quarter turn; you are at `way - 90` as blender counts, and always in the middle between two of them.
      const leaf = ((((22 * Math.PI) / 180 + leavesFor(now.way) - (now.way - Math.PI / 2)) % (Math.PI / 2)) + Math.PI / 2) % (Math.PI / 2);
      assert.ok(Math.abs(leaf - Math.PI / 4) < 1e-6);
    }
    before = now;
  }
  const end = comeIn(ARRIVAL_SECONDS[1]);
  assert.deepEqual([end.x, Number(end.z.toFixed(6)), end.turned, end.done], [0, STANDS_AT, 0, true]);
});

test('the luggage is out of the way, and you stand on the free floor before the door, with the desk before you', () => {
  assert.equal(layout.colliders.length - lobby.colliders.length, 1, 'only the luggage has gone');
  assert.equal(lobby.moving.length, layout.moving.length - 1);
  assert.equal(lobby.door.piece, 'entrance');
  assert.ok(free(lobby.door.x + STANDS_AT, lobby.door.z));
  const desk = lobby.placements.find(({ piece }) => piece === 'desk');
  assert.ok(Math.abs(desk.z - lobby.door.z) < 0.5 && desk.x > lobby.door.x + 10, 'straight ahead');
});

test('the model of the door still has its leaves, and a chain that can be told apart from it', () => {
  const bytes = fs.readFileSync(asset('lobby.glb'));
  const head = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  const door = head.nodes.find(({ name }) => name === 'entrance');
  assert.ok(door.children.some((index) => head.nodes[index].name === 'wings'));
  assert.ok(head.meshes[door.mesh].primitives.some(({ material }) => head.materials[material].name === 'walnut'));
});

test('the fall ends on your feet where every run in the Cellars begins', () => {
  let before = fallIn(0);
  for (let time = 0; time <= ARRIVAL_SECONDS[2]; time += 1 / 60) {
    const now = fallIn(time);
    assert.ok(now.y > 0.5 && now.y < 6 && Math.abs(now.y - before.y) < 0.35, `at ${time.toFixed(2)} s`);
    assert.ok(now.landed || now.y <= before.y + 1e-9, 'down');
    before = now;
  }
  const end = fallIn(ARRIVAL_SECONDS[2]);
  assert.deepEqual([Number(end.y.toFixed(2)), Number(end.z.toFixed(2)), Math.abs(end.pitch), end.done], [1.72, 2.5, 0, true]);
});

/** Just enough of the game for the first room. */
function createGame({ me = 'Ada', mode = 'solo', floor = 1 } = {}) {
  const log = { banners: [], sent: [], sounds: [], welcome: 0 };
  const door = { type: 'door', locked: floor === 1, title: floor === 1 ? 'Locked Door 001' : 'Door C01', desc: '' };
  const room = { roomNum: 0, roomType: 'reception', setting: floor === 1 ? 'lobby' : 'lowerlobby', plan: floor === 1 ? lobby : { placements: [] }, group: new THREE.Group(), origin: new THREE.Vector3(), length: 26, interactables: [door], colliders: [] };
  const sound = new Proxy({}, { get: (_, name) => () => { log.sounds.push(name); } });
  const game = Object.assign(Object.create({ ...puzzleMethods, ...checkoutMethods, ...arrivalMethods }), {
    log, door, floorNow: floor, currentRoomNum: 0, currentRoomData: room, hotelRooms: new Map([[0, room]]), isAlive: true, playerPos: new THREE.Vector3(0, 1.7, -2.5), camera: new THREE.PerspectiveCamera(), screenShake: 0,
    sound, viewmodel: { root: new THREE.Group() }, yaw: 0, pitch: 0,
    multiplayer: { myId: me, myName: me, mode, party: mode === 'solo' ? null : { leader: 'Ada', send: (message, to) => game.net?.(message, to) }, remotePlayers: new Map(), broadcast: (message) => { log.sent.push(message); game.net?.(message); } },
    doorNo: (n) => `00${n}`, reachFor() {}, updateHotelView() {}, errandName: () => me, errandLeader: () => 'Ada', errandState: () => null, ringNews: () => null, roundNews: () => null, restoreRing() {}, restoreErrands() {}, restoreRound() {},
    showBanner: (text) => log.banners.push(text),
  });
  room.group.parent = new THREE.Scene();
  game.setupLobby(room);
  return game;
}
const pass = (game, seconds) => { for (let t = 0; t < seconds; t += 1 / 30) { game.updateArrival(1 / 30); game.updateLobby(1 / 30); } };

test('in the hotel: 4.6 seconds, then the greeting, facing the desk', () => {
  const game = createGame();
  game.startArrival(() => { game.log.welcome += 1; });
  assert.ok(game.camera.position.x < lobby.door.x + 1.4, 'the first picture is taken inside the door');
  pass(game, ARRIVAL_SECONDS[1] - 0.3);
  assert.equal(game.log.welcome, 0);
  pass(game, 0.5);
  assert.deepEqual([game.log.welcome, game.arrival, Number(game.yaw.toFixed(3))], [1, null, -1.571]);
  assert.equal(Number(game.playerPos.x.toFixed(2)), Number((lobby.door.x + STANDS_AT).toFixed(2)));
});

test('any key skips it, and the greeting still comes once', () => {
  for (const floor of [1, 2]) {
    const game = createGame({ floor });
    game.startArrival(() => { game.log.welcome += 1; });
    pass(game, 0.4);
    game.skipArrival();
    game.skipArrival();
    pass(game, 0.2);
    assert.deepEqual([game.log.welcome, game.arrival], [1, null]);
    assert.ok(game.log.sounds.includes('stopArrival'));
  }
});

test('the Cellars begin with a thud, and Door C01 is open; the Back Stairs begin at once', () => {
  const game = createGame({ floor: 2 });
  assert.equal(game.door.locked, false);
  game.startArrival(() => { game.log.welcome += 1; });
  pass(game, ARRIVAL_SECONDS[2] + 0.2);
  assert.deepEqual([game.log.welcome, game.log.sounds.filter((name) => name === 'playSoftLanding').length], [1, 1]);
  assert.match(floorRecord(seedForFloor(5, 2)).words.welcome, /laundry chute/);
  const stairs = createGame({ floor: 3 });
  stairs.startArrival(() => { stairs.log.welcome += 1; });
  assert.deepEqual([stairs.log.welcome, stairs.arrival], [1, null]);
});

test('Door 001 stays bolted until somebody has signed the guest book', () => {
  const game = createGame();
  const { lobby: hall } = game.currentRoomData;
  assert.equal(game.lobbyExit(hall), false);
  assert.match(game.log.banners.at(-1), /guest book/);
  hall.book.onInteract();
  assert.deepEqual(written, ['Ada']);
  assert.equal(hall.book.done, true, 'once is enough');
  assert.equal(game.lobbyExit(hall), false, 'the bolt has not been drawn yet');
  pass(game, 1.5);
  assert.equal(game.log.banners.at(-1).slice(3), BOOK_WORDS.signed);
  assert.deepEqual([game.door.locked, game.door.title], [false, 'Door 001']);
  assert.equal(game.lobbyExit(hall), true);
  assert.ok(game.log.sounds.indexOf('playPen') < game.log.sounds.indexOf('playDeskBell') && game.log.sounds.indexOf('playDeskBell') < game.log.sounds.indexOf('playBoltDrawn'));
});

test('one signature is enough for a party, and somebody who comes later finds the names and the door', () => {
  const ada = createGame({ me: 'Ada', mode: 'host' });
  const ben = createGame({ me: 'Ben', mode: 'client' });
  ada.net = (message) => ben.receivePuzzle(JSON.parse(JSON.stringify(message)), 'Ada');
  ben.net = (message) => ada.receivePuzzle(JSON.parse(JSON.stringify(message)), 'Ben');
  ben.currentRoomData.lobby.book.onInteract();
  pass(ada, 1.5);
  pass(ben, 1.5);
  assert.deepEqual([ada.door.locked, ben.door.locked, ada.currentRoomData.lobby.names, ben.currentRoomData.lobby.names], [false, false, ['Ben'], ['Ben']]);
  ada.currentRoomData.lobby.book.onInteract();
  assert.deepEqual(ben.currentRoomData.lobby.names, ['Ben', 'Ada'], 'the others may sign as well');
  const cleo = createGame({ me: 'Cleo', mode: 'client' });
  cleo.restorePuzzles(JSON.parse(JSON.stringify(ada.puzzleState())), 'Ada');
  assert.deepEqual([cleo.door.locked, cleo.currentRoomData.lobby.names, cleo.log.banners], [false, ['Ben', 'Ada'], []]);
  cleo.restorePuzzles({ book: [{}, 7, null] }, 'Ada');
  assert.deepEqual(cleo.currentRoomData.lobby.names, ['Ben', 'Ada']);
});

test('names are short pieces of text, whatever arrives', () => {
  assert.deepEqual(readNames(['Ada', 5, null, '   ', '<b>x</b>'.repeat(9), ...Array(30).fill('Ben')]).length, 8);
  assert.ok(readNames(['x'.repeat(500)])[0].length <= 24);
  for (const nonsense of [undefined, null, 'Ada', {}, 7]) assert.deepEqual(readNames(nonsense), []);
});
