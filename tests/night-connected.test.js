// The night as the game plays it: the clock that strikes, the Night Lamp, the servants' bells, lost things in the drawers, and Mister Lost who swaps.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';

const element = () => ({ textContent: '', style: {}, classList: { add() {}, remove() {}, toggle() {} } });
globalThis.document = {
  getElementById: element,
  createElement: () => ({ getContext: () => new Proxy({}, { get: () => () => ({ addColorStop() {} }), set: () => true }) }),
};
const { nightMethods, BELLS_BRING } = await import('../src/nightMethods.js');
const { shopMethods } = await import('../src/shopMethods.js');
const { closeUpMethods } = await import('../src/closeUpMethods.js');
const { puzzleMethods } = await import('../src/puzzleMethods.js');
const { LOST, MISTER_LOST, creditsOf, lostState, lostThings, shopRoom } = await import('../src/core/lostThings.js');
const { WARES } = await import('../src/data/lostProperty.js');
const { layOutHotel } = await import('../src/world/hotelLayout.js');
const { doorName, lastRoomOf, seedForFloor } = await import('../src/world/floors.js');
const { chooseEntityEncounter } = await import('../src/world/legacyRoomGeneration.js');
const { DRAWERS } = await import('../src/core/closeUp.js');

const SEED = 1203;
const last = (list) => list[list.length - 1];

/** A run that has come as far as `room`. Rooms are built when somebody asks for them, as in the game. */
function run(room, { seed = SEED, saved = null, party = false, over = {} } = {}) {
  const hotel = layOutHotel(seed);
  const log = { banners: [], sounds: [], sent: [], badges: [], cleared: [], built: [], met: 0 };
  const game = Object.assign(Object.create({ ...closeUpMethods, ...puzzleMethods, ...shopMethods, ...nightMethods }), {
    log, hotel, sessionSeed: seed, currentRoomNum: room, firstOpenRoom: room, lastRoom: lastRoomOf(seed), hotelRooms: new Map(), activeRooms: [], interactables: [], movingGates: [], inventory: [], difficulty: { chance: 1, rules: [] },
    playerPos: new THREE.Vector3(0, 1.7, hotel[room].originZ - 9), hp: 0, stamina: 5, gold: 30, revivesLeft: 1, isAlive: false, lastEntityRoom: room - 1, race: null, mercy: 0, viewmodel: { root: {} }, taken: new Map(),
    sound: new Proxy({}, { get: (_, name) => (...all) => { log.sounds.push([name, ...all]); } }), lights: { snap() {} },
    multiplayer: { mode: party ? 'host' : 'solo', myId: 'Ada', party: party ? { leader: 'Ada', send() {} } : null, broadcast: (message) => log.sent.push(message) },
    doorNo: (n) => doorName(n, seed), showBanner: (text) => log.banners.push(text), award: (id) => log.badges.push(id), updateHUD() {}, updateInventoryUI() {}, clearDown() {}, saveRunSnapshot() { log.saved = true; }, updateHotelView() {}, setAir: (one) => { log.air = one.roomNum; },
    clearAllEntities(together) { log.cleared.push(together); this.figureEntity = null; this.conciergeEntity = null; }, spawnFigure() { log.met += 1; }, keepClearOfMonsters() {}, meetConcierge() { log.met += 1; }, maybeShowHint: (id) => { log.hint = id; },
    reachFor() {}, noteDrawer() {}, noteTaken(n, what) { if (!this.taken.has(n)) this.taken.set(n, new Set()); this.taken.get(n).add(what); }, setDoorOpen(pivot, share) { pivot.share = share; }, openErrandExit(errands) { errands.open = true; }, hasAnnouncedMonster: () => false, leaveSeat() {},
    ringNews: () => null, roundNews: () => null, errandState: () => null, restoreRing() {}, restoreRound() {}, restoreErrands() {}, calmBoard() {}, endState: () => ({}), restoreEnds() {}, addItem(item) { this.inventory.push(item); return true; }, roomOfPlayer: () => ({ roomType: 'lostproperty' }), stampCard() {},
    createRoom(n) { if (!this.hotelRooms.has(n)) { log.built.push(n); this.hotelRooms.set(n, { roomNum: n, mainDoorPivot: { userData: {} }, interactables: [], gate: n % 3 ? null : { open: false }, errands: hotel[n].roomType === 'dining' ? { open: false } : null }); } return this.hotelRooms.get(n); },
  }, over);
  game.openNight(saved, false, room);
  game.currentRoomData = game.createRoom(room);
  return game;
}

// ---------------------------------------------------------------- the clock
test('the clock strikes on the first door of every hour, once, and never when you go back', () => {
  const game = run(0);
  const heard = [];
  for (let n = 1; n <= 100; n++) { const before = game.log.sounds.length; game.strikeClock(n); if (game.log.sounds.length > before) heard.push([n, last(game.log.sounds)[1]]); }
  assert.deepEqual(heard.map(([n]) => n), [9, 17, 25, 34, 42, 50, 59, 67, 75, 84, 92, 100]);
  assert.deepEqual(heard.map(([, strokes]) => strokes), [7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5, 6]);
  const count = game.log.sounds.length;
  game.strikeClock(12);
  assert.equal(game.log.sounds.length, count);
  assert.equal(last(game.log.banners), '🕰️ The clock strikes 6 am.');
  assert.equal(run(30).log.sounds.length, 0, 'a run that is loaded in the middle begins quietly');
  const below = run(0, { seed: seedForFloor(SEED, 2) });
  for (let n = 1; n < 100; n++) below.strikeClock(n);
  assert.equal(below.log.sounds.length, 0, 'nobody hears it in the Cellars');
  assert.deepEqual([run(71).atHour(), below.atHour()], [', at 2 am', '']);
});

// ---------------------------------------------------------------- the Night Lamp
test('the Night Lamp, alone: you wake at the last full hour, the rooms stay as they are, and nobody new comes on the way back', () => {
  const game = run(70);
  for (let n = 67; n < 70; n++) game.createRoom(n).mainDoorPivot.userData.opened = true;
  const kept = game.hotelRooms.get(68);
  assert.equal(game.revivePlayer(), true);
  const { originZ, entranceX } = game.hotel[67];
  assert.deepEqual([game.playerPos.x, game.playerPos.z], [entranceX, originZ - 2.2]);
  assert.deepEqual([game.hp, game.isAlive, game.revivesLeft, game.gold], [60, true, 0, 30]);
  assert.deepEqual([game.firstOpenRoom, game.currentRoomNum], [67, 70], 'you walk back through open doors: no room is entered a second time');
  assert.equal(game.hotelRooms.get(68), kept, 'nothing is built anew');
  assert.equal(game.log.air, 67);
  assert.equal(game.assisted, undefined, 'the run still earns badges');
  assert.ok(game.log.saved && game.mercy > 1);
  assert.match(last(game.log.banners), /^✨ The Night Lamp is lit\. It is 2 am again, and the house has noticed\. Every door up to 070 is still open\. That was the last of the oil\.$/);
  assert.ok(Math.abs(game.lampChance() - 0.1) < 1e-9);
  assert.equal(game.revivePlayer(), false, 'once');
  assert.deepEqual(game.inventory, [], 'and no present');
});

test('the Night Lamp: what you carried in a room with a task stays where you fell', () => {
  const put = [];
  const game = run(33, { over: { dropErrand() { put.push(this.playerPos.z); return true; } } });
  const fell = game.playerPos.z;
  game.revivePlayer();
  assert.deepEqual(put, [fell], 'put down before you are somewhere else');
  assert.notEqual(game.playerPos.z, fell);
  const here = run(42, { over: { dropErrand() { put.push('again'); } } });
  here.revivePlayer();
  assert.equal(put.length, 1, 'whoever gets up where they fell keeps it');
});

test('the Night Lamp after loading a saved run: rooms that have been built anew are opened again', () => {
  const game = run(33, { saved: { lampsLit: 1 } });
  assert.equal(game.lampsLit, 1);
  game.revivePlayer();
  assert.equal(game.firstOpenRoom, 25);
  for (let n = 25; n < 33; n++) {
    const room = game.hotelRooms.get(n);
    assert.deepEqual([room.mainDoorPivot.userData.opened, room.mainDoorPivot.share], [true, 1], `Door ${n + 1}`);
    if (room.gate) assert.equal(room.gate.open, true);
    if (room.errands) assert.equal(room.errands.open, true, 'dinner has been served');
  }
  assert.equal(game.currentRoomData.mainDoorPivot.userData.opened, undefined, 'the newest door is still shut');
  assert.ok(Math.abs(game.lampChance() - 0.2) < 1e-9);
});

test('the Night Lamp in the very room of the full hour, in the Cellars and on the Back Stairs', () => {
  const midnight = run(50, { over: { conciergeEntity: {} } });
  const at = midnight.playerPos.z;
  midnight.revivePlayer();
  assert.deepEqual([midnight.playerPos.z, midnight.log.met], [at, 1], 'you get up where you fell, and the Concierge begins again');
  assert.match(last(midnight.log.banners), /You get up where you fell/);
  const later = run(55);
  later.revivePlayer();
  assert.deepEqual([later.firstOpenRoom, later.log.met], [50, 0], 'his round was over, and it stays over');
  const below = run(23, { seed: seedForFloor(SEED, 2) });
  below.revivePlayer();
  assert.equal(below.firstOpenRoom, 18);
  assert.match(last(below.log.banners), /back at Door C18/);
  const stairs = run(20, { seed: seedForFloor(SEED, 3) });
  stairs.revivePlayer();
  assert.equal(stairs.firstOpenRoom, 20);
});

test('the Night Lamp in a party: nobody is moved, and everybody knows that the house is restless', () => {
  const game = run(67, { party: true });
  const at = game.playerPos.z;
  game.revivePlayer();
  assert.deepEqual([game.playerPos.z, game.firstOpenRoom, game.hp, game.log.cleared[0]], [at, 67, 60, true]);
  assert.deepEqual(game.log.sent.map(({ what }) => what), ['lamp']);
  const friend = run(66, { party: true });
  for (let i = 0; i < 9; i++) friend.receivePuzzle(game.log.sent[0], 'Ada');
  assert.equal(friend.lampsLit, 3, 'heard in every room, but nobody can call the whole house by repeating it');
  const late = run(67, { party: true });
  late.restorePuzzles(JSON.parse(JSON.stringify(friend.puzzleState())), 'Ada');
  assert.equal(late.lampsLit, 3, 'also by those who come later');
  for (const lamps of ['2', 1.5, -4, 99, null]) { const one = run(67, { party: true }); one.restorePuzzles({ lamps }, 'Ada'); assert.ok(one.lampsLit >= 0 && one.lampsLit <= 3 && Number.isInteger(one.lampsLit)); }
});

test('visitors come a little more often after the lamp has been lit', () => {
  const count = (chance) => { let all = 0; for (let seed = 1; seed <= 500; seed++) if (chooseEntityEncounter({ roomType: 'standard', variation: 'corridor', roomNum: 40, sessionSeed: seed * 97, lastEntityRoom: 36, chance })) all += 1; return all; };
  assert.ok(count(1.1) > count(1) && count(1.1) < count(1) * 1.25);
  assert.match(fs.readFileSync(new URL('../src/entities/LegacyEntitySystem.js', import.meta.url), 'utf8'), /chance: \(this\.difficulty\?\.chance \?\? 1\) \+ \(this\.lampChance\?\.\(\) \?\? 0\)/);
});

// ---------------------------------------------------------------- the pass key
test('a pass key rings the bells of the whole party, once for each door, and the next visitor comes sooner', () => {
  const game = run(20, { party: true, over: { lastEntityRoom: 19 } });
  game.ringServants();
  game.ringServants();
  assert.deepEqual([game.lastEntityRoom, game.log.sounds.filter(([name]) => name === 'playShiftBells').length, game.log.sent.length], [19 - BELLS_BRING, 1, 1]);
  const leader = run(20, { party: true, over: { lastEntityRoom: 19 } });
  leader.receivePuzzle(game.log.sent[0], 'Ben');
  leader.receivePuzzle(game.log.sent[0], 'Ben');
  assert.equal(leader.lastEntityRoom, 19 - BELLS_BRING);
  assert.equal(leader.log.sent.length, 0, 'it is not told again');
  const elsewhere = run(24, { party: true, over: { lastEntityRoom: 19 } });
  elsewhere.receivePuzzle(game.log.sent[0], 'Ben');
  assert.equal(elsewhere.lastEntityRoom, 19);
  const calls = (lastEntityRoom) => { let all = 0; for (let seed = 1; seed <= 400; seed++) if (chooseEntityEncounter({ roomType: 'standard', variation: 'corridor', roomNum: 21, sessionSeed: seed * 97, lastEntityRoom })) all += 1; return all; };
  assert.equal(calls(19), 0);
  assert.ok(calls(19 - BELLS_BRING) > 240, `${calls(19 - BELLS_BRING)} of 400`);
});

// ---------------------------------------------------------------- lost things
/** The eight drawers of a hall as the game builds them. */
function dressers(game, room) {
  const interactables = [];
  for (const index of [0, 1]) {
    const dresser = new THREE.Group();
    DRAWERS.forEach(({ part }) => { const slider = new THREE.Group(); slider.name = part; dresser.add(slider); });
    game.fitDrawers(dresser, { x: 4, z: -8, rotY: -Math.PI / 2 }, index, room, new THREE.Vector3(), null, interactables);
  }
  return interactables.filter(({ type }) => type === 'drawer');
}

test('a lost thing lies in its drawer, a tag hangs out of it, and once found it is never there again', () => {
  const game = run(1);
  for (const { id, room, drawerIndex } of lostThings(SEED)) {
    const all = dressers(game, room);
    assert.deepEqual(all.filter(({ tag }) => tag).map((drawer) => drawer.drawerIndex), [drawerIndex]);
    const drawer = all.find((one) => one.drawerIndex === drawerIndex);
    assert.deepEqual(drawer.find, { kind: id, lost: true, name: LOST[id].name });
    assert.ok(drawer.junk.every(({ kind }) => kind !== id), 'there is no second one');
    drawer.onInteract();
    assert.equal(drawer.loot.title, LOST[id].name);
    drawer.loot.onInteract();
    assert.equal(last(game.log.banners), `🧳 ${LOST[id].found}`);
    assert.deepEqual([drawer.tag.visible, drawer.looted, drawer.find], [false, true, null]);
    assert.ok(dressers(game, room).every(({ tag, find }) => !tag && !find?.lost), 'also when the room is built again');
  }
  assert.equal(game.lostBag.found.length, 5);
  assert.equal(game.log.hint, 'lost');
  const [one] = lostThings(SEED);
  const loaded = run(one.room + 1, { saved: { lost: lostState(game.lostBag) } });
  assert.deepEqual(loaded.lostBag.found, lostThings(SEED).filter(({ room }) => room <= one.room + 1).map(({ id }) => id), 'a save is believed as far as you have come');
});

const layout = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/lostproperty-layout.json', import.meta.url), 'utf8'));
const office = (over = {}) => {
  const game = run(shopRoom(SEED), { over: { hp: 40, isAlive: true, inventory: [{ id: 'lighter', charges: 10, maxCharges: 100 }], ...over } });
  const items = [];
  game.setupLostProperty(new THREE.Group(), new THREE.Vector3(), layout, items);
  game.playerPos.set(1.2, 1.7, -9);
  return { game, items, wares: items.filter(({ type }) => type === 'ware'), bell: items.find(({ type }) => type === 'bell') };
};
const listen = (game, seconds) => { game.activeRooms = [{ roomType: 'lostproperty' }]; for (let t = 0; t < seconds; t += 0.1) game.updateLostProperty(0.1); };

test('Mister Lost takes no gold: one thing is on the house, and one more for everything you bring', () => {
  const { game, wares, bell } = office();
  assert.ok(wares.every(({ desc }) => /^Take it\./.test(desc) && !/gold|\d/.test(desc)));
  listen(game, 5);
  assert.deepEqual(game.log.banners.map((text) => text.slice(3)), ['“Good evening! Lost Property. Nothing follows you in here.”', MISTER_LOST.welcome]);
  wares[0].onInteract();
  assert.deepEqual([game.gold, game.hp, wares[0].done], [30, 75, true]);
  wares[2].onInteract();
  assert.equal(last(game.log.banners), `🧳 ${MISTER_LOST.bare}`);
  assert.equal(wares[2].done, undefined);
  assert.ok(wares.slice(1).every(({ desc }) => /something for it$/.test(desc)));
  assert.deepEqual(game.log.badges, [], 'for a present there is no badge');
  const things = lostThings(SEED).slice(0, 2).map(({ id }) => id);
  game.lostBag.found.push(...things);
  bell.onInteract();
  bell.onInteract(); // ringing twice does not cut him short
  listen(game, 14);
  things.forEach((id) => assert.ok(game.log.banners.some((text) => text.includes(LOST[id].thanks)), id));
  assert.equal(last(game.log.banners), `🧳 ${MISTER_LOST.choose(2)}`);
  assert.deepEqual(game.log.badges, ['lost_and_found']);
  wares[2].onInteract();
  wares[5].onInteract();
  assert.deepEqual([game.gold, creditsOf(game.lostBag), game.inventory.map(({ id }) => id)], [30, 0, ['lighter', 'lockpick', 'crucifix']]);
  assert.ok(!game.log.sounds.some(([name]) => name === 'playCoins'));
  const again = office({});
  again.game.openNight({ lost: lostState(game.lostBag) }, false, shopRoom(SEED));
  const items = [];
  again.game.setupLostProperty(new THREE.Group(), new THREE.Vector3(), layout, items);
  assert.deepEqual(items.filter(({ gone }) => gone).map(({ once }) => once), ['ware-bandage', 'ware-lockpick', 'ware-crucifix'], 'what you have taken is gone after loading as well');
});

test('nobody loses their choice on something useless, and whoever goes straight to the counter has brought it all the same', () => {
  const { game, wares } = office({ hp: 100 });
  wares[0].onInteract();
  assert.equal(creditsOf(game.lostBag), 1, 'you are not hurt');
  wares[4].onInteract();
  game.lostBag.found.push(lostThings(SEED)[0].id);
  wares[2].onInteract();
  assert.deepEqual([game.lostBag.taken, game.lostBag.brought.length, game.log.badges], [['vitamins', 'lockpick'], 1, ['lost_and_found']]);
  assert.deepEqual(WARES.filter((ware) => 'price' in ware), []);
});

test('a drawer without a lost thing is as it always was', () => {
  const game = run(1);
  const free = [2, 3, 6, 7, 8].filter((room) => !lostThings(SEED).some((thing) => thing.room === room));
  for (const room of free) assert.ok(dressers(game, room).every(({ tag, find, desc }) => !tag && !find?.lost && desc === 'Open'));
});
