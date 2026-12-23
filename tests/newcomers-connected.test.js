// The Drizzle and the Wake-Up Call in the game: hung up and set down in real halls, played through, told to the party and cleared away.
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';
import { coverMethods } from '../src/entities/coverMethods.js';
import { drizzleMethods } from '../src/entities/drizzle.js';
import { wakeupMethods } from '../src/entities/wakeup.js';
import { smallOneMethods } from '../src/entities/smallOnes.js';
import { frightMethods } from '../src/entities/frights.js';
import { motionMethods } from '../src/motionMethods.js';
import { nightMethods } from '../src/nightMethods.js';
import { DRIZZLE, DRIZZLE_WORDS, drizzleAt, shelterOf } from '../src/entities/drizzleRules.js';
import { WAKEUP, WAKEUP_WORDS, wakeupAt } from '../src/entities/wakeupRules.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { planHallway } from '../src/world/hallway.js';
import { FLOORS, seedForFloor } from '../src/world/floors.js';
import { strikeBetween } from '../src/core/nightHours.js';
import { footOf } from '../src/world/furnishings.js';

const element = () => ({ classList: { add() {}, remove() {}, toggle() {} } });
globalThis.document = { getElementById: element };
const FRAME = 1 / 60;
const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];

/** As much of the game as the two need, in a real building. */
function enter(seed, roomNum, over = {}) {
  const hotel = layOutHotel(seed);
  const log = { hits: [], banners: [], sounds: [], sent: [] };
  const game = Object.assign(Object.create({ ...coverMethods, ...drizzleMethods, ...wakeupMethods, ...legacyEntityMethods, ...smallOneMethods, ...frightMethods, ...motionMethods, ...nightMethods }), {
    log, hotel, sessionSeed: seed, floorNow: seed >= 2 ** 32 ? 2 : 1, currentRoomNum: roomNum, firstOpenRoom: roomNum, hotelRooms: new Map(), activeRooms: [], interactables: [],
    scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(), playerPos: new THREE.Vector3(), moveState: {}, inventory: [], selectedSlot: 0, itemLightOn: false, screenShake: 0, isHiding: false, isAlive: true, mercy: 0, difficulty: { warning: 1, damage: 1 },
    sound: new Proxy({}, { get: (_, name) => (...args) => { log.sounds.push(name); log.last = args; } }),
    multiplayer: { mode: 'solo', party: null, myId: 'Ada', remotePlayers: new Map(), broadcast: (message) => log.sent.push(message), decidesMonsters: () => true },
    nextEntityId: (kind) => `entity-${kind}`, showBanner: (text) => log.banners.push(text), updateHUD() {}, updateInventoryUI() {}, maybeShowHint: (id) => { log.hint = id; }, reachFor() {},
    atPeace: () => false, triggerJumpscareVisual() {},
    damagePlayer(amount, who) { log.hits.push([who, amount]); },
    tellPuzzle(what, more) { this.multiplayer.broadcast({ type: 'puzzle', what, room: this.currentRoomNum, ...more }); },
    openRooms() { return hotel.slice(this.firstOpenRoom, this.currentRoomNum + 1); },
    updateHotelView() { this.interactables = this.activeRooms.flatMap((room) => room.interactables); },
    createRoom(number) {
      if (this.hotelRooms.has(number)) return this.hotelRooms.get(number);
      const plan = createRoomPlan(number, seed);
      const { originZ, entranceX, exitX } = hotel[number];
      const origin = new THREE.Vector3(0, 0, originZ);
      const hall = ORDINARY.includes(plan.roomType) ? planHallway({ ...plan, seed, entranceX, exitDoors: plan.roomType === 'dupe' ? [-2.4, 2.4] : [exitX] }) : null;
      const boxes = [...(hall?.colliders ?? []), ...(hall?.wardrobes ?? []).map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...(hall?.dressers ?? []).map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 })), ...(hall?.furniture ?? []).map(footOf)];
      const colliders = boxes.map(({ minX, maxX, minZ, maxZ }) => ({ minX, maxX, minZ: minZ + originZ, maxZ: maxZ + originZ }));
      const lamp = { group: new THREE.Group(), light: new THREE.Object3D(), dim: 1 };
      const room = { ...plan, roomNum: number, origin, hall, colliders, interactables: [], roomLights: [lamp], group: new THREE.Group(), mainDoorPivot: { userData: {} } };
      this.hotelRooms.set(number, room);
      return room;
    },
    go(number) { this.currentRoomNum = number; this.currentRoomData = this.createRoom(number); this.activeRooms = this.openRooms().map((one) => this.createRoom(one.roomNum)); this.updateHotelView(); return this.currentRoomData; },
    stand(x, z) { this.playerPos.set(x, 1.7, this.currentRoomData.origin.z + z); this.camera.position.copy(this.playerPos); return this; },
    lookAt(x, y, z) { this.camera.lookAt(x, y, z); this.camera.updateMatrixWorld(); return this; },
    run(seconds, step = FRAME, each = null) { for (let t = 0; t < seconds; t += step) { this.clock = (this.clock ?? 0) + step; each?.(); this.updateEntities(step, this.clock, new THREE.Vector3(0, 0, -1)); } return this; },
    /** Runs until `done` says so, at most `seconds`. Returns whether it came to that. */
    until(done, seconds = 90) { for (let t = 0; t < seconds; t += FRAME) { if (done()) return true; this.run(FRAME); } return done(); },
  }, over);
  game.go(roomNum);
  return game;
}
/** The first hall of a floor that is as wanted. */
const find = (seed, wanted) => layOutHotel(seed).find((room) => ORDINARY.includes(room.roomType) && wanted({ ...room, variation: createRoomPlan(room.roomNum, seed).variation }))?.roomNum;
const HOTEL = 1203;
const hallway = (from) => find(HOTEL, ({ roomType, variation, roomNum }) => roomType === 'standard' && variation === 'corridor' && roomNum >= from);
/** Somewhere in its hall where it rains: in the open, not under them and not by a door. */
function openGround(game) {
  const { places, room } = game.drizzleEntity;
  for (let z = -3; z > -room.length + 3; z -= 0.5) for (const x of [1.8, -1.8, 2.6, -2.6, 0]) if (!shelterOf({ x, z: room.origin.z + z }, places)) return { x, z };
  return null;
}
const lighter = () => ({ id: 'lighter', name: 'Lighter', charges: 100, maxCharges: 100 });
const torch = () => ({ id: 'flashlight', name: 'Torch', charges: 100, maxCharges: 100 });

// ---------------------------------------------------------------- the Drizzle
test('the Drizzle soaks whoever stays out in its rain, once a rain: a chill, the lighter out and wet, and wet steps', () => {
  const game = enter(HOTEL, hallway(10), { inventory: [lighter()], itemLightOn: true });
  assert.equal(game.spawnDrizzle(), true);
  const { mesh } = game.drizzleEntity;
  assert.deepEqual(game.log.sent, [{ type: 'spawnEntity', entityType: 'drizzle', room: game.currentRoomNum }]);
  assert.equal(game.log.hint, 'drizzle');
  assert.equal(game.hasAnnouncedMonster(), true, 'no other news covers its warning');
  const spot = openGround(game);
  game.stand(spot.x, spot.z);
  assert.ok(game.until(() => game.log.banners.includes(`⚡ ${DRIZZLE_WORDS.warning}`), 5));
  assert.equal(game.bigOneAbout(), true, 'the small ones keep still while it trembles and rains');
  assert.ok(game.until(() => game.log.hits.length > 0, 8));
  assert.deepEqual(game.log.hits, [['The Drizzle', DRIZZLE.chill]]);
  assert.equal(game.itemLightOn, false, 'the flame is out');
  assert.ok(game.lighterWet > 14 && game.soaked > 14);
  assert.equal(game.log.banners.at(-1), `⚡ ${DRIZZLE_WORDS.wet}`);
  game.itemLightOn = true;
  assert.equal(game.carriesLight(), false, 'whatever the switch says, a wet lighter does not burn');
  game.lookAt(0, 0, game.playerPos.z - 3); // not at the umbrellas
  game.until(() => drizzleAt(game.drizzleEntity.state).mode === 'closes', 8);
  assert.equal(game.log.hits.length, 1, 'once in this rain');
  assert.ok(game.until(() => !game.drizzleEntity, 60), 'after the last rain they fly away');
  assert.equal(game.log.hits.length, 3, 'three rains on Normal, and it soaked in each');
  assert.ok(game.log.banners.includes(`✨ ${DRIZZLE_WORDS.done}`));
  assert.ok(game.until(() => !game.lighterWet && !game.soaked, 16), 'and everything dries');
  assert.equal(mesh.parent, null, 'its umbrellas are gone from the hall');
});

test('under the umbrellas, by a door, in a wardrobe and in god mode nothing gets wet', () => {
  const dry = (prepare) => {
    const game = enter(HOTEL, hallway(10), { inventory: [lighter()] });
    game.spawnDrizzle();
    prepare(game, game.drizzleEntity);
    game.run(60);
    assert.equal(game.drizzleEntity, null);
    return game.log.hits.length + (game.lighterWet ?? 0);
  };
  assert.equal(dry((game, d) => game.stand(d.spot.x + 0.6, d.spot.z - d.room.origin.z + 0.2)), 0);
  assert.equal(dry((game) => game.stand(2.5, -1)), 0, 'by the door you came in by');
  assert.equal(dry((game) => game.stand(0, -game.currentRoomData.length + 1.2)), 0, 'before the way on');
  assert.equal(dry((game) => { game.stand(2, -8); game.isHiding = true; }), 0);
  assert.equal(dry((game) => { game.stand(2, -8); game.godmode = true; }), 0);
});

test('a torch held up at them sends them flying for the whole party, and nobody is soaked after that', () => {
  const game = enter(HOTEL, hallway(10), { inventory: [torch()], itemLightOn: true });
  game.multiplayer.mode = 'host';
  game.spawnDrizzle();
  const d = game.drizzleEntity;
  game.stand(d.spot.x, d.spot.z - d.room.origin.z + 4);
  game.run(0.3);
  game.lookAt(d.canopy.x, d.canopy.y, d.canopy.z);
  game.run(0.8);
  assert.ok(game.log.banners.includes(`✨ ${DRIZZLE_WORDS.scattered}`));
  const told = game.log.sent.filter((message) => message.what === 'drizzle').at(-1);
  assert.ok(told && told.state.scattered !== null, 'the others hear that they flew');
  game.until(() => !game.drizzleEntity, 3);
  assert.equal(game.drizzleEntity, null);
  game.run(10);
  assert.equal(game.log.hits.length, 0);
});

test('a follower hears the leader, somebody who comes late is told, and the hall left behind sends it off', () => {
  const room = hallway(10);
  const leader = enter(HOTEL, room);
  leader.multiplayer.mode = 'host';
  leader.spawnDrizzle();
  leader.stand(1, -1);
  leader.run(3);
  const news = leader.coverState();
  assert.equal(news.drizzle.room, room);
  const late = enter(HOTEL, room);
  late.multiplayer = { ...late.multiplayer, mode: 'client', party: { leader: 'Ada' }, decidesMonsters: () => false };
  late.stand(1.8, -8);
  late.coverAsked = performance.now() + 4000;
  late.restoreCover(news, 'Ada');
  assert.ok(late.drizzleEntity, 'it hangs for the late one too');
  assert.ok(Math.abs(late.drizzleEntity.state.time - leader.drizzleEntity.state.time) < 0.2);
  assert.equal(late.log.sent.length, 0, 'and nothing is said back');
  // A word from the leader that they flew away.
  late.hearCover({ what: 'drizzle', room, state: { time: late.drizzleEntity.state.time, scattered: late.drizzleEntity.state.time } }, 'Ada');
  late.run(0.1);
  assert.equal(drizzleAt(late.drizzleEntity.state).mode, 'flies');
  // The next door opens: it flies away behind them.
  leader.clearRoomBoundEntities();
  assert.equal(leader.drizzleEntity, null);
  assert.equal(leader.drizzleLeaving.length, 1);
  leader.run(1.2);
  assert.equal(leader.drizzleLeaving.length, 0);
});

test('a soaked teammate drips and leaves prints, but nothing shows of one the Runner has rolled up', () => {
  const game = enter(HOTEL, hallway(10));
  const marks = [];
  const water = { drop: () => marks.push('drop'), print: () => marks.push('print') };
  const av = { wet: true, hp: 100, rolledAt: 0, trail: null, creature: { hat: null }, outfit: null, group: { visible: true, position: new THREE.Vector3(1, 0, -5), rotation: { y: 0 } } };
  const walk = () => { for (let i = 0; i < 20; i++) { av.group.position.z -= 0.2; game.dripGuest(av, 0.1, water); } };
  walk();
  assert.ok(marks.includes('drop') && marks.includes('print'));
  marks.length = 0;
  av.rolledAt = 1;
  walk();
  assert.deepEqual(marks, []);
});

test('it does not hang in a big room, and clearing everything dries everybody', () => {
  const library = layOutHotel(HOTEL).find(({ roomType }) => roomType === 'library').roomNum;
  assert.equal(enter(HOTEL, library).spawnDrizzle(), false);
  const game = enter(HOTEL, hallway(10), { inventory: [lighter()] });
  game.spawnDrizzle();
  const spot = openGround(game);
  game.stand(spot.x, spot.z);
  game.until(() => game.soaked > 0, 20);
  game.clearAllEntities();
  assert.deepEqual([game.drizzleEntity, game.soaked, game.lighterWet], [null, 0, 0]);
});

// ---------------------------------------------------------------- the Wake-Up Call
const clockHall = () => hallway(59);

test('the Wake-Up Call waits to be pressed: [E] on its head sends it to sleep, and the party hears it', () => {
  const game = enter(HOTEL, clockHall());
  game.multiplayer.mode = 'host';
  assert.equal(game.spawnWakeup(), true);
  assert.equal(game.log.banners[0], `⏰ ${WAKEUP_WORDS.round}`);
  const w = game.wakeupEntity;
  assert.ok(game.interactables.includes(w.item) && w.room.interactables.includes(w.item));
  assert.equal(game.hasAnnouncedMonster(), false, 'on its quiet round it asks nothing');
  game.stand(0, -1.2);
  assert.ok(game.until(() => w.state.mode === 'comes', 16), 'it finds whoever stays in its hall');
  assert.ok(game.log.banners.includes(`⚡ ${WAKEUP_WORDS.wakes}`));
  assert.equal(game.hasAnnouncedMonster(), true);
  assert.ok(game.log.sent.some((message) => message.what === 'wakeup' && message.state.mode === 'comes'));
  const at = wakeupAt(w.state);
  game.stand(at.x, at.z + 1.2);
  game.run(FRAME);
  assert.equal(w.item.done, false, 'its stop can be pressed now');
  w.item.onInteract();
  assert.equal(w.state.why, 'stopped');
  assert.equal(game.log.banners.at(-1), `✨ ${WAKEUP_WORDS.stopped(null)}`);
  assert.equal(game.log.sent.at(-1).used, true, 'so that the figure of whoever pressed it reaches down');
  game.run(2);
  assert.equal(w.state.mode, 'asleep');
  assert.equal(game.wakeupEntity, w, 'it stays in its hall');
  assert.equal(w.item.done, true);
  assert.ok(!game.rushEntity, 'and nobody comes');
  game.clearRoomBoundEntities();
  assert.equal(game.wakeupEntity, w, 'the next door does not silence it');
  game.clearAllEntities();
  assert.equal(game.wakeupEntity, null);
  assert.equal(game.interactables.includes(w.item), false);
});

test('left to ring, the house hears it, and the Rosace comes; while somebody else is about it finds nobody', () => {
  const game = enter(HOTEL, clockHall());
  game.spawnWakeup();
  const w = game.wakeupEntity;
  game.stand(0, -1.2);
  game.until(() => w.state.mode === 'rings', 40);
  assert.equal(game.log.banners.at(-1), `⚡ ${WAKEUP_WORDS.rings}`);
  assert.ok(!game.rushEntity, 'nobody has come yet');
  assert.ok(game.until(() => !game.wakeupEntity, 6));
  assert.ok(game.log.banners.includes(`⚡ ${WAKEUP_WORDS.bursts}`));
  assert.equal(game.rushEntity?.kind, 'rush', 'the house has heard it');
  // With the Rosace about, a new one keeps to its round.
  assert.equal(game.spawnWakeup(), true);
  game.run(WAKEUP.waits + 2);
  assert.equal(game.wakeupEntity.state.mode, 'round');
});

test('its ring calls nobody into a room that never gets a visitor, or on top of the staff of the last rooms', () => {
  const comes = (prepare) => { const game = enter(HOTEL, clockHall()); prepare(game); game.answerTheRing(); return game.rushEntity?.kind ?? null; };
  assert.equal(comes(() => {}), 'rush');
  assert.equal(comes((game) => { game.currentRoomData = { ...game.currentRoomData, roomType: 'finale' }; }), null);
  assert.equal(comes((game) => { game.figureEntity = { mesh: { position: new THREE.Vector3() } }; }), null);
  assert.equal(comes((game) => { game.gloamEntity = {}; }), null);
});

test('pressed on its quiet round or the moment it strikes seven it earns Snooze; pressed later it does not', () => {
  // It finds whoever comes within six metres of it and the stop is reached from under two: pressing before it has found
  // anybody is next to impossible, so the first two seconds after its seven count as well.
  const press = (after) => {
    const earned = [];
    const game = enter(HOTEL, clockHall(), { award: (id) => earned.push(id) });
    game.spawnWakeup();
    const w = game.wakeupEntity;
    game.stand(0, -1.2);
    if (after === null) game.run(FRAME);
    else {
      assert.ok(game.until(() => w.state.mode === 'comes', 16));
      game.run(after);
    }
    const at = wakeupAt(w.state);
    game.stand(at.x, at.z + 1.2);
    w.item.onInteract();
    assert.equal(w.state.why, 'stopped');
    return earned;
  };
  assert.deepEqual(press(null), ['snooze']);
  assert.deepEqual(press(1.5), ['snooze']);
  assert.deepEqual(press(3), []);
});

test('the tower clock shows it that it is not seven, and a follower is told how it ended', () => {
  const room = clockHall();
  const game = enter(HOTEL, room);
  game.spawnWakeup();
  const strikes = Array.from({ length: 99 }, (_, i) => i + 1).find((door) => strikeBetween(door - 1, door, FLOORS[1]));
  game.struckAt = strikes - 1;
  game.strikeClock(strikes);
  assert.equal(game.wakeupEntity.state.why, 'struck');
  assert.ok(game.log.banners.at(-1).endsWith(WAKEUP_WORDS.struck));
  const follower = enter(HOTEL, room);
  follower.multiplayer = { ...follower.multiplayer, mode: 'client', party: { leader: 'Ada' }, decidesMonsters: () => false };
  follower.spawnWakeup(follower.currentRoomData, true);
  follower.hearCover({ what: 'wakeup', room, state: game.wakeupNews().state }, 'Ada');
  follower.run(0.1);
  assert.equal(follower.wakeupEntity.state.mode, 'settles');
  assert.equal(follower.log.sent.length, 0);
});

test('a follower whose own clock still stands in an earlier hall is given the leader\'s where the leader is', () => {
  const [first, later] = [clockHall(), hallway(clockHall() + 1)];
  const game = enter(HOTEL, later);
  game.spawnWakeup();
  const follower = enter(HOTEL, first, { multiplayer: { mode: 'client', party: { leader: 'Ada' }, myId: 'Ben', remotePlayers: new Map(), broadcast() {}, decidesMonsters: () => false } });
  follower.spawnWakeup(follower.currentRoomData, true);
  follower.wakeupEntity.state.mode = 'asleep';
  follower.go(later);
  follower.restoreWakeup(game.wakeupNews(), follower.currentRoomData);
  assert.equal(follower.wakeupEntity.room.roomNum, later, 'it did not see this one at all before');
  assert.deepEqual(wakeupAt(follower.wakeupEntity.state), wakeupAt(game.wakeupEntity.state));
});

test('in the Cellars it comes only where the rails run, and its ring calls Clatter', () => {
  const seed = seedForFloor(1203, 2);
  const chamber = layOutHotel(seed).find((room) => room.roomType === 'standard' && createRoomPlan(room.roomNum, seed).variation === 'salon')?.roomNum;
  if (chamber) assert.equal(enter(seed, chamber).spawnWakeup(), false, 'not in a Chamber');
  const room = find(seed, ({ roomType, variation, roomNum }) => roomType === 'standard' && variation !== 'salon' && roomNum >= 59);
  const game = enter(seed, room);
  assert.equal(game.spawnWakeup(), true);
  game.layRails?.(game.currentRoomData);
  game.stand(0, -1.2);
  assert.ok(game.until(() => !game.wakeupEntity, 50));
  assert.equal(game.rushEntity?.kind, 'clatter');
});
