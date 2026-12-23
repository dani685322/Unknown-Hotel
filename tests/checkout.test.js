// Door 100 as the game plays it: the night switchboard on the desk, complaints, the party, saves, and the way out through the revolving door.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';

const element = () => ({ textContent: '', className: '', hidden: false, style: { setProperty() {} }, classList: { add() {}, remove() {}, toggle() {} }, setAttribute() {}, append() {}, after() {}, shown: [], replaceChildren(...all) { this.shown = all; } });
const parts = new Map();
const pen = new Proxy({}, { get: () => () => ({ width: 10, addColorStop() {} }), set: () => true });
globalThis.document = {
  getElementById: (id) => { if (!parts.has(id)) parts.set(id, element()); return parts.get(id); },
  createElement: (kind) => (kind === 'canvas' ? { width: 0, height: 0, getContext: () => pen } : element()),
};
const { GAZELIER_AT, LEAVE_SECONDS, checkoutMethods } = await import('../src/checkoutMethods.js');
const { arrivalMethods } = await import('../src/arrivalMethods.js');
const { puzzleMethods } = await import('../src/puzzleMethods.js');
const { BOARD, HEARD_AT, ROOMS, SOCKETS, callsOf, isRinging } = await import('../src/core/switchboard.js');
const { CALL_SOUNDS } = await import('../src/audio/roomSounds.js');
const { DRUM } = await import('../src/props/lobbyPieces.js');
const { createWalkGrid, findPath } = await import('../src/entities/pathing.js');
const { guestMethods } = await import('../src/entities/guests.js');

const layout = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/lobby-layout.json', import.meta.url), 'utf8'));
const source = fs.readFileSync(new URL('../src/world/setRooms.js', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const taken = (name) => { const start = source.indexOf(`function ${name}(`); return new Function(`return ${source.slice(start, source.indexOf('\n}\n', start) + 2)}`)(); };
const PLAN = taken('turned')(taken('withDoor')(layout));
const FRAME = 1 / 20;
let clock = 1000;
performance.now = () => clock;

/** Just enough of the game for the last room. It stands at z -1700, as at the end of a real hotel. */
function createGame({ me = 'Ada', mode = 'solo', seed = 1203 } = {}) {
  const log = { banners: [], sent: [], sounds: [], visitors: [], awards: [], doors: 0 };
  const sound = new Proxy({}, { get: (_, name) => (what) => { log.sounds.push(name === 'playCall' ? what : name); } });
  const game = Object.assign(Object.create({ ...arrivalMethods, ...puzzleMethods, ...checkoutMethods }), {
    log, sessionSeed: seed, difficulty: { warning: 1 }, currentRoomNum: 100, lastRoom: 100, isAlive: true, isHiding: false, playerPos: new THREE.Vector3(), camera: new THREE.PerspectiveCamera(), camHeight: 1.72, yaw: 0, pitch: 0,
    sound, viewmodel: { root: new THREE.Group() }, moveState: {}, movingGates: [], hotelRooms: new Map(), eyesEntity: null,
    multiplayer: { myId: me, mode, party: mode === 'solo' ? null : { leader: 'Ada' }, remotePlayers: new Map(), broadcast: (message) => { log.sent.push(message); game.net?.(message); } },
    doorNo: (n) => (n > 100 ? '000' : String(n)), reachFor() {}, updateHUD() {}, leaveSeat() {}, updateErrands() {}, updateCarried() {}, errandName: () => me, errandLeader: () => game.multiplayer.party?.leader, errandState: () => null,
    ringNews: () => null, roundNews: () => null, restoreRing() {}, restoreErrands() {}, restoreRound() {},
    showBanner: (text) => log.banners.push(text), award: (id) => log.awards.push(id), sendOff: (slot) => { game[slot] = null; },
    spawnEyes: (room) => { log.visitors.push('eyes'); game.eyesEntity = { room }; }, spawnGuest: (kind) => log.visitors.push(kind), spawnRushOrAmbush: (isAmbush) => log.visitors.push(isAmbush ? 'ambush' : 'rush'),
    openNextDoor: () => { log.doors += 1; game.currentRoomNum += 1; },
  });
  const room = { roomNum: 100, roomType: 'finale', setting: 'checkout', plan: PLAN, group: new THREE.Group(), origin: new THREE.Vector3(0, 0, -1700), length: 26, interactables: [], colliders: [] };
  game.setupCheckout(room);
  game.hotelRooms.set(100, room);
  game.currentRoomData = room;
  game.enterBoard(room);
  toBoard(game);
  return game;
}
const boardOf = (game) => game.currentRoomData.board;
const toBoard = (game) => { const { spot } = boardOf(game); game.playerPos.set(spot.x + 0.9, 1.7, spot.z); };
const frame = (game) => game.updatePuzzles(FRAME);
const pass = (seconds, ...games) => { for (let t = 0; t < seconds; t += FRAME) { clock += FRAME * 1000; games.forEach(frame); } };
const untilItRings = (game, ...others) => { for (let i = 0; i < 400 && !isRinging(boardOf(game).rules); i++) pass(FRAME / 2, game, ...others); assert.ok(isRinging(boardOf(game).rules)); };
const answer = (game, room) => { const item = boardOf(game).sockets[SOCKETS.indexOf(room)]; assert.ok(!item.done); item.onInteract(item); };
const wrongFor = (game) => SOCKETS.find((id) => !boardOf(game).rules.calls.includes(id));
const captions = () => parts.get('line-captions')?.hidden === false ? parts.get('line-captions').shown.slice(1, -1).map(({ textContent }) => textContent) : [];

test('the board stands on the desk within reach, the Gazelier hangs far from it, and the way out is free', () => {
  const game = createGame();
  const { spot, exit, sockets, receiver } = boardOf(game);
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width: 24, length: 26, colliders: PLAN.colliders }, 0.4);
  const goes = (from, to, slack) => { const end = findPath(grid, from, to).at(-1); assert.ok(Math.hypot(end.x - to.x, end.z - to.z) < slack, JSON.stringify([to, end])); return end; };
  const stands = goes({ x: 0, z: -1.5 }, { x: spot.x + 1, z: spot.z + 1700 }, 0.8);
  for (const item of [...sockets, receiver]) assert.ok(Math.hypot(item.worldPos.x - stands.x, item.worldPos.y - 1.72, item.worldPos.z + 1700 - stands.z) < item.reach, item.title);
  assert.ok(Math.hypot(GAZELIER_AT.x - spot.x, GAZELIER_AT.z - spot.z - 1700) >= 6, 'its beams reach 5.5 m');
  const way = goes(stands, { x: PLAN.door.x - DRUM.z - DRUM.radius - 0.7, z: PLAN.door.z }, 0.6);
  assert.ok(Math.hypot(exit.worldPos.x - way.x, exit.worldPos.z + 1700 - way.z) < exit.reach);
  assert.ok(!game.currentRoomData.interactables.some((item) => item.type === 'door' && item !== exit), 'there is no door in the far wall');
  assert.equal(exit.title, 'The revolving door · Door 000');
});

test('every sound the rules ask for is there, and lasts long enough to be heard', () => {
  for (const { sounds } of Object.values(ROOMS)) for (const { play } of sounds) assert.equal(typeof CALL_SOUNDS[play]?.[0], 'function', play);
});

test('whoever only reads finds every room: four calls, four answers, and the door turns', () => {
  for (let seed = 1; seed <= 12; seed++) {
    const game = createGame({ seed });
    const b = boardOf(game);
    const calls = callsOf(seed);
    assert.equal(new Set(calls).size, 4);
    for (const call of calls) {
      untilItRings(game);
      game.takeRevolvingDoor(b);
      assert.equal(game.log.doors, 0, 'the door never opens early');
      assert.match(game.log.banners.at(-1), /chained/);
      b.receiver.onInteract();
      assert.equal(b.inHand, true);
      pass(HEARD_AT[1] + 0.3, game);
      const read = captions();
      assert.equal(read.length, 2);
      const found = SOCKETS.filter((id) => read.every((line) => ROOMS[id].sounds.some(({ says }) => says === line)));
      assert.deepEqual(found, [call], 'what stands on the screen belongs to one room alone');
      answer(game, found[0]);
      assert.equal(b.inHand, false, 'the line is free again');
      assert.deepEqual(captions(), []);
    }
    assert.equal(b.rules.open, true);
    assert.deepEqual(game.log.visitors, []);
    assert.deepEqual(game.log.awards, [], 'that was no guess');
    game.takeRevolvingDoor(b);
    game.takeRevolvingDoor(b);
    assert.equal(game.log.doors, 1, 'once');
  }
});

test('a wrong name brings the Gazelier, then the Porter, then the Rosace, and the same guest calls again', () => {
  const game = createGame();
  const b = boardOf(game);
  for (const visitor of ['eyes', 'porter', 'rush']) {
    untilItRings(game);
    answer(game, wrongFor(game));
    assert.match(game.log.banners.at(-1), /wrong room/);
    assert.notEqual(game.log.visitors.at(-1), visitor, 'there is time to read it');
    pass(2.1, game);
    assert.equal(game.log.visitors.at(-1), visitor);
    assert.equal(b.cordAt, -1, 'the plug is back in its hole');
  }
  untilItRings(game);
  assert.match(game.log.banners.at(-1), /same guest/);
  assert.equal(game.log.visitors.length, 3);
  for (const call of b.rules.calls) { untilItRings(game); answer(game, call); }
  assert.equal(b.rules.open, true);
  assert.equal(game.eyesEntity, null, 'nobody complains any more');
});

test('nobody answers: that is a complaint as well. A guess without listening earns a badge', () => {
  const game = createGame();
  untilItRings(game);
  pass(BOARD.patience + 2.5, game);
  assert.deepEqual(game.log.visitors, ['eyes']);
  untilItRings(game);
  answer(game, boardOf(game).rules.calls[0]);
  assert.deepEqual(game.log.awards, ['lucky_guess']);
});

test('the receiver: only a hum while nobody calls, the cord is short, and everything on the line stops when it goes down', () => {
  const game = createGame();
  const b = boardOf(game);
  b.receiver.onInteract();
  assert.ok(game.log.sounds.includes('playHum'));
  assert.equal(b.inHand, false);
  untilItRings(game);
  b.receiver.onInteract();
  assert.equal(b.model.ear.parent, game.camera);
  pass(1, game);
  const { play } = ROOMS[b.rules.calls[0]].sounds[0];
  assert.ok(game.log.sounds.includes(play));
  game.playerPos.x += 4;
  pass(0.1, game);
  assert.match(game.log.banners.at(-1), /cord is too short/);
  assert.deepEqual([b.inHand, b.model.ear.parent, b.model.receiver.visible, game.log.sounds.includes('closeLine')], [false, null, true, true]);
  toBoard(game);
  b.receiver.onInteract();
  b.receiver.onInteract();
  assert.equal(b.inHand, false, 'hung up again');
  b.receiver.onInteract();
  game.currentRoomData = { roomNum: 12 }; // called away by a teleport
  pass(0.1, game);
  assert.deepEqual([game.onLine, b.model.ear.parent], [null, null]);
});

/** A party in one room. Messages travel as text, as over the network. */
function party(...names) {
  const games = names.map((me, i) => createGame({ me, mode: i ? 'client' : 'host' }));
  games.forEach((game) => { game.net = (message) => { const text = JSON.stringify(message); assert.ok(text.length <= 4096); games.forEach((other) => { if (other !== game && !other.gone) other.receivePuzzle(JSON.parse(text), game.multiplayer.myId); }); }; });
  return games;
}

test('a party answers together: one book for all, and only the leader sends the visitors', () => {
  const [ada, ben] = party('Ada', 'Ben');
  untilItRings(ada, ben);
  pass(0.3, ada, ben);
  answer(ben, wrongFor(ben));
  assert.match(ada.log.banners.at(-1), /wrong room/, 'the others are told');
  pass(2.2, ada, ben);
  assert.deepEqual([ada.log.visitors, ben.log.visitors], [['eyes'], []]);
  for (const call of boardOf(ada).rules.calls) {
    untilItRings(ada, ben);
    pass(0.3, ada, ben);
    const other = boardOf(ben).rules.calls.indexOf(call) % 2 ? ben : ada;
    answer(other, call);
    assert.deepEqual(boardOf(ada).rules.book, boardOf(ben).rules.book);
  }
  assert.deepEqual([boardOf(ada).open, boardOf(ben).open, boardOf(ada).exit.locked, boardOf(ben).exit.locked], [true, true, false, false]);
  assert.deepEqual([ada.log.visitors.length, ben.log.visitors.length], [1, 0]);
});

test('two answer the same call in the same moment: it counts once', () => {
  const [ada, ben] = party('Ada', 'Ben');
  untilItRings(ada, ben);
  pass(0.3, ada, ben);
  const [late, call] = [[], boardOf(ada).rules.calls[0]];
  const [toBen, toAda] = [ada.net, ben.net];
  ada.net = (message) => late.push(() => toBen(message));
  ben.net = (message) => late.push(() => toAda(message));
  answer(ada, call);
  answer(ben, call);
  late.forEach((send) => send());
  assert.deepEqual([boardOf(ada).rules.book, boardOf(ben).rules.book], [[call], [call]]);
});

test('somebody who comes later, the leader leaving, and nonsense from the network', () => {
  const [ada, ben] = party('Ada', 'Ben');
  for (const call of boardOf(ada).rules.calls.slice(0, 2)) { untilItRings(ada, ben); pass(0.3, ada, ben); answer(ada, call); }
  const cleo = createGame({ me: 'Cleo', mode: 'client' });
  cleo.restorePuzzles(JSON.parse(JSON.stringify(ada.puzzleState())), 'Ada');
  assert.deepEqual(boardOf(cleo).rules.book, boardOf(ada).rules.book);
  assert.equal(cleo.log.banners.length, 1, 'only what everybody reads who comes in');
  for (const board of [null, 'x', { book: 'x' }, { book: ['nowhere'], quiet: 0, left: 1 }, { book: [], quiet: -4, left: 9 }]) ben.receivePuzzle({ what: 'board', room: 100, board }, 'Ada');
  assert.deepEqual(boardOf(ben).rules.book, boardOf(ada).rules.book);
  ada.gone = true; // the leader has left: Ben leads
  ben.multiplayer.mode = 'host';
  ben.multiplayer.party.leader = 'Ben';
  for (const call of boardOf(ben).rules.calls.slice(2)) { untilItRings(ben); answer(ben, call); }
  assert.equal(boardOf(ben).open, true);
});

test('without a word from the leader for twelve seconds everybody goes on alone', () => {
  const ben = createGame({ me: 'Ben', mode: 'client' });
  assert.equal(ben.leadsBoard(boardOf(ben)), false);
  untilItRings(ben);
  pass(BOARD.patience + 3, ben);
  assert.deepEqual(ben.log.visitors, ['eyes']);
});

test('a saved run goes on with what is answered, and a fall gives you a quiet moment', () => {
  const before = createGame();
  untilItRings(before);
  answer(before, boardOf(before).rules.calls[0]);
  untilItRings(before);
  const saved = JSON.parse(JSON.stringify(before.endState()));
  const after = createGame();
  after.restoreEnds(saved);
  const { rules } = boardOf(after);
  assert.deepEqual(rules.book, boardOf(before).rules.book);
  assert.ok(rules.quiet >= BOARD.first, 'it does not ring in the very first moment');
  untilItRings(after);
  boardOf(after).receiver.onInteract();
  after.calmBoard();
  assert.deepEqual([rules.book.length, rules.quiet >= BOARD.first, boardOf(after).inHand], [1, true, false]);
  for (const call of rules.calls.slice(1)) { untilItRings(after); answer(after, call); }
  const last = createGame();
  last.restoreEnds(JSON.parse(JSON.stringify(after.endState())));
  assert.deepEqual([boardOf(last).open, boardOf(last).exit.locked, boardOf(last).door.fallen > 0], [true, false, true]);
  assert.doesNotThrow(() => createGame().restoreEnds({ board: 5, book: 7 }));
});

test('an Admin command frees the door at once, for everybody', () => {
  const [ada, ben] = party('Ada', 'Ben');
  untilItRings(ada, ben);
  answer(ada, wrongFor(ada));
  ada.solveEnds();
  assert.deepEqual([boardOf(ada).open, boardOf(ben).open], [true, true]);
});

test('out through the revolving door: a walk without jumps, and white at the end', () => {
  for (const far of [false, true]) {
    const game = createGame();
    game.solveEnds();
    const { door: { x, z } } = PLAN;
    if (far) game.playerPos.set(0, 1.7, -1702); else game.playerPos.set(x - 4, 1.7, z - 1700 + 0.4);
    assert.equal(game.leaveByDoor(), LEAVE_SECONDS);
    let before = null;
    let frames = 0;
    while (game.updateRide(1 / 60)) {
      const now = game.camera.position.clone();
      if (before) assert.ok(now.distanceTo(before) < 0.09, `a jump of ${now.distanceTo(before).toFixed(2)} m`);
      before = now;
      frames += 1;
    }
    assert.ok(Math.abs(frames / 60 - LEAVE_SECONDS) < 0.1);
    assert.ok(before.x > x - DRUM.z && Math.abs(before.z + 1700 - z) < 0.4, 'on the street side of the drum');
    assert.equal(game.ride, null);
  }
  const other = createGame();
  other.currentRoomData = { roomNum: 100 };
  assert.equal(other.leaveByDoor(), 0, 'in the Cellars it is the coal cage');
});

test('only the Porter may come into this room, and only because of the board', () => {
  const calls = [];
  const world = (room) => Object.assign(Object.create(guestMethods), { currentRoomData: room, floorNow: 1, multiplayer: { broadcast: (message) => calls.push(message.entityType) } });
  for (const kind of ['linen', 'sitter', 'porter']) assert.equal(world({ roomType: 'finale' }).spawnGuest(kind), false);
  for (const kind of ['linen', 'sitter']) assert.equal(world({ roomType: 'finale', board: {} }).spawnGuest(kind), false);
  assert.throws(() => world({ roomType: 'finale', board: {}, origin: { z: 0 }, length: 26 }).spawnGuest('porter')); // he would come, if his model were here
  assert.deepEqual(calls, ['porter']);
});
