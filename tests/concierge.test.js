// The Long Corridor at midnight, connected to the game: the calls, the door at the end, the party and saved runs. The rules themselves are in call-rules.test.js.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';
import { conciergeMethods } from '../src/entities/concierge.js';
import { CALLS, CALL_WORDS, readRound } from '../src/entities/callRules.js';
import { placeOf } from '../src/world/floors.js';

globalThis.document = { getElementById: () => ({ classList: { add() {}, remove() {}, toggle() {} } }) }; // nothing can be drawn here
const clock = { ms: 1000 };
Object.defineProperty(performance, 'now', { value: () => clock.ms, configurable: true });

const plan = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/longhall-layout.json', import.meta.url), 'utf8'));
const { width, length } = plan.size;
const START = -900; // where the corridor begins in the building
const HALL = placeOf('longhall', 1);
const methods = { ...legacyEntityMethods, ...conciergeMethods };

/** Just enough of the game to walk through this one corridor, alone or in a party. */
function guest({ id = 'me', party = null, z = -1.2, seed = 7 } = {}) {
  const log = { banners: [], sounds: [], hits: [], sent: [], doors: 0, badges: [], locks: 0 };
  const game = Object.assign(Object.create(methods), {
    log, isAlive: true, godmode: false, mercy: 0, sessionSeed: seed, currentRoomNum: HALL, hp: 100, yaw: 0, pitch: 0, screenShake: 0, signUp: 0, strikesUntil: 0,
    conciergeComes: () => true, // by himself he stays away these days (visits.test.js): these are about his round when he does it
    hotelRooms: new Map(), activeRooms: [], inventory: [], selectedSlot: 0, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(), playerPos: new THREE.Vector3(0, 1.7, START + z),
    multiplayer: {
      party, mode: !party ? 'solo' : party.leader === id ? 'host' : 'client', myId: id, botId: 'bot', remotePlayers: new Map(), broadcast() {},
      decidesMonsters(roomNum) { const leader = this.remotePlayers.get(this.party?.leader); return this.mode !== 'client' || !leader || (leader.roomNum !== roomNum && leader.roomNum !== roomNum - 1); },
    },
    sound: new Proxy({}, { get: (_, name) => () => { log.sounds.push(name); } }),
    showBanner: (text) => log.banners.push(text), updateHUD() {}, reachFor() {}, maybeShowHint() {}, triggerJumpscareVisual: (kind) => { log.scare = kind; }, award: (badge) => log.badges.push(badge),
    nextEntityId: (kind) => `entity-${kind}`, consumeItem(what) { this.inventory = this.inventory.filter((item) => item.id !== what); },
    damagePlayer(amount, by, tip) { log.hits.push([by, amount, tip]); this.hp -= amount; if (this.hp <= 0) this.isAlive = false; },
    tellPuzzle: (what, more) => log.sent.push({ type: 'puzzle', what, ...JSON.parse(JSON.stringify(more)) }),
    build() {
      const door = { type: 'door', title: 'Door 043', desc: 'Open', locked: false, onInteract: () => { log.doors += 1; } };
      const room = { roomNum: HALL, roomType: 'longhall', plan, group: new THREE.Group(), origin: new THREE.Vector3(0, 0, START), width, length, interactables: [door], colliders: [] };
      Object.assign(this, { room, door, currentRoomData: room, activeRooms: [room] });
      this.hotelRooms.set(HALL, room);
      this.numberGuestDoors(room);
      this.meetConcierge(room);
      return room;
    },
  });
  game.build();
  return game;
}
const roundOf = (game) => game.room.calls.round;
const doorsOf = (game) => game.room.calls.hall.doors;
const last = (list) => list.at(-1) ?? '';
const put = (game, x, z) => { game.playerPos.x = x; game.playerPos.z = START + z; };
const step = (game, seconds, dt = 1 / 60, each = null) => { for (let time = 0; time < seconds - 1e-9; time += dt) { clock.ms += dt * 1000; each?.(); game.updateConcierge(dt); } };
const until = (game, mode, most = 20) => { for (let time = 0; time < most && roundOf(game).mode !== mode; time += 1 / 60) step(game, 1 / 60); assert.equal(roundOf(game).mode, mode); };
const goTo = (game, index) => { const { spot } = doorsOf(game)[index]; put(game, spot.x, spot.z); };
/** Stands at the right door for one call. */
const answer = (game) => { until(game, 'calls'); goTo(game, roundOf(game).door); step(game, roundOf(game).left + 0.02); };

test('the clock has the first word, then he calls a room, and running to it is allowed', () => {
  const game = guest();
  game.strikesUntil = clock.ms + 6000;
  put(game, 0, -20);
  step(game, 5.8);
  assert.equal(roundOf(game).mode, 'waits', 'nobody is called while it strikes twelve');
  assert.ok(game.conciergeEntity, 'but he stands there already');
  step(game, 0.4);
  const { door, other, seconds } = roundOf(game);
  assert.equal(last(game.log.banners), `🔔 ${CALL_WORDS.call(doorsOf(game)[door].number)} ${CALL_WORDS.first}`);
  assert.equal(other, null);
  assert.ok(seconds >= CALLS.seconds[0]);
  assert.equal(game.log.sounds.filter((name) => name === 'playConciergeBell').length, 1);
  assert.equal(typeof game.conciergeHolds, 'undefined', 'and nothing slows you down');
});

test('four right doors: he bows each time, says good night, and Door 043 opens', () => {
  const game = guest();
  game.door.onInteract(game.door);
  assert.deepEqual([game.log.doors, last(game.log.banners), game.door.locked], [0, `🔒 ${CALL_WORDS.wait}`, true]);
  put(game, 0, -9);
  for (let call = 1; call <= 4; call++) {
    answer(game);
    assert.equal(roundOf(game).answered, call);
    assert.equal(last(game.log.banners), call < 4 ? `✨ ${CALL_WORDS.right}` : `✨ ${CALL_WORDS.done}`);
    assert.equal(game.door.locked, call < 4);
  }
  assert.equal(game.log.banners.filter((text) => text.includes(CALL_WORDS.two)).length, 2, 'two lamps in the last two calls');
  assert.equal(game.log.sounds.filter((name) => name === 'playConciergeBell').length, 8, 'he rings twice for every call');
  assert.deepEqual([game.log.hits, game.log.badges], [[], ['after_you']]);
  game.door.onInteract(game.door);
  assert.equal(game.log.doors, 1);
  assert.equal(game.door.desc, 'Open');
  // He bows, goes back along the corridor and is gone.
  assert.ok(game.conciergeEntity);
  step(game, 9);
  assert.equal(game.conciergeEntity, null);
  assert.equal(game.room.group.getObjectByName('lantern'), undefined);
});

test('another door, or none, costs 45 and does not count; the sign, god mode and waking up protect you', () => {
  const game = guest();
  put(game, 0, -12);
  until(game, 'calls');
  const { door } = roundOf(game);
  goTo(game, door > 20 ? door - 2 : door + 2);
  step(game, roundOf(game).left + 0.02);
  assert.deepEqual(game.log.hits, [['The Concierge', CALLS.damage, CALL_WORDS.tip]]);
  assert.equal(game.log.scare, 'concierge');
  assert.equal(last(game.log.banners), `⚡ ${CALL_WORDS.wrong} ${CALL_WORDS.again}`);
  assert.equal(roundOf(game).answered, 0);
  for (const over of [{ godmode: true }, { mercy: 1 }, { inventory: [{ id: 'crucifix', charges: 1 }], signUp: 2 }]) {
    const safe = Object.assign(guest(), over);
    put(safe, 0, -12);
    until(safe, 'calls');
    step(safe, roundOf(safe).left + 0.02);
    assert.deepEqual(safe.log.hits, []);
    assert.equal(safe.door.locked, true, 'which does not open the door');
    until(safe, 'calls');
  }
  // One who has been hit still gets out, but without the badge.
  for (let call = 0; call < 4; call++) answer(game);
  assert.deepEqual([game.door.locked, game.log.badges], [false, []]);
});

test('whoever walks from call to call gets out unhurt, whatever the night; whoever stands still never does', () => {
  for (let seed = 1; seed <= 60; seed++) {
    const game = guest({ seed });
    const dt = 1 / 30;
    let heard = 0;
    const walk = () => {
      const round = roundOf(game);
      heard = round.mode === 'calls' ? heard + dt : 0;
      const to = round.mode === 'calls' ? (heard > 0.6 ? doorsOf(game)[round.door].spot : null) : { x: 0, z: 1 - length };
      if (!to) return;
      const [dx, dz] = [to.x - game.playerPos.x, START + to.z - game.playerPos.z];
      const gap = Math.hypot(dx, dz);
      const metres = Math.min(gap, 6.25 * dt);
      if (gap > 0.05) { game.playerPos.x += (dx / gap) * metres; game.playerPos.z += (dz / gap) * metres; game.yaw = dz < 0 ? 0 : Math.PI; }
    };
    let nearest = 9;
    step(game, 60, dt, () => { walk(); const c = game.conciergeEntity; if (c) nearest = Math.min(nearest, Math.hypot(c.mesh.position.x - game.playerPos.x, START + c.mesh.position.z - game.playerPos.z)); });
    assert.deepEqual([game.log.hits.length, game.door.locked], [0, false], `seed ${seed}`);
    assert.ok(nearest > 0.45, `he goes round you, seed ${seed}: ${nearest.toFixed(2)} m`);
  }
  const lazy = guest();
  put(lazy, 0, -12);
  lazy.hp = 1000;
  step(lazy, 60);
  assert.ok(lazy.log.hits.length >= 5 && lazy.door.locked);
});

test('where two lamps burn he stops between them, so he gives nothing away', () => {
  const game = guest();
  put(game, 0, -9);
  answer(game);
  answer(game);
  until(game, 'calls');
  const { door, other } = roundOf(game);
  put(game, 2.2, -0.6); // out of his way
  step(game, roundOf(game).left - 0.4);
  const middle = (doorsOf(game)[door].z + doorsOf(game)[other].z) / 2;
  assert.ok(Math.abs(game.conciergeEntity.mesh.position.z - middle) < 0.6, `${game.conciergeEntity.mesh.position.z} and ${middle}`);
});

test('nothing of the old rule is left: no turning round, no slower walk', () => {
  const read = (file) => fs.readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8');
  const source = ['legacyGame.js', 'entities/concierge.js', 'entities/LegacyEntitySystem.js', 'ui/hud.css', 'audio/hotelSounds.js'].map(read).join('\n');
  for (const old of ['turnRound', 'turn-sign', 'conciergeHolds', 'conciergeRules', 'Turn round', 'blue light']) assert.ok(!source.includes(old), `${old} is still there`);
  const lights = plan.lights.map(({ color }) => color);
  assert.ok(lights.every((color) => { const [r, , b] = [1, 3, 5].map((at) => parseInt(color.slice(at, at + 2), 16)); return b < r; }), `no blue lamp: ${lights}`);
});

// ---------------------------------------------------------------- the party
const PARTY = { code: 'AB', leader: 'ann', seed: 7 };
/** Tells every game where the others stand, and passes on what they have said. */
function share(...games) {
  for (const one of games) for (const other of games) {
    if (one === other) continue;
    const { myId } = one.multiplayer;
    const av = other.multiplayer.remotePlayers.get(myId) ?? { id: myId, targetPos: new THREE.Vector3(), roomNum: HALL };
    Object.assign(av, { hp: one.hp, downed: 0, targetYaw: one.yaw + Math.PI, lastSeen: clock.ms, roomNum: one.currentRoomNum });
    av.targetPos.copy(one.playerPos);
    other.multiplayer.remotePlayers.set(myId, av);
  }
  for (const one of games) { const said = one.log.sent.splice(0); for (const other of games) if (other !== one) said.forEach((msg) => other.hearRound(msg, one.multiplayer.myId)); }
}
const together = (seconds, ...games) => { for (let time = 0; time < seconds - 1e-9; time += 1 / 60) { clock.ms += 1000 / 60; for (const game of games) game.updateConcierge(1 / 60); share(...games); } };

test('a party has one round: the leader calls, everybody is judged by where they stand', () => {
  const [ann, bob] = [guest({ id: 'ann', party: PARTY }), guest({ id: 'bob', party: PARTY })];
  put(ann, 0, -12); put(bob, 1, -11);
  share(ann, bob);
  for (let call = 1; call <= 4; call++) {
    for (let time = 0; time < 12 && roundOf(bob).mode !== 'calls'; time += 0.1) together(0.1, ann, bob);
    assert.deepEqual([roundOf(bob).door, roundOf(bob).other, roundOf(bob).n], [roundOf(ann).door, roundOf(ann).other, call]);
    assert.equal(last(bob.log.banners), last(ann.log.banners));
    goTo(ann, roundOf(ann).door);
    if (call === 2) put(bob, 0, -33); else goTo(bob, roundOf(bob).door);
    if (call === 2 && Math.abs(doorsOf(ann)[roundOf(ann).door].z + 33) < 2) put(bob, 0, -50);
    together(roundOf(ann).left + 0.3, ann, bob);
  }
  assert.deepEqual([ann.door.locked, bob.door.locked], [false, false], 'one who answers is enough for the door');
  assert.deepEqual([ann.log.hits.length, bob.log.hits.length], [0, 1]);
  assert.deepEqual([ann.log.badges, bob.log.badges], [['after_you'], []]);
});

test('only the leader is believed, and nonsense changes nothing', () => {
  const bob = guest({ id: 'bob', party: PARTY });
  const ann = guest({ id: 'ann', party: PARTY });
  put(ann, 0, -12); put(bob, 0, -12);
  share(ann, bob);
  const before = JSON.stringify(roundOf(bob));
  const done = { mode: 'done', n: 4, answered: 4, door: 1, other: null, left: 0, seconds: 0, who: [] };
  bob.hearRound({ room: HALL, round: done }, 'cid');
  bob.hearRound({ room: HALL + 1, round: done }, 'ann');
  for (const round of [null, 7, {}, { ...done, answered: 2 }, { ...done, mode: 'calls', door: 99 }]) bob.hearRound({ room: HALL, round }, 'ann');
  bob.restoreRound(done, 'cid');
  assert.equal(JSON.stringify(roundOf(bob)), before);
  assert.equal(bob.door.locked, true);
  bob.hearRound({ room: HALL, round: done }, 'ann');
  assert.equal(bob.door.locked, false);
});

test('somebody who comes later sees the lamp but is not judged, and finds a finished round finished', () => {
  const ann = guest({ id: 'ann', party: PARTY });
  put(ann, 0, -12);
  until(ann, 'calls');
  ann.log.sent.length = 0;
  const news = JSON.parse(JSON.stringify(ann.roundNews()));
  const cid = guest({ id: 'cid', party: PARTY });
  share(ann, cid);
  cid.restoreRound(news, 'ann');
  assert.deepEqual([roundOf(cid).mode, roundOf(cid).door], ['calls', roundOf(ann).door]);
  assert.equal(cid.log.banners.length, 0, 'nobody waits for them');
  goTo(ann, roundOf(ann).door);
  together(roundOf(ann).left + 0.3, ann, cid);
  assert.deepEqual(cid.log.hits, []);
  const late = guest({ id: 'dan', party: PARTY });
  late.multiplayer.remotePlayers.set('ann', { id: 'ann', targetPos: new THREE.Vector3(0, 0, START - 60), hp: 100, targetYaw: 0, roomNum: HALL, lastSeen: clock.ms });
  late.restoreRound({ ...news, mode: 'done', n: 4, answered: 4 }, 'ann');
  assert.deepEqual([late.door.locked, late.log.banners, late.conciergeEntity], [false, [], null]);
});

test('when the leader leaves, falls or hides the page, the round goes on', () => {
  const [ann, bob] = [guest({ id: 'ann', party: PARTY }), guest({ id: 'bob', party: PARTY })];
  put(ann, 0, -12); put(bob, 0, -12);
  share(ann, bob);
  for (let time = 0; time < 5 && roundOf(bob).mode !== 'calls'; time += 0.1) together(0.1, ann, bob);
  goTo(bob, roundOf(bob).door);
  ann.isAlive = false; ann.hp = 0; // she lies on the floor: the game still calls updateConcierge for her
  together(roundOf(ann).left + 0.3, ann, bob);
  assert.deepEqual([ann.log.hits.length, bob.log.hits.length, roundOf(bob).answered], [0, 0, 1]);
  for (let time = 0; time < 5 && roundOf(bob).mode !== 'calls'; time += 0.1) together(0.1, ann, bob);
  assert.equal(roundOf(bob).n, 2);
  // Now she is gone, and Bob leads.
  Object.assign(bob.multiplayer, { mode: 'host', party: { ...PARTY, leader: 'bob' } });
  bob.multiplayer.remotePlayers.clear();
  answer(bob);
  answer(bob);
  assert.deepEqual([roundOf(bob).answered, roundOf(bob).n], [3, 3]);
  assert.ok(bob.log.sent.length >= 2, 'and tells whoever is still there');
  // A leader whose page is hidden says nothing. After a while nobody waits for her.
  const [eve, fay] = [guest({ id: 'ann', party: PARTY }), guest({ id: 'fay', party: PARTY })];
  put(fay, 0, -12);
  share(eve, fay);
  step(fay, 5);
  assert.equal(roundOf(fay).mode, 'waits');
  step(fay, 1.5);
  assert.equal(roundOf(fay).mode, 'calls');
  assert.equal(fay.log.sent.length, 0, 'but does not speak for the party');
});

test('the message is small enough for the server', () => {
  const ann = guest({ id: 'a'.repeat(24), party: { ...PARTY, leader: 'a'.repeat(24) } });
  for (let i = 0; i < 15; i++) ann.multiplayer.remotePlayers.set(`${i}`.padStart(24, 'b'), { id: `${i}`.padStart(24, 'b'), targetPos: new THREE.Vector3(0, 0, START - 12), hp: 100, targetYaw: 0, roomNum: HALL });
  put(ann, 0, -12);
  until(ann, 'calls');
  assert.equal(roundOf(ann).who.length, 16);
  assert.ok(JSON.stringify(ann.log.sent.at(-1)).length < 4096);
  assert.ok(readRound(ann.room.calls.hall, ann.log.sent.at(-1).round));
});

// ---------------------------------------------------------------- saved runs, falling, and a new building
test('a saved run goes on where it was: answered calls stay answered, a finished round stays finished', () => {
  const game = guest();
  assert.equal(game.roundNews().n, 0);
  put(game, 0, -9);
  answer(game);
  answer(game);
  until(game, 'calls');
  const saved = JSON.parse(JSON.stringify(game.roundNews()));
  const again = guest();
  put(again, 0, -20);
  again.restoreRound(saved);
  assert.deepEqual([roundOf(again).mode, roundOf(again).answered, roundOf(again).n], ['rests', 2, 3], 'the call in between is forgotten');
  step(again, 1);
  assert.equal(again.log.hits.length, 0);
  answer(again);
  answer(again);
  assert.equal(again.door.locked, false);
  const over = guest();
  over.restoreRound(JSON.parse(JSON.stringify(again.roundNews())));
  put(over, 0, -20);
  step(over, 20);
  assert.deepEqual([over.door.locked, over.conciergeEntity, over.log.banners, over.log.hits], [false, null, [], []], 'nobody is called a second time');
  for (const nonsense of [null, undefined, 'done', { mode: 'done' }]) { const fresh = guest(); fresh.restoreRound(nonsense); assert.equal(fresh.door.locked, true); }
});

test('behind Door 043 his round is over: also after loading, and when the Night Lamp wakes you here again', () => {
  for (const newest of [HALL + 1, HALL + 6]) {
    const game = guest();
    game.currentRoomNum = newest; // the run is further on, and this corridor has just been built anew
    game.currentRoomData = { roomNum: newest, roomType: 'standard', group: new THREE.Group() };
    put(game, 0, -2.2);
    step(game, 15);
    assert.deepEqual([game.door.locked, game.conciergeEntity, game.log.banners, game.log.hits, game.roundNews()], [false, null, [], [], null]);
  }
});

test('whoever gets up again in the corridor finds him there, and the last call does not count', () => {
  const game = guest();
  put(game, 0, -9);
  answer(game);
  until(game, 'calls');
  game.isAlive = false;
  game.clearAllEntities(false);
  assert.equal(game.conciergeEntity, null);
  game.isAlive = true;
  game.meetConcierge(game.room);
  assert.ok(game.conciergeEntity);
  assert.deepEqual([roundOf(game).mode, roundOf(game).answered], ['rests', 1]);
  step(game, 2);
  assert.equal(game.log.hits.length, 0);
});

test('a new building has a new round, and nothing of the old one is left', () => {
  const game = guest();
  put(game, 0, -9);
  until(game, 'calls');
  const old = { room: game.room, him: game.conciergeEntity };
  game.clearAllEntities();
  game.hotelRooms.clear();
  game.updateConcierge(1 / 60); // before the new one stands
  assert.equal(game.conciergeEntity, null);
  game.build();
  assert.notEqual(game.conciergeEntity, old.him);
  assert.equal(old.him.mesh.parent, null);
  assert.deepEqual([roundOf(game).mode, roundOf(game).n, game.door.locked], ['waits', 0, true]);
});

test('an administrator can send him away, open the door, and call him back', () => {
  const game = guest();
  put(game, 0, -9);
  until(game, 'calls');
  game.dismissConcierge();
  assert.deepEqual([game.conciergeEntity, game.door.locked, readRound(game.room.calls.hall, game.roundNews()).mode], [null, false, 'done']);
  step(game, 5);
  assert.equal(game.conciergeEntity, null);
  game.sendConcierge(game.room);
  assert.ok(game.conciergeEntity && game.door.locked);
  until(game, 'calls');
  game.sendConcierge({ roomNum: 3 }); // no corridor: nothing happens
});
