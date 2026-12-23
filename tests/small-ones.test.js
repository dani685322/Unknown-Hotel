// Thimble, the Miscount, the Lodger and the Latchling as the game plays them: what they cost, what they say, and that nothing of them is left behind.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';

const element = () => ({ textContent: '', style: {}, hidden: new Set(['hidden']), classList: { add() {}, remove() {}, toggle() {} }, querySelector: () => null });
const parts = new Map();
globalThis.document = {
  getElementById: (id) => { if (!parts.has(id)) parts.set(id, element()); return parts.get(id); },
  createElement: () => ({ getContext: () => new Proxy({}, { get: () => () => ({ addColorStop() {} }), set: () => true }) }),
};
const { closeUpMethods } = await import('../src/closeUpMethods.js');
const { shopMethods } = await import('../src/shopMethods.js');
const { legacyEntityMethods } = await import('../src/entities/LegacyEntitySystem.js');
const { smallOneMethods } = await import('../src/entities/smallOnes.js');
const { LATCHLING, LODGER, MISCOUNT, SMALL_WORDS, THIMBLE, createLodger, miscountAt } = await import('../src/entities/smallRules.js');
const { layOutHotel } = await import('../src/world/hotelLayout.js');
const { seedForFloor } = await import('../src/world/floors.js');

const SEED = 1203;
const FRAME = 1 / 60;
const kindOf = (type) => layOutHotel(SEED).find((room) => room.roomType === type && room.roomNum > 4).roomNum;

/** As much of the game as the small ones need, in one hall of a real building. */
function enter(roomNum = kindOf('standard'), over = {}) {
  const hotel = layOutHotel(SEED);
  const { originZ, width, length } = hotel[roomNum];
  const log = { banners: [], sounds: [], hits: [], met: [], sent: [], reached: 0 };
  const origin = new THREE.Vector3(0, 0, originZ);
  const room = { roomNum, roomType: hotel[roomNum].roomType, origin, width, length, colliders: [], interactables: [], roomLights: [] };
  const game = Object.assign(Object.create({ ...closeUpMethods, ...shopMethods, ...legacyEntityMethods, ...smallOneMethods }), {
    log, hotel, sessionSeed: SEED, currentRoomNum: roomNum, firstOpenRoom: roomNum, currentRoomData: room, activeRooms: [room], interactables: [], hotelRooms: new Map([[roomNum, room]]),
    scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(), playerPos: new THREE.Vector3(0, 1.7, originZ - 3), camHeight: 1.72, yaw: 1, pitch: 0.2, moveState: {}, inventory: [], selectedSlot: 0, screenShake: 0,
    hp: 100, gold: 0, goldBanked: 0, bankedSpent: 0, isAlive: true, isHiding: false, difficulty: { damage: 1, chance: 1, warning: 1 }, lodger: createLodger(),
    sound: new Proxy({}, { get: (_, name) => () => { log.sounds.push(name); } }),
    multiplayer: { mode: 'solo', party: null, broadcast: (message) => log.sent.push(message) },
    showBanner: (text) => log.banners.push(text), updateHUD() {}, meet: (id) => log.met.push(id), noteGold() {}, flyCoins() {}, reachFor() { log.reached += 1; }, nextEntityId: (kind) => kind, noteDrawer() {}, noteTaken() {}, wardrobeTaken: () => false, dropErrand: () => false, leaveSeat() {},
    setDoorOpen(pivot, share) { pivot.share = share; }, damagePlayer(amount, who, tip) { log.hits.push([who, amount, tip]); this.hp -= amount; if (this.hp <= 0) this.isAlive = false; },
    run(seconds, each = null) { for (let t = 0; t < seconds; t += FRAME) { each?.(t); this.updateHideView(FRAME); this.updateSmallOnes(FRAME); } return this; },
  }, over);
  return game;
}
const seconds = (file, clip) => {
  const bytes = fs.readFileSync(new URL(`../src/assets/creatures/${file}.glb`, import.meta.url));
  const { animations, accessors } = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  return Math.max(...animations.find(({ name }) => name === clip).samplers.map(({ input }) => accessors[input].max[0]));
};
const last = (list) => list[list.length - 1];

// ---------------------------------------------------------------- the Lodger
const wardrobe = (game, x = -4) => ({ x, z: game.currentRoomData.origin.z - 8, rotY: Math.PI / 2, left: null, right: null });
const climbIn = (game, closet = wardrobe(game)) => { game.toggleClosetHide(closet); game.run(1); return closet; };

test('the Lodger: rent of 2, 4 and 8 gold keeps you inside, and then he needs his wardrobe back', () => {
  const game = enter(undefined, { gold: 20 });
  climbIn(game);
  const paid = [];
  let out = 0;
  game.run(60, (t) => {
    if (!game.isHiding) { out ||= t; return; }
    if (game.lodger.asks) { const before = game.gold; assert.equal(game.payLodger(), true); if (game.gold < before) paid.push(before - game.gold); }
  });
  assert.deepEqual(paid, [2, 4, 8]);
  assert.equal(game.gold, 6);
  assert.ok(out > 24 && out < 30, `out after ${out.toFixed(1)} s`);
  assert.deepEqual(game.log.hits, [], 'and nobody is hurt');
  assert.equal(last(game.log.banners), `🚪 ${SMALL_WORDS.lodger.full}`);
  assert.equal(game.hideView, null, 'you stand in the hall again');
  assert.deepEqual(new Set(game.log.met), new Set(['hide']));
});

test('the Lodger: without gold the door is held open for you after ten seconds, and it does not hurt', () => {
  const game = enter(undefined, { gold: 1 });
  const closet = climbIn(game);
  game.run(5.2);
  assert.ok(game.lodger.asks && game.log.sounds.includes('playThreeKnocks'));
  assert.match(last(game.log.banners), /2 gold/);
  assert.equal(game.payLodger(), true);
  assert.equal(last(game.log.banners), SMALL_WORDS.lodger.poor);
  game.run(LODGER.opens - LODGER.knocks + 1.4);
  assert.deepEqual([game.isHiding, game.gold, game.hp, game.log.hits.length], [false, 1, 100, 0]);
  assert.ok(Math.abs(game.playerPos.x - closet.x - 1.3) < 1e-6, 'before the wardrobe');
  assert.equal(game.scene.children.length, 0, 'his coats hang in there and nowhere else');
  assert.equal(game.payLodger(), false, 'outside Q does what it always does');
});

test('the Lodger keeps still while the Rosace, the Girandole or Gloam is about, also when he is just opening the door', () => {
  for (const slot of ['rushEntity', 'gloamEntity']) {
    const game = enter(undefined, { gold: 0 });
    game[slot] = { mesh: new THREE.Group() };
    climbIn(game);
    game.run(40);
    assert.equal(game.isHiding, true);
    assert.ok(!game.log.sounds.includes('playThreeKnocks'));
    game[slot] = null;
    game.run(5.6 + 0.2);
    assert.equal(game.isHiding, true, 'there is time to climb out by yourself');
    for (let i = 0; i < 900 && !(game.lodgerWaits > 0); i++) game.run(FRAME * 0.5);
    game[slot] = { mesh: new THREE.Group() };
    game.run(20);
    assert.equal(game.isHiding, true, 'nobody is put out in front of something big');
  }
});

test('a wardrobe ends his visit whichever way you leave it', () => {
  const game = enter(undefined, { gold: 9 });
  climbIn(game);
  game.run(7);
  assert.ok(game.lodger.asks);
  game.toggleClosetHide();
  assert.deepEqual([game.lodger.asks, game.lodger.wardrobe], [false, null]);
  game.run(1);
  climbIn(game);
  game.forgetCloset(); // teleports and slamming doors
  assert.deepEqual([game.isHiding, game.lodger.wardrobe, game.scene.children.length], [false, null, 0]);
});

// ---------------------------------------------------------------- the Miscount
const twoDoors = (over) => {
  const game = enter(kindOf('dupe'), over);
  const { exitX } = game.hotel[game.currentRoomNum];
  const door = { pivot: new THREE.Group(), plug: new THREE.Group(), x: -exitX, room: game.currentRoomData };
  game.playerPos.set(door.x, 1.7, game.currentRoomData.origin.z - game.currentRoomData.length + 1.8);
  return { game, door };
};

test('the Miscount: through the false door you come in by the entrance again, 10 gold poorer and unhurt', () => {
  for (const [gold, left] of [[34, 24], [10, 0], [4, 0], [0, 0]]) {
    const { game, door } = twoDoors({ gold });
    game.openFalseDoor(door);
    assert.equal(door.plug.visible, false);
    game.openFalseDoor(door); // a second press changes nothing
    let darkest = 0;
    game.run(MISCOUNT.ends + 0.1, () => {
      const before = game.playerPos.z;
      darkest = Math.max(darkest, game.darkness ?? 0);
      if (Math.abs(before - (game.seen ?? before)) > 3) assert.equal(game.darkness, 1, 'nobody sees how you change places');
      game.seen = before;
    });
    assert.equal(darkest, 1);
    const { origin, roomNum } = game.currentRoomData;
    assert.ok(Math.abs(game.playerPos.x - game.hotel[roomNum].entranceX) < 1e-9 && Math.abs(game.playerPos.z - origin.z + 2.2) < 0.01, `at ${game.playerPos.z - origin.z}`);
    assert.deepEqual([game.gold, game.hp, game.yaw, game.miscount, game.darkness], [left, 100, 0, null, 0]);
    assert.deepEqual([door.plug.visible, door.pivot.share, game.scene.children.length], [true, 0, 0], 'the door is shut again, and nothing stands behind it');
    assert.equal(last(game.log.banners), `🚪 ${SMALL_WORDS.miscount.again(gold - left)}`);
    game.openFalseDoor(door);
    assert.ok(game.miscount, 'whoever has learned nothing may do it again');
  }
});

test('the Miscount: nobody is hurt or left in the dark when something else comes in between', () => {
  const { game, door } = twoDoors({ gold: 30 });
  game.openFalseDoor(door);
  assert.ok(game.mercy > MISCOUNT.ends, 'nothing can hurt you while you cannot move');
  game.run(1);
  game.endMiscount(); // you have fallen, or somebody has brought you elsewhere
  assert.deepEqual([game.darkness, game.miscount, door.plug.visible, game.gold], [0, null, true, 30]);

  const late = twoDoors({ gold: 30 });
  late.game.openFalseDoor(late.door);
  late.game.run(0.8);
  late.game.firstOpenRoom += 1; // a teammate has opened a door that shuts behind everybody
  late.game.playerPos.set(1, 1.7, -999);
  late.game.run(2);
  assert.deepEqual([late.game.gold, late.game.miscount, late.game.darkness], [30, null, 0]);
});

test('the Miscount keeps away from the Back Stairs, where the coats would stand in the door you come in by', () => {
  for (let i = 1; i <= 40; i++) assert.ok(layOutHotel(seedForFloor(i * 31, 3)).every(({ roomType }) => roomType !== 'dupe'));
});

test('the Miscount turns only the leaf and its plate round, and the door still hangs on its hinges', () => {
  const game = enter();
  const pivot = new THREE.Group();
  const [leaf, plate, handle] = [1.05, 1.05, 1.9].map((x) => { const part = new THREE.Object3D(); part.position.x = x; pivot.add(part); return part; });
  game.turnDoorRound(pivot);
  assert.deepEqual([leaf, plate, handle].map((part) => [Math.round(part.position.x * 100) / 100, part.scale.x]), [[1.05, -1], [1.05, -1], [0.2, -1]]);
  const page = fs.readFileSync(new URL('../src/legacyGame.js', import.meta.url), 'utf8');
  assert.match(page, /createDoorAssembly\(nextNumStr, false\)/, 'both doors carry the right number');
  assert.doesNotMatch(page, /fakeNumStr|dupeSprung|hide-warning|hideTimer/);
});

test('the scene behind the false door is dark long enough to change places in it', () => {
  assert.equal(miscountAt(MISCOUNT.there - 0.02).dark, 1);
  assert.equal(miscountAt(MISCOUNT.there + 0.1).dark, 1);
  assert.equal(miscountAt(0.6).dark, 0, 'first you see the old doors');
  assert.equal(miscountAt(MISCOUNT.ends).dark, 0);
});

// ---------------------------------------------------------------- Thimble
/** A real drawer of a dresser against a side wall, with him in it. */
const drawer = (game, x = -4.4, z = -5) => Object.assign(game.fitDrawers(new THREE.Group(), { x, z, rotY: x < 0 ? Math.PI / 2 : -Math.PI / 2 }, 0, game.currentRoomNum, game.currentRoomData.origin, null, [])[0], { find: { kind: 'spider' } });
const wake = (game, ...at) => { const one = drawer(game, ...at); game.currentRoomData.interactables.push(one); one.onInteract(); return one; };

test('Thimble: he takes five, runs to the far corner, and pays ten to whoever catches him', () => {
  const game = enter(undefined, { gold: 12 });
  wake(game);
  assert.equal(game.gold, 7);
  assert.match(game.log.banners[0], /borrowed 5 gold/);
  assert.equal(game.thimble.item.done, true);
  game.run(8);
  const { item, state, mesh } = game.thimble;
  assert.equal(state.mode, 'ticks');
  assert.ok(mesh.position.z < game.currentRoomData.origin.z - game.currentRoomData.length + 3, 'the end of the hall that is farther away');
  assert.equal(item.done, true, 'out of reach');
  game.grabThimble();
  assert.equal(game.gold, 7);
  game.playerPos.set(mesh.position.x * 0.7, 1.7, mesh.position.z + 0.8);
  game.run(FRAME);
  assert.equal(item.done, false);
  assert.ok(Math.hypot(1.72 - 0.15, Math.hypot(mesh.position.x * 0.3, 0.8)) < item.reach, 'E finds him from up here');
  item.onInteract();
  assert.equal(game.gold, 17);
  assert.equal(game.thimble, null);
  assert.ok(!game.interactables.includes(item) && !game.currentRoomData.interactables.includes(item));
  assert.deepEqual(game.log.hits, [], 'no damage');
  game.updateLeavingEntities(1);
  assert.equal(game.scene.children.length, 0);
});

test('Thimble hops out into the hall, not back into the dresser or the wall', () => {
  for (const x of [-4.4, 4.4]) {
    const game = enter();
    const one = wake(game, x);
    assert.ok(one.open && one.looted);
    const { from, lands, state, mesh } = game.thimble;
    const out = (at) => (at.x - x) * -Math.sign(x); // metres from the middle of the dresser, which is 0.6 m deep to each side
    assert.ok(out(from) > 0.6 && out(lands) > 1.2 && out(lands) < 1.6, `from ${out(from).toFixed(2)} to ${out(lands).toFixed(2)}`);
    assert.ok(Math.abs(from.z - lands.z) < 1e-6 && from.y > 0.9);
    game.run(THIMBLE.hops);
    assert.ok(out(mesh.position) > 1, 'he comes down before the open drawer');
    assert.equal(state.mode, 'runs');
  }
});

test('Thimble: gold that was in the bank already is not paid a second time', () => {
  const game = enter(undefined, { gold: 40, goldBanked: 40 });
  wake(game);
  assert.deepEqual([game.gold, game.goldBanked, game.bankedSpent], [35, 35, 5]);
  game.run(7);
  game.playerPos.set(game.thimble.mesh.position.x, 1.7, game.thimble.mesh.position.z);
  game.run(FRAME);
  game.grabThimble();
  assert.deepEqual([game.gold, game.goldBanked, game.bankedSpent], [45, 40, 0], 'only the five he adds are new');
});

test('Thimble: after twelve seconds, or when you leave the hall, he and the gold are gone', () => {
  for (const leave of [false, true]) {
    const game = enter(undefined, { gold: 3 });
    wake(game);
    assert.equal(game.gold, 0);
    game.run(leave ? 2 : 0.5 + 6 + THIMBLE.ticks);
    if (leave) { game.playerPos.z = game.currentRoomData.origin.z - game.currentRoomData.length - 1; game.run(FRAME); }
    assert.equal(game.thimble, null);
    assert.equal(last(game.log.banners), SMALL_WORDS.thimble.gone);
    assert.equal(game.gold, 0);
    game.updateLeavingEntities(1);
    assert.equal(game.scene.children.length, 0);
  }
  const poor = enter(undefined, { gold: 0 });
  wake(poor);
  assert.match(poor.log.banners[0], /you have none/);
  poor.clearSmallOnes();
  assert.deepEqual([poor.thimble, poor.scene.children.length, poor.currentRoomData.interactables.length], [null, 0, 1]);
});

// ---------------------------------------------------------------- the Latchling
const walk = (game, speed) => () => { game.playerPos.z -= speed * FRAME; };

test('the Latchling hangs on the camera and lets go of whoever stands still, for three coins', () => {
  const game = enter(undefined, { gold: 20 });
  game.spawnScreech();
  assert.deepEqual(game.log.sent, [{ type: 'spawnEntity', entityType: 'screech', room: game.currentRoomNum }], 'everybody in the room gets one');
  assert.equal(game.screechEntity.mesh.parent, game.camera);
  game.run(1, walk(game, 6.25));
  assert.ok(game.screechEntity);
  game.run(LATCHLING.still + 0.05);
  assert.deepEqual([game.screechEntity, game.gold, game.hp], [null, 17, 100]);
  assert.equal(last(game.log.banners), `✨ ${SMALL_WORDS.latchling.leaves(3)}`);
  game.updateLeavingEntities(1);
  assert.equal(game.camera.children.length, 0);
});

test('the Latchling pinches whoever walks on, four times at most, and costs 32 at most', () => {
  const game = enter(undefined, { gold: 20 });
  game.spawnScreech(true);
  assert.deepEqual(game.log.sent, []);
  game.run(14, walk(game, 6.25));
  assert.deepEqual(game.log.hits.map(([who, amount]) => [who, amount]), Array.from({ length: 4 }, () => ['The Latchling', 8]));
  assert.equal(game.log.hits[0][2], SMALL_WORDS.latchling.tip);
  assert.deepEqual([game.hp, game.gold, game.screechEntity], [68, 20, null], 'and then it keeps no coin');
});

test('the Latchling: a teleport is no walk, danger makes it hold its breath, and the door sign sends it away', () => {
  const game = enter(undefined, { gold: 0 });
  game.spawnScreech(true);
  game.rushEntity = { mesh: new THREE.Group() };
  game.run(9, walk(game, 8.8));
  assert.deepEqual(game.log.hits, []);
  game.rushEntity = null;
  game.playerPos.z += 60;
  game.run(FRAME);
  assert.equal(game.screechEntity.state.still, FRAME, 'put down somewhere else');
  let used = 0;
  game.tryCrucifixBanish = () => { used += 1; return true; };
  game.run(3, walk(game, 6.25));
  assert.deepEqual([used, game.log.hits.length, game.screechEntity], [1, 0, null]);
});

// ---------------------------------------------------------------- their movements
test('what you see fits what the rules say', () => {
  assert.ok(Math.abs(seconds('timothy', 'hop') - THIMBLE.hops) < 0.03);
  assert.ok(seconds('hide', 'knock') < LODGER.opens - LODGER.knocks, 'he has asked before he opens');
  assert.ok(seconds('dupe', 'wait') > 1.5);
  assert.ok(seconds('latchling', 'bite') < LATCHLING.every);
});
