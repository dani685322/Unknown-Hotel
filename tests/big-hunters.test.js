// The Butler and the Stoker wherever they walk: three quarters of their old pace, and heavy footfalls that shake your view close by.
// And the last door of the hotel and of the Cellars: the fuse box with its levers, the hunter of that floor, and the lift or the coal cage.
// (The switchboard and the sacks of coal wait unused: checkout.test.js, switchboard.test.js and errand-rooms.test.js keep testing them.)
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
const { BUTLER, STOKER, inTheWay } = await import('../src/core/errandRooms.js');
const { HUNTER_SPEED, PACE, STEP_SHAKE, stepJolt } = await import('../src/core/hearing.js');
const { FUSES, POWER_PATROL } = await import('../src/core/puzzles.js');
const { errandIn, errandMethods } = await import('../src/errandMethods.js');
const { puzzleMethods } = await import('../src/puzzleMethods.js');
const { leverMethods } = await import('../src/leverMethods.js');
const { closeUpMethods } = await import('../src/closeUpMethods.js');
const { legacyEntityMethods } = await import('../src/entities/LegacyEntitySystem.js');
const { FLOORS, castOf, sceneOf, seedForFloor } = await import('../src/world/floors.js');
const { createRoomPlan } = await import('../src/world/legacyRoomGeneration.js');

const layoutOf = (file) => JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${file}-layout.json`, import.meta.url), 'utf8'));
const FRAME = 1 / 20;
let clock = 1000;
performance.now = () => clock;
/** A sound engine that only writes down what it was asked to play, with its level. */
const recorder = () => { const heard = []; return { heard, sound: new Proxy({}, { get: (_, name) => (level) => heard.push({ name, level }) }) }; };

test('the Butler and the Stoker walk, come and are called at three quarters of their old pace; what they notice stays their own', () => {
  const old = { BUTLER: { walks: 3.4, comes: 4.6, called: 4.6 }, STOKER: { walks: 3.4, comes: 5.4, called: 5.6 } };
  assert.equal(PACE, 0.75);
  for (const [name, rules] of Object.entries({ BUTLER, STOKER })) for (const [pace, was] of Object.entries(old[name])) assert.ok(Math.abs(rules[pace] - was * PACE) < 1e-9, `${name}.${pace}`);
  assert.deepEqual([BUTLER.notices, BUTLER.loaded, BUTLER.busy, BUTLER.gives, BUTLER.forgets, BUTLER.damage], [6, 9, 3, 3, 2, 35]);
  assert.deepEqual([STOKER.notices, STOKER.loaded, STOKER.busy, STOKER.gives, STOKER.forgets, STOKER.damage], [7, 7, 7, 3, 2, 60]);
  assert.ok(Math.abs(HUNTER_SPEED.round - BUTLER.walks) < 1e-9, 'on his round as fast in every room');
});

/** The dining hall as the game plays it, with the Butler on his round and a player who stands still (and is left alone). */
function diningHall() {
  const { heard, sound } = recorder();
  const plan = layoutOf('dining');
  const game = Object.assign(Object.create({ ...closeUpMethods, ...puzzleMethods, ...errandMethods, ...legacyEntityMethods }), {
    sessionSeed: 1203, currentRoomNum: 37, hp: 100, isAlive: true, isHiding: false, isCrouching: false, godmode: true, mercy: 0, screenShake: 0, heard,
    playerPos: new THREE.Vector3(0, 1.7, -112), camera: new THREE.PerspectiveCamera(), scene: new THREE.Scene(), viewmodel: { root: new THREE.Group() }, sound, moveState: {}, movingGates: [], hotelRooms: new Map(),
    multiplayer: { myId: 'Ada', mode: 'solo', party: null, remotePlayers: new Map(), botId: 'bot', broadcast() {}, decidesMonsters: () => true },
    doorNo: String, nextEntityId: (kind) => `${kind}-1`, updateHUD() {}, reachFor() {}, showBanner() {}, ringNews: () => null, restoreRing() {}, disposeEntityMesh() {},
  });
  const room = { roomNum: 37, roomType: 'dining', setting: 'dining', plan: { ...plan, wardrobes: [], placements: plan.placements.filter((spot) => !inTheWay(spot)) }, group: new THREE.Group(), origin: new THREE.Vector3(0, 0, -100), interactables: [{ type: 'door', locked: true, title: '', desc: '' }], colliders: [] };
  game.setupErrands(room);
  game.currentRoomData = room;
  game.enterErrands(room);
  return game;
}

test('in the dining hall every footfall of the Butler shakes your view and thuds within 12 m, harder the closer, and he keeps to his slower pace', () => {
  const game = diningHall();
  const butler = game.figureEntity;
  assert.ok(butler?.errands, 'the Butler of the dining hall');
  const felt = [];
  const steps = game.heard;
  let fastest = 0;
  for (let t = 0; t < 40; t += FRAME) {
    clock += FRAME * 1000;
    const before = butler.mesh.position.clone();
    const thuds = steps.length;
    game.screenShake = Math.max(0, game.screenShake - FRAME * 0.9);
    game.updateErrands(FRAME);
    fastest = Math.max(fastest, Math.hypot(butler.mesh.position.x - before.x, butler.mesh.position.z - before.z) / FRAME);
    for (const { name, level } of steps.slice(thuds)) if (name === 'playHunterStep') felt.push({ level, away: Math.hypot(butler.mesh.position.x - game.playerPos.x, butler.mesh.position.z - game.playerPos.z), shake: game.screenShake });
  }
  assert.ok(fastest <= BUTLER.walks + 1e-6, `never faster than ${BUTLER.walks} m/s on his round: ${fastest.toFixed(2)}`);
  assert.ok(felt.length >= 8, `${felt.length} footfalls felt in 40 s`);
  for (const { level, away, shake } of felt) {
    assert.ok(away < STEP_SHAKE.reach, `felt ${away.toFixed(1)} m away`);
    assert.ok(Math.abs(level - stepJolt(away) / STEP_SHAKE.strongest) < 0.05, 'as loud as it is near');
    assert.ok(shake > 0 && shake <= STEP_SHAKE.strongest);
  }
  const near = felt.filter(({ away }) => away < 5).map(({ level }) => level);
  const far = felt.filter(({ away }) => away > 8).map(({ level }) => level);
  if (near.length && far.length) assert.ok(Math.min(...near) > Math.max(...far), 'the closer, the harder');
});

test('a step is walked, not jumped: a word from the leader that puts him somewhere else is no footfall', () => {
  const { heard, sound } = recorder();
  const game = Object.assign(Object.create(legacyEntityMethods), { playerPos: new THREE.Vector3(0, 1.7, 0), screenShake: 0, sound });
  const staff = { mesh: new THREE.Group() };
  staff.mesh.position.set(0, 0, -3);
  game.hunterFootfall(staff, 6, FRAME);
  assert.equal(heard.length, 0);
  assert.equal(staff.stepClock, 0);
  for (let i = 0; i < 30; i++) game.hunterFootfall(staff, 0.15, FRAME);
  assert.ok(heard.length >= 2 && game.screenShake > 0);
});

test('the last door of the hotel is the Power House with its lift and of the Cellars the Winding House with its cage; neither has its old task', () => {
  const hotel = seedForFloor(1203, 1);
  const below = seedForFloor(1203, 2);
  assert.deepEqual([sceneOf('finale', hotel), sceneOf('finale', below)], ['finale', 'winder']);
  assert.deepEqual([castOf('figure', hotel), castOf('figure', below)], ['figure', 'stoker'], 'the Butler above, the Stoker below');
  const plan = createRoomPlan(100, hotel);
  assert.deepEqual([plan.roomType, plan.width, plan.length, plan.height], ['finale', 22, 28, 8]);
  assert.match(FLOORS[1].fixed[100].subtitle, /Six in the Morning/, 'the clock still says six');
  assert.equal(errandIn('winder'), 'winding', 'the sacks of coal are kept for later');
  const game = fs.readFileSync(new URL('../src/legacyGame.js', import.meta.url), 'utf8');
  assert.match(game, /if \(errandIn\(setting\) && roomType !== 'finale'\) this\.setupErrands\(roomObj\);/, 'but the game does not set them up at the last door');
  assert.match(game, /if \(roomType === 'finale'\) this\.setupPowerHouse\(/);
});

/** A player at the last door of a floor, with the real fuse box, the board and the hunter. */
function powerHouse(floor) {
  const { heard, sound } = recorder();
  const plan = floor === 2 ? layoutOf('winder') : layoutOf('exit');
  const origin = new THREE.Vector3(0, 0, -1700);
  const room = { roomNum: 100, roomType: 'finale', setting: floor === 2 ? 'winder' : 'finale', plan, origin, width: 22, length: 28, roomLights: [], colliders: [], interactables: [] };
  const game = Object.assign(Object.create({ ...legacyEntityMethods, ...puzzleMethods, ...leverMethods }), {
    heard, sound, sent: [], floorNow: floor, sessionSeed: seedForFloor(1203, floor), currentRoomNum: 100, currentRoomData: room, isAlive: true, isHiding: false, isCrouching: false, godmode: true, lockView: null, screenShake: 0,
    playerPos: new THREE.Vector3(0, 1.7, origin.z - 3), camHeight: 1.72, yaw: 0, pitch: 0, camera: new THREE.PerspectiveCamera(75, 16 / 9, 0.05, 100), scene: new THREE.Scene(),
    moveState: { forward: false, backward: false, left: false, right: false }, movingGates: [], hotelRooms: new Map([[100, room]]), interactables: room.interactables,
    multiplayer: { botId: 'bot', remotePlayers: new Map(), broadcast(message) { game.sent.push(message); } },
    showBanner() {}, updateHUD() {}, reachFor() {}, nextEntityId: (kind) => `${kind}-1`,
  });
  const cage = floor === 2 ? { frame: new THREE.Group(), pivot: new THREE.Group() } : null;
  room.lift = cage;
  game.setupPowerHouse(new THREE.Group(), origin, room.interactables, () => {}, () => 0.4, plan, cage);
  return game;
}
const wait = (game, seconds) => { for (let t = 0; t < seconds; t += FRAME) game.updatePuzzles(FRAME); };
const throwIt = (game) => {
  for (let i = 0; i < FUSES; i++) game.takeFuse(i);
  game.useFuseBox();
  wait(game, 5);
  for (let i = 0; i < 4; i++) game.useLever(i);
  wait(game, 1);
  game.useLever('main');
};

test('the Butler hunts in the Power House and the Stoker in the Winding House, each on a round of his room', () => {
  for (const [floor, kind, round] of [[1, 'figure', POWER_PATROL], [2, 'stoker', layoutOf('winder').patrol]]) {
    const game = powerHouse(floor);
    game.spawnHunter();
    const hunter = game.figureEntity;
    assert.equal(hunter.kind, kind);
    assert.equal(hunter.errands, undefined, 'not one of the carrying rooms');
    const metres = (value) => Math.round(value * 1000) / 1000;
    assert.deepEqual(hunter.patrol.map(({ x, z }) => [metres(x), metres(z - game.currentRoomData.origin.z)]), round.map(({ x, z }) => [x, z]));
    assert.equal(game.hunterName(true), floor === 2 ? 'The Stoker' : 'The Butler');
    game.spawnHunter();
    assert.equal(game.figureEntity, hunter, 'only one of him');
    hunter.heard = { x: 0, z: 0, kind: 'steps', there: false, listened: 0 };
    game.playerPos.set(6, 1.7, game.currentRoomData.origin.z - 25);
    game.keepHunterClear();
    assert.equal(hunter.heard, null, 'after a fall he has forgotten you');
    const far = Math.hypot(hunter.mesh.position.x - 6, hunter.mesh.position.z - game.playerPos.z);
    assert.ok(hunter.patrol.every(({ x, z }) => Math.hypot(x - 6, z - game.playerPos.z) <= far + 1e-9), 'and walks on from the far end of his round');
  }
  const elsewhere = powerHouse(1);
  elsewhere.currentRoomData = { ...elsewhere.currentRoomData, roomType: 'standard' };
  elsewhere.spawnHunter();
  assert.equal(elsewhere.figureEntity, undefined, 'nobody hunts like this in other rooms');
});

test('in the library he cannot see you: crouched, you are only found when he walks into you', () => {
  const origin = new THREE.Vector3(0, 0, -900);
  const caught = (away, crouching) => {
    const game = powerHouse(1);
    game.currentRoomData = { roomType: 'library', errands: { kind: 'library' }, plan: layoutOf('library'), origin, width: 34, length: 46, colliders: [] };
    const hits = [];
    Object.assign(game, { godmode: false, isCrouching: crouching, damagePlayer: () => hits.push(1), triggerJumpscareVisual() {}, tryCrucifixBanish: () => false, walkFigure: () => false });
    game.playerPos.set(0, 1.7, origin.z - 1);
    game.spawnHunter();
    game.figureEntity.mesh.position.set(0, 0, origin.z - 1 - away);
    game.updateHunter(1 / 60);
    return hits.length > 0;
  };
  assert.deepEqual([caught(1, false), caught(1, true), caught(0.5, true)], [true, false, true]);
});

test('in a party the leader says where the library’s Butler is, and a follower walks him there, never jumps him', () => {
  const origin = new THREE.Vector3(0, 0, -900);
  const game = powerHouse(1);
  game.currentRoomData = { roomNum: 85, roomType: 'library', errands: { kind: 'library', origin, roomNum: 85 }, plan: layoutOf('library'), origin, width: 34, length: 46, colliders: [] };
  game.playerPos.set(0, 1.7, origin.z - 1);
  Object.assign(game, { errandLeader: () => 'ann', errandName: () => 'bob' });
  game.multiplayer = { ...game.multiplayer, mode: 'client', party: { leader: 'ann' }, remotePlayers: new Map() };
  game.spawnHunter();
  const hunter = game.figureEntity;
  const from = hunter.mesh.position.clone();
  errandMethods.hearHunter.call(game, { x: 0, z: -10, next: 2 }, 'eve');
  assert.equal(hunter.told, undefined, 'only the leader is believed');
  errandMethods.hearHunter.call(game, { x: from.x - origin.x, z: from.z - origin.z + 6, next: 2 }, 'ann');
  const walked = [];
  Object.assign(game, { walkFigure: (f, target, speed) => { walked.push([Math.round(target.x), Math.round(target.z), speed > 0]); return false; } });
  game.updateHunter(1 / 60);
  assert.deepEqual(walked, [[Math.round(from.x), Math.round(from.z + 6), true]]);
  assert.ok(hunter.mesh.position.distanceTo(from) < 0.01, 'walked there, not put there');
  assert.equal(hunter.next, 2);
});

test('he hunts in the library as well, starting at the far end of his round from you', () => {
  const plan = layoutOf('library');
  const game = powerHouse(1);
  const origin = new THREE.Vector3(0, 0, -900);
  game.currentRoomData = { roomNum: 85, roomType: 'library', errands: { kind: 'library' }, plan, origin, width: 34, length: 46, colliders: [] };
  game.playerPos.set(0, 1.7, origin.z - 1);
  game.spawnHunter();
  const hunter = game.figureEntity;
  assert.equal(hunter.kind, 'hush', 'the library has a hunter of its own');
  assert.equal(game.hunterName(true), 'The Hush');
  const far = Math.hypot(hunter.mesh.position.x, hunter.mesh.position.z - (origin.z - 1));
  assert.ok(hunter.patrol.every(({ x, z }) => Math.hypot(x, z - (origin.z - 1)) <= far + 1e-9) && far > 30, `${far}`);
});

test('the cage of the Winding House hangs far below until the main lever, and comes up in the five seconds the lift takes', () => {
  const game = powerHouse(2);
  const { cage } = game.fuses;
  assert.equal(cage.frame.position.y, -9);
  assert.equal(game.liftWord(), 'cage');
  assert.equal(game.liftReady(), false);
  throwIt(game);
  assert.equal(game.fuses.on, true);
  wait(game, 2.5);
  assert.ok(cage.frame.position.y > -9 && cage.frame.position.y < 0, `half way: ${cage.frame.position.y}`);
  assert.equal(game.liftReady(), false, 'not before it is there');
  wait(game, 2.7);
  assert.equal(cage.frame.position.y, 0);
  assert.equal(game.liftReady(), true);
  assert.ok(game.heard.some(({ name }) => name === 'playLiftBell'));
  const hotel = powerHouse(1);
  assert.equal(hotel.fuses.cage, null, 'the hotel\'s lift stands where it stands');
  assert.equal(hotel.liftWord(), 'lift');
});

test('who comes later, or back to a saved run, finds the fuses and levers as they were, without a sound for each fuse', () => {
  const first = powerHouse(1);
  for (const i of [0, 3]) first.takeFuse(i);
  const saved = JSON.parse(JSON.stringify({ puzzles: first.puzzleState(), fuses: first.fuseState() }));
  assert.deepEqual(saved.puzzles.fuses, saved.fuses);
  const late = powerHouse(1);
  late.restorePuzzles(saved.puzzles);
  assert.deepEqual([...late.fuses.taken], [0, 3]);
  assert.equal(late.heard.filter(({ name }) => name === 'playPickupChime').length, 0);
  assert.equal(late.sent.length, 0, 'and tells nobody');
  throwIt(first);
  const later = powerHouse(1);
  later.restoreFuses(first.fuseState());
  assert.equal(later.fuses.on, true);
  assert.ok(later.fuses.liftIn > 0 && later.fuses.liftIn <= 5);
  const nowhere = powerHouse(1);
  nowhere.currentRoomData = { ...nowhere.currentRoomData, roomType: 'standard' };
  assert.equal(nowhere.fuseState(), null);
  nowhere.restoreFuses(first.fuseState());
  assert.equal(nowhere.fuses.on, false, 'only in the last room');
});

test('a follower’s hunter waits where the leader has him instead of walking off and back', () => {
  const origin = new THREE.Vector3(0, 0, -900);
  const game = powerHouse(1);
  game.currentRoomData = { roomNum: 50, roomType: 'library', errands: { kind: 'library', origin, roomNum: 50 }, plan: layoutOf('library'), origin, width: 34, length: 46, colliders: [] };
  game.playerPos.set(0, 1.7, origin.z - 1);
  Object.assign(game, { errandLeader: () => 'ann', errandName: () => 'bob', isCrouching: true });
  game.multiplayer = { ...game.multiplayer, mode: 'client', party: { leader: 'ann' }, remotePlayers: new Map() };
  game.spawnHunter();
  const hunter = game.figureEntity;
  hunter.mesh.position.set(0, 0, origin.z - 20);
  errandMethods.hearHunter.call(game, { x: 0.6, z: -20, next: 1 }, 'ann');
  for (let i = 0; i < 90; i++) game.updateHunter(1 / 60);
  const where = () => [hunter.mesh.position.x, hunter.mesh.position.z];
  const stood = where();
  assert.ok(Math.hypot(stood[0] - 0.6, stood[1] - (origin.z - 20)) < 0.1, 'he is where the leader has him');
  game.updateHunter(1 / 60);
  assert.deepEqual(where(), stood, 'and stays there');
});

test('in a party the leader tells where the hunter is five times a second, and a follower’s own footsteps do not steer its hunter', () => {
  const origin = new THREE.Vector3(0, 0, -900);
  const library = () => ({ roomNum: 50, roomType: 'library', errands: { kind: 'library', origin, roomNum: 50 }, plan: layoutOf('library'), origin, width: 34, length: 46, colliders: [] });
  const leader = powerHouse(1);
  Object.assign(leader, { currentRoomData: library(), currentRoomNum: 50, errandName: () => 'ann' });
  leader.multiplayer = { ...leader.multiplayer, mode: 'host', party: { leader: 'ann' }, remotePlayers: new Map() };
  leader.spawnHunter();
  for (let i = 0; i < 60; i++) leader.updateHunter(1 / 60);
  const told = leader.sent.filter((message) => message.what === 'hunter');
  assert.ok(told.length >= 5 && told.length <= 6, `${told.length} words in a second`);
  assert.equal(told.at(-1).room, 50);

  const follower = powerHouse(1);
  Object.assign(follower, { currentRoomData: library(), currentRoomNum: 50, errandLeader: () => 'ann', errandName: () => 'bob', moveState: { forward: true } });
  follower.multiplayer = { ...follower.multiplayer, mode: 'client', party: { leader: 'ann' }, remotePlayers: new Map() };
  follower.playerPos.set(0, 1.7, origin.z - 1);
  follower.spawnHunter();
  follower.figureEntity.mesh.position.set(0, 0, origin.z - 12);
  errandMethods.hearHunter.call(follower, { x: 0, z: -18, mode: 'prowl' }, 'ann');
  for (let i = 0; i < 30; i++) follower.updateHunter(1 / 60);
  assert.equal(follower.figureEntity.heard ?? null, null, 'it does not come for this player');
  assert.ok(follower.figureEntity.mesh.position.z < origin.z - 12.5, 'it goes where the leader has it');
});
