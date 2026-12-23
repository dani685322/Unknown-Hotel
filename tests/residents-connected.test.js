// The Night Auditor and the Runner in the game: in real halls, played through by one and by two games of a party, one of which leads.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';
import { coverMethods } from '../src/entities/coverMethods.js';
import { auditorMethods } from '../src/entities/auditor.js';
import { runnerMethods } from '../src/entities/runner.js';
import { smallOneMethods } from '../src/entities/smallOnes.js';
import { frightMethods } from '../src/entities/frights.js';
import { AUDITOR, AUDIT_WORDS, auditKeepsDoor, owed, ownPlace } from '../src/entities/auditorRules.js';
import { RUNNER_WORDS, STAIR_RUNNER, runnerRooms } from '../src/entities/runnerRules.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { planHallway } from '../src/world/hallway.js';
import { footOf } from '../src/world/furnishings.js';

const elements = new Map();
const element = (id) => {
  if (!elements.has(id)) {
    const classes = new Set(['hidden']);
    elements.set(id, { textContent: '', style: {}, dataset: {}, classList: { add: (c) => classes.add(c), remove: (c) => classes.delete(c), toggle: (c, on = !classes.has(c)) => { classes[on ? 'add' : 'delete'](c); return on; }, contains: (c) => classes.has(c) }, children: [] });
  }
  return elements.get(id);
};
globalThis.document = { getElementById: element };
const FRAME = 1 / 60;
const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];
const HOTEL = 1203;

/** As much of the game as the two need, in a real building. */
function enter(roomNum, { seed = HOTEL, name = 'Ada', ...over } = {}) {
  const hotel = layOutHotel(seed);
  const log = { hits: [], banners: [], sounds: [], sent: [] };
  const game = Object.assign(Object.create({ ...coverMethods, ...auditorMethods, ...runnerMethods, ...legacyEntityMethods, ...smallOneMethods, ...frightMethods }), {
    log, hotel, sessionSeed: seed, floorNow: 1, currentRoomNum: roomNum, firstOpenRoom: roomNum, hotelRooms: new Map(), activeRooms: [], interactables: [],
    scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(), playerPos: new THREE.Vector3(), moveState: {}, inventory: [], selectedSlot: 0, itemLightOn: false, screenShake: 0,
    isHiding: false, isAlive: true, mercy: 0, hp: 100, gold: 0, difficulty: { warning: 1, damage: 1 }, settings: { haloes: true },
    sound: new Proxy({}, { get: (_, sound) => () => log.sounds.push(sound) }),
    multiplayer: { mode: 'solo', party: null, myId: name, remotePlayers: new Map(), broadcast: (message) => log.sent.push(message), decidesMonsters: () => true, isApart: () => false },
    nextEntityId: (kind) => `entity-${kind}`, showBanner: (text) => log.banners.push(text), updateHUD() {}, updateInventoryUI() {}, maybeShowHint: (id) => { log.hint = id; }, reachFor() {}, meet: (id) => { log.met = id; },
    atPeace: () => false, triggerJumpscareVisual(kind) { log.scare = kind; }, dropErrand: () => false, leaveSeat() {},
    damagePlayer(amount, who) { log.hits.push([who, amount]); this.hp -= amount; },
    changeGold(next) { const banked = this.goldBanked || 0; this.gold = next; this.goldBanked = Math.min(banked, next); this.bankedSpent = (this.bankedSpent || 0) + banked - this.goldBanked; },
    consumeItem(id, amount = 1) { const item = this.inventory.find((one) => one.id === id); if (!item) return false; item.charges -= amount; if (item.charges <= 0) this.inventory.splice(this.inventory.indexOf(item), 1); return true; },
    addItem(item) { this.inventory.push(item); return true; },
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
      const room = { ...plan, roomNum: number, origin, hall, colliders, interactables: [], roomLights: [], group: new THREE.Group(), mainDoorPivot: { userData: {} } };
      if (hall && runnerRooms(seed).has(number)) this.layCarpet(room);
      this.hotelRooms.set(number, room);
      return room;
    },
    go(number) { this.currentRoomNum = number; this.currentRoomData = this.createRoom(number); this.activeRooms = this.openRooms().map((one) => this.createRoom(one.roomNum)); this.updateHotelView(); return this.currentRoomData; },
    /** Stands at a place of the hall, in its own measure. */
    stand(x, z) { this.playerPos.set(x, 1.7, this.currentRoomData.origin.z + z); return this; },
    step(seconds = FRAME) { this.clock = (this.clock ?? 0) + seconds; this.updateEntities(seconds, this.clock, new THREE.Vector3(0, 0, -1)); return this; },
    run(seconds) { for (let t = 0; t < seconds; t += FRAME) this.step(); return this; },
    until(done, seconds = 90) { for (let t = 0; t < seconds; t += FRAME) { if (done()) return true; this.step(); } return done(); },
  }, over);
  game.go(roomNum);
  return game;
}
const find = (from, seed = HOTEL, fits = () => true) => layOutHotel(seed).find((room) => ORDINARY.includes(room.roomType) && room.roomNum >= from && createRoomPlan(room.roomNum, seed).variation === 'corridor' && fits(room))?.roomNum;

/** Two games of one party: Ada leads, Ben follows. What either says reaches the other at once. */
function party(roomNum, { gold = [10, 140], seed = HOTEL } = {}) {
  const lead = enter(roomNum, { seed, name: 'Ada', gold: gold[0] });
  const follow = enter(roomNum, { seed, name: 'Ben', gold: gold[1] });
  lead.multiplayer = { ...lead.multiplayer, mode: 'host', party: { leader: 'Ada' } };
  follow.multiplayer = { ...follow.multiplayer, mode: 'client', party: { leader: 'Ada' }, decidesMonsters: () => false };
  const games = [lead, follow];
  const avatar = (of) => ({ name: of.multiplayer.myId, targetPos: of.playerPos.clone(), hp: of.hp, hiding: of.isHiding, gold: of.gold, roomNum: of.currentRoomNum });
  const link = () => {
    for (const [i, game] of games.entries()) {
      const other = games[1 - i];
      game.multiplayer.remotePlayers.set(other.multiplayer.myId, avatar(other));
      for (const message of game.log.sent.splice(0)) {
        (game.log.all ??= []).push(message);
        const copy = JSON.parse(JSON.stringify(message));
        if (copy.type === 'spawnEntity') { if (copy.entityType === 'auditor') other.spawnAuditor(other.currentRoomData, true); if (copy.entityType === 'runner') other.layRunner(other.currentRoomData, { fromNetwork: true }); }
        else if (copy.type === 'puzzle') other.hearCover(copy, game.multiplayer.myId);
      }
    }
  };
  link();
  const step = () => { for (const game of games) game.step(); link(); };
  return { lead, follow, link, step, run(seconds) { for (let t = 0; t < seconds; t += FRAME) step(); }, until(done, seconds = 90) { for (let t = 0; t < seconds; t += FRAME) { if (done()) return true; step(); } return done(); } };
}

// ---------------------------------------------------------------- the Night Auditor
const office = () => find(51);
const bill = () => element('audit-bill');

test('the Night Auditor stands dark until somebody is in its hall, bills them, keeps the door shut, and Q settles up', () => {
  const game = enter(office(), { gold: 140 });
  game.stand(0, -0.4); // still in the doorway
  assert.equal(game.spawnAuditor(), true);
  assert.deepEqual(game.log.sent, [{ type: 'spawnEntity', entityType: 'auditor', room: game.currentRoomNum }]);
  const a = game.auditorEntity;
  game.run(1);
  assert.equal(a.state, null, 'nobody is in the hall yet');
  assert.equal(a.lamp.light.intensity, 0, 'and its lamp is dark');
  assert.equal(game.auditorHoldsDoor(game.currentRoomData), false);
  game.stand(0, -2);
  game.run(1);
  assert.equal(a.state.account, 'Ada');
  assert.equal(a.state.base, 14);
  assert.ok(a.lamp.light.intensity > 0.5, 'the lamp has come on');
  assert.equal(game.log.banners.at(-1), `⚡ ${AUDIT_WORDS.lights(14)}`);
  assert.equal(game.log.met, 'auditor');
  assert.equal(game.log.hint, 'auditor');
  assert.equal(bill().textContent, AUDIT_WORDS.bill(owed(a.state)));
  assert.equal(game.hasAnnouncedMonster(), true);
  assert.equal(game.auditorHoldsDoor(game.currentRoomData), true);
  assert.equal(game.log.banners.at(-1), `🔒 ${AUDIT_WORDS.door}`);
  const due = owed(a.state);
  assert.equal(game.settleAuditor(), true);
  assert.equal(game.gold, 140 - due);
  assert.equal(game.log.banners.at(-1), `✨ ${AUDIT_WORDS.paid(due)}`);
  assert.equal(game.auditorHoldsDoor(game.currentRoomData), false, 'the door is open');
  assert.equal(game.settleAuditor(), false, 'and Q does what it always does again');
  assert.ok(a.coins, 'the coins lie at your feet');
  game.run(0.1);
  assert.equal(bill().textContent, '');
  assert.ok(game.until(() => !game.auditorEntity, 30), 'it fetches them, bows and goes');
  assert.equal(game.log.hits.length, 0);
  assert.ok(!game.interactables.some((item) => item.type.startsWith('auditor')), 'its prompts have gone with it');
});

test('it does not count whoever is still climbing out of a wardrobe, neither you nor a teammate', () => {
  const game = enter(office(), { gold: 140 });
  game.stand(0, -2);
  game.spawnAuditor();
  game.run(0.1);
  const a = game.auditorEntity;
  const front = () => { game.playerPos.set(a.state.x, 1.7, a.state.z + (game.playerPos.z > a.state.z ? 2 : -2)); };
  // In the wardrobe it waits; on the way out you cannot move yet, so it waits on.
  Object.assign(game, { isHiding: true, hideView: { leaving: false } });
  assert.ok(game.until(() => a.state.mode === 'waits', 40));
  Object.assign(game, { isHiding: false, hideView: { leaving: true } });
  front();
  game.run(1.5);
  assert.ok(a.state.charges === 0 && a.state.mode !== 'counts', `it has begun to count (${a.state.mode})`);
  game.hideView = null; // your feet are on the floor
  assert.ok(game.until(() => a.state.mode === 'counts', 10));
  // A teammate's figure that is climbing out, as their game shows it here.
  const two = party(office(), { gold: [0, 140] });
  two.lead.stand(0, -2);
  two.follow.stand(0, -3);
  two.lead.spawnAuditor();
  two.link();
  const climbing = (phase) => two.lead.multiplayer.remotePlayers.forEach((av) => { av.wardrobe = phase ? { phase } : null; });
  const real = two.lead.auditGuests.bind(two.lead);
  two.lead.auditGuests = (room) => { climbing(two.phase); return real(room); };
  two.phase = 'out';
  two.run(8);
  assert.equal(two.lead.auditorEntity.state.account, 'Ben');
  assert.equal(two.lead.auditorEntity.state.charges, 0);
  two.phase = null;
  assert.ok(two.until(() => two.lead.auditorEntity.state.charges > 0, 20));
});

test('whoever stands before its drawer pays the bill and a bruise, and the sign, a receipt or its crank get past it for nothing', () => {
  const caught = enter(office(), { gold: 140 });
  caught.stand(0, -2);
  caught.spawnAuditor();
  assert.ok(caught.until(() => caught.log.hits.length > 0, 40), 'standing still, it gets you');
  assert.deepEqual(caught.log.hits, [['The Night Auditor', AUDITOR.damage]]);
  assert.ok(caught.gold < 140 && caught.gold >= 140 - 40);
  assert.equal(caught.log.scare, 'auditor');
  assert.equal(caught.auditorHoldsDoor(caught.currentRoomData), false);

  const receipt = enter(office(), { gold: 140, inventory: [{ id: 'receipt', name: 'Paid receipt', charges: 1, maxCharges: 2 }] });
  receipt.stand(0, -2);
  receipt.spawnAuditor();
  receipt.run(0.5);
  assert.equal(receipt.settleAuditor(), true);
  assert.deepEqual([receipt.gold, receipt.inventory.length], [140, 0]);
  assert.equal(receipt.log.banners.at(-1), `✨ ${AUDIT_WORDS.receipt}`);
  assert.ok(receipt.until(() => !receipt.auditorEntity, 10));

  const sign = enter(office(), { gold: 140, inventory: [{ id: 'crucifix', name: 'Do Not Disturb sign', charges: 1, maxCharges: 1 }], signUp: 0 });
  sign.stand(0, -2);
  sign.spawnAuditor();
  sign.run(0.5);
  assert.equal(sign.settleAuditor(), false, 'with the sign in your hand, Q holds it up');
  assert.ok(sign.until(() => sign.auditorEntity.state.mode === 'counts', 40));
  sign.signUp = 30;
  assert.ok(sign.until(() => !sign.auditorEntity, 10));
  assert.deepEqual([sign.gold, sign.log.hits.length, sign.inventory.length], [140, 0, 0]);

  const crank = enter(office(), { gold: 140 });
  crank.stand(0, -2);
  crank.spawnAuditor();
  const a = crank.auditorEntity;
  assert.ok(crank.until(() => a.state?.mode === 'counts', 40));
  // step out of its lane to the side of its crank, wait for the miss, and pull it while it stands
  const beside = () => { const own = { x: 0.95, z: -0.14 }; const { heading, x, z } = a.state; return { x: x + own.x * Math.cos(heading) + own.z * Math.sin(heading), z: z - own.x * Math.sin(heading) + own.z * Math.cos(heading) }; };
  const aside = beside();
  crank.playerPos.set(aside.x, 1.7, aside.z);
  crank.run(0.1);
  assert.equal(a.items[0].done, false, 'the crank is under your hand');
  assert.equal(a.items[0].desc, AUDIT_WORDS.turning, 'but it turns while it counts');
  a.items[0].onInteract();
  assert.equal(crank.log.banners.at(-1), AUDIT_WORDS.turning);
  assert.ok(crank.until(() => a.state.mode === 'recovers', 10));
  const by = beside();
  crank.playerPos.set(by.x, 1.7, by.z);
  crank.run(FRAME * 2);
  assert.ok(ownPlace(a.state, crank.playerPos).x > AUDITOR.crank.side);
  assert.equal(a.items[0].desc, AUDIT_WORDS.promptDesc);
  a.items[0].onInteract();
  assert.equal(crank.log.banners.at(-1), `✨ ${AUDIT_WORDS.crank}`);
  assert.ok(crank.until(() => !crank.auditorEntity, 10));
  assert.deepEqual([crank.gold, crank.log.hits.length], [140, 0]);
});

test('in a party the leader decides and the other merges: the same account, the same bill, and a friend may settle it at its drawer', () => {
  const two = party(office());
  two.lead.stand(1.2, -1.5);
  two.follow.stand(-0.5, -3);
  two.link();
  assert.equal(two.lead.spawnAuditor(), true);
  two.link();
  assert.ok(two.follow.auditorEntity && !two.follow.auditorEntity.state, 'the other sets down its own, dark');
  two.run(1);
  const [theirs, ours] = [two.follow.auditorEntity.state, two.lead.auditorEntity.state];
  assert.deepEqual([ours.account, ours.base], ['Ben', 14], 'the richest');
  assert.deepEqual([theirs.account, theirs.base], [ours.account, ours.base]);
  assert.equal(two.follow.log.banners.at(-1), `⚡ ${AUDIT_WORDS.lights(14)}`);
  assert.equal(two.lead.log.banners.at(-1), `⚡ ${AUDIT_WORDS.lightsFor('Ben', 14)}`);
  two.run(2);
  assert.ok(Math.hypot(theirs.x - ours.x, theirs.z - ours.z) < 0.6, 'walking to the same place');
  const drawer = two.lead.auditorEntity.items[1];
  assert.equal(drawer.done, false, 'the friend is offered the drawer');
  assert.equal(two.follow.auditorEntity.items[1].done, true, 'its guest is not: they have Q');
  two.lead.gold = 100;
  const due = owed(ours);
  drawer.onInteract();
  assert.equal(two.lead.gold, 100 - due);
  two.run(0.2);
  assert.equal(two.follow.auditorHoldsDoor(two.follow.currentRoomData), false, 'open for both');
  assert.ok(two.follow.log.banners.includes(`✨ ${AUDIT_WORDS.paidFor('Ada', due)}`));
  assert.ok(two.until(() => !two.lead.auditorEntity && !two.follow.auditorEntity, 40), 'and both see it go');
  assert.ok(two.lead.log.all.some((message) => message.what === 'audit' && message.used), 'the payer reaches out');
});

test('in a party the guest it audits is judged by their own game, and whoever comes late is given the same visit', () => {
  const two = party(office());
  two.lead.stand(1.6, -1.5);
  two.follow.stand(0, -3);
  two.link();
  two.lead.spawnAuditor();
  assert.ok(two.until(() => two.follow.log.hits.length > 0, 40), 'standing still in the other game');
  assert.equal(two.lead.log.hits.length, 0, 'never the friend');
  assert.ok(two.until(() => two.lead.log.banners.includes(`⚡ ${AUDIT_WORDS.caughtOther('Ben')}`), 3), 'the leader hears of it');
  assert.ok(two.until(() => !two.lead.auditorEntity && !two.follow.auditorEntity, 10));

  const late = party(office());
  late.lead.stand(1.6, -2);
  late.lead.gold = 140;
  late.follow.stand(0, -0.3);
  late.lead.spawnAuditor();
  late.lead.run(3);
  late.lead.log.sent.length = 0;
  late.follow.auditorEntity && late.follow.clearAuditor();
  late.follow.multiplayer.party = { leader: 'Ada', send: () => {} };
  late.follow.coverAsked = performance.now() + 4000;
  late.follow.restoreCover(JSON.parse(JSON.stringify(late.lead.coverState())), 'Ada');
  assert.ok(late.follow.auditorEntity?.state, 'the late one has it');
  assert.equal(late.follow.auditorEntity.state.account, 'Ada');
  assert.equal(owed(late.follow.auditorEntity.state), owed(late.lead.auditorEntity.state));
  assert.equal(auditKeepsDoor(late.follow.auditorEntity.state), true);
});

test('the way on to the next hall takes it away, and everything afresh clears it', () => {
  const game = enter(office(), { gold: 0 });
  game.stand(0, -2);
  game.spawnAuditor();
  game.run(3);
  assert.equal(game.auditorEntity?.state.why ?? 'gone', 'nil', 'an empty purse: it bows and goes');
  assert.ok(game.log.banners.includes(AUDIT_WORDS.nil) || game.until(() => game.log.banners.includes(AUDIT_WORDS.nil), 3));
  const other = enter(office(), { gold: 50 });
  other.stand(0, -2);
  other.spawnAuditor();
  other.run(1);
  other.clearRoomBoundEntities();
  assert.equal(other.auditorEntity, null);
  assert.equal(other.leavingEntities.length, 1, 'it takes its leave');
  other.spawnAuditor();
  other.clearAllEntities();
  assert.equal(other.auditorEntity, null);
  assert.equal(bill().textContent, '');
});

// ---------------------------------------------------------------- the Runner
/** A run whose hotel has a carpet in a plain corridor. */
const laid = (() => {
  for (let seed = 1; seed < 400; seed++) for (const room of runnerRooms(seed)) if (createRoomPlan(room, seed).variation === 'corridor' && createRoomPlan(room, seed).roomType === 'standard') return { seed, room };
  return null;
})();
/** A place on the far end of its carpet, in the hall's own measure. */
const farEnd = (game) => -game.currentRoomData.length + STAIR_RUNNER.ends + 2;

test('the Runner lies where the seed says, stirs under whoever walks on its far end, and rolls them up', () => {
  const game = enter(laid.room, { seed: laid.seed });
  const { runner } = game.currentRoomData;
  assert.ok(runner, 'laid with its hall');
  game.stand(1.8, farEnd(game));
  game.run(3);
  assert.equal(runner.state.mode, 'lies', 'beside it nothing happens');
  game.stand(0, farEnd(game));
  game.step();
  assert.equal(runner.state.mode, 'stirs');
  assert.equal(game.log.banners.at(-1), `⚡ ${RUNNER_WORDS.warning}`);
  assert.deepEqual([game.log.met, game.log.hint], ['runner', 'runner']);
  assert.equal(game.hasAnnouncedMonster(), true);
  assert.equal(game.bigOneAbout(), true);
  assert.ok(game.until(() => Boolean(game.rolled), 10), 'standing still on it');
  assert.deepEqual(game.log.hits, [['The Runner', STAIR_RUNNER.bite]]);
  assert.equal(game.isHiding, true);
  assert.equal(game.log.banners.at(-1), `⚡ ${RUNNER_WORDS.caught}`);
  game.rockRoll(-1);
  assert.equal(game.rolled.captive.rocks, 0, 'no rocking while it rolls');
  assert.ok(game.until(() => runner.state.mode === 'rests', 15));
  assert.ok(Math.abs(game.playerPos.z - (runner.state.near - STAIR_RUNNER.tongue + STAIR_RUNNER.tuck)) < 0.2, 'carried back toward the door you came in by');
  for (let i = 0; i < STAIR_RUNNER.rocks; i++) game.rockRoll(i % 2 ? 1 : -1);
  assert.equal(game.rolled, null);
  assert.equal(game.isHiding, false);
  assert.equal(game.log.banners.at(-1), `✨ ${RUNNER_WORDS.rocked}`);
  assert.equal(runner.state.mode, 'flat', 'it has let go and lies down');
  assert.ok(Math.abs(game.playerPos.x) > 1.2, 'put down beside it');
  assert.equal(game.runnerEntity === null || game.runnerEntity === undefined, false);
  game.step();
  assert.equal(game.runnerEntity, null, 'spent');
});

test('stepped off in time, nothing happens; left inside, it squeezes and lets go after six seconds', () => {
  const off = enter(laid.room, { seed: laid.seed });
  off.stand(0, farEnd(off));
  off.run(0.6);
  off.stand(1.8, farEnd(off));
  off.run(12);
  assert.deepEqual([off.log.hits.length, off.currentRoomData.runner.state.mode], [0, 'rests']);

  const held = enter(laid.room, { seed: laid.seed });
  held.stand(0, farEnd(held));
  assert.ok(held.until(() => Boolean(held.rolled), 10));
  assert.ok(held.until(() => !held.rolled, 30));
  assert.equal(held.log.banners.at(-1), `✨ ${RUNNER_WORDS.letGo}`);
  assert.equal(held.hp, 100 - STAIR_RUNNER.bite - 5 * STAIR_RUNNER.squeeze, 'forty on Normal at most');
  held.run(3);
  assert.equal(held.currentRoomData.runner.state.mode, 'flat');
});

test('the sign sends it away as it would take you, and everything afresh frees whoever is inside', () => {
  const sign = enter(laid.room, { seed: laid.seed, inventory: [{ id: 'crucifix', charges: 1, maxCharges: 1 }] });
  sign.stand(0, farEnd(sign));
  sign.run(0.3);
  sign.signUp = 30;
  sign.run(8);
  assert.deepEqual([sign.log.hits.length, sign.rolled ?? null, sign.currentRoomData.runner.state.mode], [0, null, 'flat']);

  const cleared = enter(laid.room, { seed: laid.seed });
  cleared.stand(0, farEnd(cleared));
  assert.ok(cleared.until(() => Boolean(cleared.rolled), 10));
  cleared.clearAllEntities();
  assert.deepEqual([cleared.rolled, cleared.isHiding, cleared.currentRoomData.runner.state.held], [null, false, []]);
});

test('in a party the leader wakes it, both see the same roll, and a friend unrolls the one inside', () => {
  const two = party(laid.room, { seed: laid.seed });
  two.lead.stand(1.9, -2);
  two.follow.stand(0, farEnd(two.follow));
  two.link();
  assert.equal(two.follow.currentRoomData.runner.state.mode, 'lies');
  two.follow.run(1); // the other game wakes nothing by itself
  assert.equal(two.follow.currentRoomData.runner.state.mode, 'lies');
  two.step();
  two.step();
  assert.equal(two.follow.currentRoomData.runner.state.mode, 'stirs', 'told by the leader');
  assert.ok(two.until(() => Boolean(two.follow.rolled), 10));
  assert.ok(two.lead.currentRoomData.runner.state.held.includes('Ben'), 'the leader knows who is inside');
  assert.ok(two.lead.log.banners.includes(`⚡ ${RUNNER_WORDS.held('Ben')}`));
  assert.ok(two.until(() => two.lead.currentRoomData.runner.state.mode === 'rests' && two.follow.currentRoomData.runner.state.mode === 'rests', 15));
  const roll = two.lead.currentRoomData.runner;
  assert.equal(roll.item.done, false, 'the friend is offered to unroll it');
  two.lead.stand(1.2, roll.item.worldPos.z - two.lead.currentRoomData.origin.z);
  two.run(0.2);
  roll.item.onInteract();
  two.run(STAIR_RUNNER.unrolls + 0.2);
  assert.equal(two.follow.rolled, null, 'free again');
  assert.equal(two.follow.log.banners.at(-1), `✨ ${RUNNER_WORDS.unrolled('Ada')}`);
  assert.equal(two.lead.log.banners.at(-1), `✨ ${RUNNER_WORDS.done}`);
  assert.deepEqual([roll.state.mode, two.follow.currentRoomData.runner.state.mode], ['flat', 'flat']);
  assert.ok(two.follow.log.hits.length <= 2, 'the tuck, and at most one squeeze while the friend kept still');
});

test('whoever leaves while rolled up does not stay in the carpet on the others\' screens', () => {
  const two = party(laid.room, { seed: laid.seed });
  two.lead.stand(1.9, -2);
  two.follow.stand(0, farEnd(two.follow));
  assert.ok(two.until(() => Boolean(two.follow.rolled), 12));
  const roll = two.lead.currentRoomData.runner;
  assert.ok(two.until(() => roll.state.mode === 'rests', 15));
  assert.ok(two.lead.newcomerAbout('runner') && two.lead.hasAnnouncedMonster(), 'somebody is inside');
  // Ben's page is closed: no more word of him, and none that he is out.
  two.lead.multiplayer.remotePlayers.delete('Ben');
  two.lead.letGoOfMate('Ben');
  assert.deepEqual([roll.state.held, roll.state.mode], [[], 'flat']);
  two.lead.step();
  assert.equal(two.lead.runnerEntity, null);
  assert.ok(!two.lead.hasAnnouncedMonster(), 'and the house is quiet again');
  assert.equal(roll.item.done, true);
  // Both ways a teammate goes, or comes back afresh, lead here (legacyGame.js).
  const page = fs.readFileSync(new URL('../src/legacyGame.js', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
  assert.match(page.match(/\n {12}removeRemoteAvatar\(id\) \{[\s\S]*?\n {12}\}/)[0], /this\.game\.letGoOfMate\?\.\(id\)/);
  assert.match(page, /if \(avatar\.rolledAt && !rolled\) this\.game\.letGoOfMate\?\.\(pid\);/);
});
