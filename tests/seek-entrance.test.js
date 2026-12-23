// The Long Way Round, connected to the game: the master key, the three doors, the ring, the party and saved runs. The rules themselves are in key-ring.test.js.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';
import { keyRingMethods } from '../src/entities/seekEntrance.js';
import { RING, RING_WORDS } from '../src/entities/keyRing.js';
import { CHASE_STAMINA } from '../src/entities/chase.js';
import { createWalkGrid, findPath, walkPath } from '../src/entities/pathing.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { placeOf, seedForFloor } from '../src/world/floors.js';

const pen = new Proxy({}, { get: (_, name) => (name === 'createRadialGradient' ? () => ({ addColorStop() {} }) : () => {}), set: () => true });
globalThis.document = { getElementById: () => ({ classList: { add() {}, remove() {}, toggle() {} } }), createElement: () => ({ getContext: () => pen }) };
const clock = { ms: 1000 };
Object.defineProperty(performance, 'now', { value: () => clock.ms, configurable: true });

const plan = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/seek-layout.json', import.meta.url), 'utf8'));
const { width, length } = plan.size;
const START = -1500; // where the hall begins in the hotel
const HALL = placeOf('seek', 1);
const methods = { ...legacyEntityMethods, ...keyRingMethods };

/** Just enough of the game to walk through this one hall, alone or in a party. */
function guest({ id = 'me', party = null, x = 0.3, z = -8.2 } = {}) {
  const log = { banners: [], sounds: [], hits: [], sent: [], doors: 0 };
  const origin = new THREE.Vector3(0, 0, START);
  const door = { type: 'door', title: 'Door 061', desc: 'Open', onInteract: () => { log.doors += 1; } };
  const room = { roomNum: HALL, roomType: 'seek', plan, group: new THREE.Group(), origin, width, length, interactables: [door], colliders: plan.colliders.map((c) => ({ ...c, minZ: c.minZ + START, maxZ: c.maxZ + START })) };
  const game = Object.assign(Object.create(methods), {
    log, room, door, isAlive: true, godmode: false, mercy: 0, sessionSeed: 1, currentRoomNum: HALL, currentRoomData: room, firstOpenRoom: HALL, lastEntityRoom: -10, hp: 100, yaw: 0.4, pitch: 0.1, screenShake: 0, signUp: 0,
    hotelRooms: new Map([[HALL, room]]), hotel: { [HALL]: { entranceX: 0, originZ: START } }, activeRooms: [room], inventory: [], selectedSlot: 0, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(),
    playerPos: new THREE.Vector3(x, 1.7, START + z),
    multiplayer: { party, mode: !party ? 'solo' : party.leader === id ? 'host' : 'client', myId: id, botId: 'bot', remotePlayers: new Map(), broadcast() {} },
    sound: new Proxy({}, { get: (_, name) => (name === 'musicName' ? log.music : name === 'setMusic' ? (mood) => { log.music = mood; } : () => { log.sounds.push(name); }) }),
    showBanner: (text) => log.banners.push(text), updateHUD() {}, updateHotelView() {}, reachFor() {}, maybeShowHint: (hint) => { log.hint = hint; }, triggerJumpscareVisual: (kind) => { log.scare = kind; },
    nextEntityId: (kind) => `entity-${kind}`, doorNo: (n) => String(n).padStart(3, '0'), consumeItem(what) { this.inventory = this.inventory.filter((item) => item.id !== what); },
    damagePlayer(amount, by, tip) { log.hits.push([by, amount, tip]); this.hp -= amount; if (this.hp <= 0) { this.isAlive = false; if (party) this.down = {}; } },
    tellPuzzle: (what, more) => log.sent.push({ what, ...JSON.parse(JSON.stringify(more)) }),
  });
  game.hangKeyRing(room);
  return game;
}
const thing = (game, type, n = 0) => game.room.interactables.filter((item) => item.type === type)[n];
const last = (list) => list.at(-1) ?? '';
const step = (game, seconds, dt = 1 / 60) => { for (let time = 0; time < seconds - 1e-9; time += dt) { clock.ms += dt * 1000; game.updateLeavingEntities(dt); game.updateKeyRing(dt); } };
const put = (game, x, z) => { game.playerPos.x = x; game.playerPos.z = START + z; };
/** Just past a door, on the middle of the way, or so many metres away from there. */
const pastDoor = (game, i, metres = 1.2) => { const { route, doors } = game.room.keyRing.hall; const at = route.marks.find(({ along }) => along >= doors[i].along + metres); put(game, at.x, at.z); };
const closed = (game) => game.room.keyRing.doors.map(({ isShut }) => isShut);

test('the ring sleeps until somebody takes the master key, and Door 061 opens to nothing else', () => {
  const game = guest();
  step(game, 5);
  assert.equal(game.seekEntity ?? null, null);
  assert.equal(game.door.locked, true, 'nobody walks through it by leaning on it');
  game.door.onInteract(game.door);
  assert.equal(game.log.doors, 0);
  assert.match(last(game.log.banners), /master key/);
  assert.ok([0, 1, 2].every((i) => thing(game, 'crossdoor', i).done), 'no door offers its bolt yet');
  game.takeMasterKey();
  assert.ok(game.seekEntity, 'and CHASE_STAMINA counts from now on');
  assert.ok(CHASE_STAMINA < 0.5);
  assert.equal(game.door.locked, false);
  assert.equal(game.door.title, 'Door 061');
  game.door.onInteract(game.door);
  assert.equal(game.log.doors, 1);
  assert.equal(thing(game, 'masterkey').done, true);
  assert.ok(game.log.banners.includes(`⚡ ${RING_WORDS.taken}`));
  assert.equal(game.log.hint, 'seek');
  assert.equal(game.lastEntityRoom, HALL, 'the halls after it stay quiet for a while');
});

test('nothing holds you while it wakes: neither your feet nor your eyes', () => {
  const game = guest();
  game.takeMasterKey();
  const before = JSON.stringify([game.playerPos, game.yaw, game.pitch, game.camera.position, game.camera.fov]);
  step(game, RING.gathers - 0.1);
  assert.equal(JSON.stringify([game.playerPos, game.yaw, game.pitch, game.camera.position, game.camera.fov]), before);
  assert.equal(game.seekEntity.mode, 'gathers');
  const source = ['../src/legacyGame.js', '../src/entities/seekEntrance.js', '../src/entities/LegacyEntitySystem.js', '../src/ui/hud.css', '../src/audio/monsterSounds.js'].map((file) => fs.readFileSync(new URL(file, import.meta.url), 'utf8')).join('\n');
  for (const old of ['seekScene', 'is-film', 'playEmerge', 'hangWatchers', 'SeekHazards', 'seekEyeTex', 'chaseSpeed']) assert.ok(!source.includes(old), `${old} is still there`);
});

test('E bolts the door behind you: it falls shut, can be walked against, and flies open again', () => {
  const game = guest();
  const boxes = game.room.colliders.length;
  game.takeMasterKey();
  pastDoor(game, 0);
  step(game, 0.1);
  const item = thing(game, 'crossdoor', 0);
  assert.deepEqual([item.done, item.desc], [false, RING_WORDS.bolt]);
  item.onInteract();
  step(game, 0.4);
  assert.deepEqual(closed(game), [true, false, false]);
  const { left, right, shut } = game.room.keyRing.doors[0];
  assert.ok(Math.abs(left.rotation.y - shut.leaf_left) < 0.001 && Math.abs(right.rotation.y - shut.leaf_right) < 0.001);
  assert.ok(game.room.colliders.length > boxes);
  const grid = createWalkGrid({ origin: { x: 0, z: START }, width, length, colliders: game.room.colliders }, 0.4);
  const end = findPath(grid, { x: 0, z: START - 1.5 }, { x: 0, z: START - length + 1.5 }).at(-1);
  assert.ok(end.z > START - 24, 'nobody gets past it while it is shut');
  pastDoor(game, 1, 6);
  while (game.seekEntity.mode !== 'rattles') step(game, 0.05);
  assert.ok(game.log.banners.includes(`🔒 ${RING_WORDS.bolted}`));
  assert.ok(game.log.banners.includes(`✨ ${RING_WORDS.crashes}`), 'two walls lie before the first door');
  step(game, RING.holds[0] + 0.5);
  assert.deepEqual(closed(game), [false, false, false]);
  assert.equal(game.room.colliders.length, boxes, 'its walls are gone with it');
  assert.equal(left.rotation.y, 0);
  assert.ok(game.log.banners.includes(`⚡ ${RING_WORDS.opens}`));
});

test('E a step too early counts too, so a runner need not stop', () => {
  const game = guest();
  game.takeMasterKey();
  pastDoor(game, 1, -3);
  step(game, 0.05);
  const item = thing(game, 'crossdoor', 1);
  assert.equal(item.done, false);
  assert.match(item.desc, /Go through/);
  item.onInteract();
  assert.equal(game.room.keyRing.ring.bolts[1], undefined);
  pastDoor(game, 1, 0.8);
  step(game, 0.05);
  assert.ok(game.room.keyRing.ring.bolts[1] > 0);
  const slow = guest();
  slow.takeMasterKey();
  pastDoor(slow, 1, -3);
  step(slow, 0.05);
  thing(slow, 'crossdoor', 1).onInteract();
  step(slow, 1.2);
  pastDoor(slow, 1, 0.8);
  step(slow, 0.05);
  assert.equal(slow.room.keyRing.ring.bolts[1], undefined, 'but not for ever');
});

/** Somebody who runs through the whole hall with the game's own methods. */
function play({ bolts = [], sprints = true, fps = 60 } = {}) {
  const game = guest({ x: -1.4, z: -8.1 });
  const grid = createWalkGrid({ origin: { x: 0, z: START }, width, length, colliders: game.room.colliders }, 0.4);
  const path = findPath(grid, game.playerPos, { x: 0, z: START - length + 1.5 });
  game.takeMasterKey();
  const left = [...bolts]; let breath = 100; let wait = 0.4; const dt = 1 / fps;
  for (let time = 0; time < 40 && game.isAlive && !game.room.keyRing.over; time += dt) {
    step(game, dt, dt);
    const { me, hall } = game.room.keyRing;
    if (left.length && me.along > hall.doors[left[0]].along + 0.8) { thing(game, 'crossdoor', left.shift()).onInteract(); wait = 0.8; }
    if (wait > 0) { wait -= dt; continue; }
    const runs = sprints && breath > 0;
    if (runs) breath -= 20 * CHASE_STAMINA * dt;
    if (walkPath(game.playerPos, path, (runs ? 8.8 : 6.25) * dt)) path.push({ x: 0, z: START - length - 3 });
  }
  return game;
}

test('a whole chase: the walls that stop it let a runner or a walker through, with or without doors', () => {
  for (const [how, away] of [[{ bolts: [0, 1] }, true], [{ bolts: [0, 1, 2], sprints: false }, true], [{ bolts: [0, 1], fps: 12 }, true], [{}, true], [{ sprints: false }, true]]) {
    const game = play(how);
    assert.equal(game.isAlive, away, JSON.stringify(how));
    if (!away) assert.deepEqual(game.log.hits, [[RING_WORDS.killer, RING.damage, RING_WORDS.tip]], 'it hits once');
    if (away) { assert.equal(game.firstOpenRoom, HALL, 'not while you stand in the doorway'); put(game, 0, -length - 1); step(game, 0.2); assert.equal(game.firstOpenRoom, HALL + 1, 'Door 061 is shut behind you'); assert.equal(last(game.log.banners), `🚪 ${RING_WORDS.away}`); assert.equal(game.seekEntity, null); }
  }
});

test('whoever it has caught is spared when they get up again, and the way out is free', () => {
  const game = guest({ party: { leader: 'me' } });
  game.takeMasterKey();
  step(game, 5);
  assert.equal(game.log.hits.length, 1);
  assert.equal(game.log.scare, 'seek');
  Object.assign(game, { isAlive: true, hp: 40, down: null });
  step(game, 32);
  assert.equal(game.log.hits.length, 1);
  assert.equal(game.room.keyRing.over, true, 'it has fallen over in front of the last door');
  put(game, 0, -length + 1.6);
  step(game, 1);
  assert.equal(game.log.hits.length, 1);
  assert.equal(game.door.locked, false);
});

test('a raised door sign sends it away for good and is used up; god mode and mercy cost nothing', () => {
  const game = guest();
  game.inventory = [{ id: 'crucifix', charges: 1 }];
  game.signUp = 3;
  game.takeMasterKey();
  step(game, 5);
  assert.deepEqual(game.log.hits, []);
  assert.deepEqual(game.inventory, []);
  assert.equal(game.seekEntity, null);
  assert.equal(game.room.keyRing.over, true);
  assert.equal(game.scene.children.length, 0, 'its body has left the scene as well');
  for (const how of [{ godmode: true }, { mercy: 99 }]) {
    const safe = Object.assign(guest(), how);
    safe.takeMasterKey();
    step(safe, 12);
    assert.deepEqual([safe.log.hits, safe.log.scare], [[], undefined]);
  }
});

test('the hall is shut behind the party, so nobody steps out of the chase and comes back into it', () => {
  assert.equal(HALL, 71, 'the Long Way Round is at Door 071');
  for (const seed of [1, 77, 4242]) assert.equal(layOutHotel(seed)[HALL].sealed, true);
  assert.equal(placeOf('seek', seedForFloor(1, 2)), -1, 'the railway in the Cellars has no chase');
});

/** Two games that hear each other, as the server passes messages on. */
function party(where = {}) {
  const shared = { leader: 'A', code: 'X' };
  const [a, b] = ['A', 'B'].map((id) => guest({ id, party: shared, ...where[id] }));
  const see = () => { for (const [me, other, id] of [[a, b, 'B'], [b, a, 'A']]) { const av = me.multiplayer.remotePlayers.get(id); if (av) Object.assign(av, { targetPos: { x: other.playerPos.x, z: other.playerPos.z }, hp: other.hp, downed: other.down ? 20 : 0, roomNum: other.currentRoomNum }); } };
  a.multiplayer.remotePlayers.set('B', { id: 'B' });
  b.multiplayer.remotePlayers.set('A', { id: 'A' });
  see();
  const post = () => { for (const [from, to, id] of [[a, b, 'A'], [b, a, 'B']]) for (const msg of from.log.sent.splice(0)) if (msg.what === 'ring') to.hearRing(msg, id); };
  const run = (seconds, dt = 1 / 30) => { for (let time = 0; time < seconds; time += dt) { clock.ms += dt * 1000; see(); for (const one of [a, b]) { one.updateLeavingEntities(dt); one.updateKeyRing(dt); } post(); } };
  return { a, b, run, post, shared };
}

test('in a party everybody sees the same ring, whoever takes the key', () => {
  const { a, b, run, post } = party({ B: { x: 0.6, z: -14 } });
  b.takeMasterKey();
  post();
  assert.ok(a.seekEntity && b.seekEntity);
  assert.equal(a.door.locked, false, 'the last door is open for all of them');
  for (const one of [a, b]) pastDoor(one, 0);
  run(0.2);
  thing(a, 'crossdoor', 0).onInteract();
  run(0.2);
  assert.deepEqual([closed(a)[0], closed(b)[0]], [true, true]);
  pastDoor(a, 1, 5); pastDoor(b, 1, 6);
  for (let i = 0; i < 20; i++) { run(0.25); assert.ok(a.seekEntity.mesh.position.distanceTo(b.seekEntity.mesh.position) < 0.6, 'at the same place'); }
});

test('nobody bolts a friend out, and the bolt falls by itself as soon as they are past', () => {
  const { a, b, run, post } = party({ B: { x: 0.6, z: -14 } });
  a.takeMasterKey();
  post();
  pastDoor(a, 0);
  run(0.1);
  assert.equal(thing(a, 'crossdoor', 0).desc, RING_WORDS.friend);
  thing(a, 'crossdoor', 0).onInteract();
  assert.equal(last(a.log.banners), `⚡ ${RING_WORDS.friend}`);
  run(0.3);
  assert.equal(closed(a)[0], false);
  pastDoor(b, 0, 2);
  run(0.2);
  assert.deepEqual([closed(a)[0], closed(b)[0]], [true, true]);
  assert.equal(a.log.banners.filter((line) => line.includes(RING_WORDS.friend)).length, 1, 'and it says so once');
});

test('whoever is shut out all the same can knock', () => {
  const { a, b, run, post } = party({ B: { x: 0.6, z: -14 } });
  a.takeMasterKey();
  post();
  a.room.keyRing.ring.bolts[0] = b.room.keyRing.ring.bolts[0] = 0; // the two messages have crossed
  pastDoor(b, 0, -1.6); pastDoor(a, 1);
  run(0.2);
  assert.deepEqual([closed(a)[0], closed(b)[0]], [true, true]);
  assert.equal(thing(b, 'crossdoor', 0).desc, RING_WORDS.knock);
  thing(b, 'crossdoor', 0).onInteract();
  run(0.1);
  assert.deepEqual([closed(a)[0], closed(b)[0]], [false, false]);
});

test('Door 061 waits for the last of them, also for one who lies on the floor', () => {
  const { a, b, run, post } = party({ B: { x: 0.6, z: -14 } });
  a.takeMasterKey();
  post();
  put(a, 0, -length - 1.5);
  run(2);
  assert.equal(a.room.keyRing.over, false, 'it still rolls after B');
  assert.equal(a.log.hits.length, 0);
  run(6);
  assert.equal(b.log.hits.length, 1);
  assert.equal(a.room.keyRing.over, true);
  assert.equal(a.firstOpenRoom, HALL, 'B could still be helped up');
  Object.assign(b, { hp: 40, isAlive: true, down: null });
  run(0.5);
  assert.equal(a.firstOpenRoom, HALL);
  put(b, 0, -length - 1.5);
  run(0.3);
  assert.deepEqual([a.firstOpenRoom, b.firstOpenRoom], [HALL + 1, HALL + 1]);
  assert.equal(b.log.hits.length, 1);
});

test('somebody who joins in the middle hears of it, and it has nothing to do with them', () => {
  const { a, run } = party({ B: { x: 0.6, z: -30 } });
  a.multiplayer.remotePlayers.clear();
  a.takeMasterKey();
  pastDoor(a, 0);
  run(0.1);
  thing(a, 'crossdoor', 0).onInteract();
  pastDoor(a, 1, 3);
  run(2.6);
  const late = guest({ id: 'C', party: { leader: 'A' }, x: 0, z: -2.5 });
  late.restoreRing(JSON.parse(JSON.stringify(a.ringNews())), 'A');
  assert.ok(late.seekEntity);
  assert.equal(late.door.locked, false);
  assert.ok(Math.abs(late.room.keyRing.ring.time - a.room.keyRing.ring.time) < 0.02);
  step(late, 40);
  assert.deepEqual(late.log.hits, []);
  assert.equal(late.room.keyRing.over, true);
  const later = guest({ id: 'D', party: { leader: 'A' }, x: 0, z: -2.5 });
  later.restoreRing(late.ringNews(), 'A');
  assert.equal(later.seekEntity ?? null, null, 'after the end there is only an open door');
  assert.equal(later.door.locked, false);
});

test('a guest who holds up a sign ends it for all, but only next to the ring', () => {
  const { a, b, run, post } = party({ A: { x: 11.4, z: -24 }, B: { x: 0.2, z: -9 } });
  b.inventory = [{ id: 'crucifix', charges: 1 }];
  b.signUp = 99;
  b.takeMasterKey();
  post();
  a.hearRing({ what: 'ring', room: HALL, ring: null, sent: true }, 'B');
  assert.equal(a.room.keyRing.over, false, 'far away from it nobody is believed');
  run(4.5);
  assert.deepEqual([a.room.keyRing.over, b.room.keyRing.over], [true, true]);
  assert.deepEqual([a.log.hits, b.log.hits], [[], []]);
});

test('when the leader leaves, the ring rolls on and somebody else keeps its time', () => {
  const { a, b, run, post, shared } = party({ A: { x: 11.4, z: -24 }, B: { x: 0.6, z: -30 } });
  a.takeMasterKey();
  post();
  run(1);
  b.multiplayer.remotePlayers.clear();
  shared.leader = 'B';
  b.multiplayer.mode = 'host';
  b.log.sent.length = 0;
  const { ring } = b.room.keyRing;
  const from = ring.time;
  for (let i = 0; i < 60; i++) { clock.ms += 1000 / 30; b.updateKeyRing(1 / 30); }
  assert.ok(Math.abs(ring.time - from - 2) < 0.05);
  assert.ok(b.log.sent.length >= 1 && b.log.sent.every(({ what, used, ring: told }) => what === 'ring' && used === false && told.time > 0));
  assert.ok(JSON.stringify(b.log.sent[0]).length < 400);
});

test('two clocks that differ a little meet without a jump, and a big difference is set right at once', () => {
  const { a, b, run, post } = party({ A: { x: 11.4, z: -24 }, B: { x: 0.6, z: -30 } });
  a.takeMasterKey();
  post();
  const [one, two] = [a, b].map((game) => game.room.keyRing.ring);
  two.time += 0.3;
  let before = two.time;
  for (let i = 0; i < 45; i++) { run(1 / 10); const went = two.time - before; before = two.time; assert.ok(went > 0.05 && went < 0.2, `${went} s in a tenth of a second`); }
  assert.ok(Math.abs(one.time - two.time) < 0.05, `${one.time} and ${two.time}`);
  two.time += 2;
  run(1.6);
  assert.ok(Math.abs(one.time - two.time) < 0.05);
});

test('it does not wait for a page that nobody looks at', () => {
  const { a, post } = party({ A: { x: 11.4, z: -24 }, B: { x: 0.6, z: -30 } });
  a.takeMasterKey();
  post();
  a.updateKeyRing(0.016);
  clock.ms += 4000; // the leader has looked at something else meanwhile
  a.updateKeyRing(0.1);
  assert.ok(Math.abs(a.room.keyRing.ring.time - 4) < 0.05);
});

test('a run saved in the middle of the chase begins it again at the entrance, one saved afterwards finds an open door', () => {
  const game = guest();
  game.takeMasterKey();
  pastDoor(game, 1);
  step(game, 1);
  const during = JSON.parse(JSON.stringify(game.ringNews()));
  const again = guest({ x: -10, z: -41 });
  again.restoreKeyRing(during);
  assert.deepEqual([again.playerPos.z - START, again.seekEntity ?? null, again.door.locked, thing(again, 'masterkey').done ?? false], [-2.5, null, true, false]);

  game.godmode = true;
  step(game, 40);
  const after = JSON.parse(JSON.stringify(game.ringNews()));
  const back = guest({ x: -10, z: -41 });
  back.restoreKeyRing(after);
  assert.deepEqual([back.playerPos.z - START, back.seekEntity ?? null, back.door.locked, thing(back, 'masterkey').done], [-41, null, false, true]);
  step(back, 5);
  assert.deepEqual(back.log.hits, []);
  for (const nonsense of [undefined, null, 'x', { time: 'soon' }, { time: -4 }, { time: 3, shut: 99 }]) { const one = guest(); one.restoreKeyRing(nonsense); assert.equal(one.seekEntity ?? null, null); }
});

test('it gathers, rolls, tries its keys and falls over; and it turns exactly as far as it rolls', () => {
  const game = guest({ x: 11.4, z: -24 });
  game.takeMasterKey();
  const shown = [];
  const actions = {};
  game.seekEntity.creature = {
    play(clip) { if (shown.at(-1) !== clip) shown.push(clip); this.current = actions[clip] ??= { time: 0, timeScale: 1, getClip: () => ({ name: clip, duration: clip === 'gather' ? 3.2 : 1 }) }; },
    update() {},
  };
  step(game, 0.1);
  thing(game, 'crossdoor', 0).onInteract();
  pastDoor(game, 2, 6);
  step(game, 1);
  assert.ok(Math.abs(actions.gather.time - game.room.keyRing.ring.time) < 0.001, 'the keys fly by the clock of the ring');
  let turns = 0; let before = null; let metres = 0; let at = null;
  while (game.seekEntity.mode !== 'rattles') {
    step(game, 1 / 60);
    if (game.seekEntity.mode !== 'rolls') { before = null; continue; } // against a wall it lies still
    if (!actions.roll) continue;
    if (before !== null) { turns += (actions.roll.time - before + 1.5) % 1 - 0.5; metres += Math.hypot(game.seekEntity.mesh.position.x - at.x, game.seekEntity.mesh.position.z - at.z); }
    before = actions.roll.time;
    at = game.seekEntity.mesh.position.clone();
  }
  assert.ok(turns > 2 && Math.abs(metres / turns - 6.91) < 0.35, `${(metres / turns).toFixed(2)} m a turn`);
  game.godmode = true;
  step(game, 40);
  // Six walls and one bolted door: it rattles there, and rolls on.
  assert.deepEqual(shown, ['gather', 'roll', ...Array(7).fill(['rattle', 'roll']).flat(), 'banish']);
});

test('teleports and new runs end it without a word, and nothing is left in the scene', () => {
  const game = guest();
  game.takeMasterKey();
  step(game, 1);
  const said = game.log.banners.length;
  game.forgetKeyRing();
  assert.equal(game.scene.children.length, 0);
  assert.equal(game.seekEntity, null);
  step(game, 10);
  assert.deepEqual([game.log.hits, game.log.banners.length], [[], said]);
  game.hotelRooms.clear();
  assert.equal(game.longWayRound(), null);
  assert.doesNotThrow(() => { game.updateKeyRing(0.1); game.takeMasterKey(); game.hearRing({ room: HALL, ring: { time: 0 } }, 'B'); });
});

test('the music of the chase plays only for whoever is still in there with it', () => {
  const game = guest();
  game.playRingMusic();
  assert.equal(game.log.music, 'dark');
  game.takeMasterKey();
  step(game, 0.1);
  game.playRingMusic();
  assert.equal(game.log.music, 'chase', 'from the first flying key on');
  put(game, 0, -length - 1);
  game.currentRoomData = { roomType: 'kitchen', depth: null };
  step(game, 0.1);
  game.playRingMusic();
  assert.equal(game.log.music, 'kitchen');
});

test('in the last halls before it the guest doors lock themselves as you pass, once each', () => {
  const game = guest();
  const hall = { numbers: [{ z: -5 }, { z: -14 }] };
  for (const room of [HALL - 4, HALL, HALL + 1, 3]) { const tickers = []; game.clickLocks(room, hall, new THREE.Vector3(0, 0, -900), tickers); assert.equal(tickers.length, 0, `none behind Door ${room}`); }
  for (const room of [HALL - 3, HALL - 2, HALL - 1]) {
    const tickers = [];
    game.clickLocks(room, hall, new THREE.Vector3(0, 0, -900), tickers);
    game.log.sounds.length = 0;
    const walk = (from, to) => { for (let z = from; from > to ? z >= to : z <= to; z += from > to ? -0.1 : 0.1) { game.playerPos.z = -900 + z; tickers[0].userData.tick(0); } };
    walk(-1, -8);
    assert.deepEqual(game.log.sounds, ['playKeyTurn']);
    walk(-8, -21);
    assert.deepEqual(game.log.sounds, ['playKeyTurn', 'playKeyTurn']);
    walk(-21, -1);
    assert.equal(game.log.sounds.length, 4, 'and again on the way back');
  }
});
