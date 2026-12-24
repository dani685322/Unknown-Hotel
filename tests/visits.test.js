// The Hotel's visitors come by their own clocks, not with the doors (entities/visitClock.js and visitMethods.js).
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { guestMethods } from '../src/entities/guests.js';
import { REGULARS, VISITS, createClocks, hurryClocks, tickClocks, visitChance } from '../src/entities/visitClock.js';
import { visitMethods } from '../src/entities/visitMethods.js';
import { coverMethods } from '../src/entities/coverMethods.js';
import { runnerRooms } from '../src/entities/runnerRules.js';
import { seedForFloor } from '../src/world/floors.js';

/** Numbers from a list, over and over. */
const from = (...list) => { let i = 0; return () => list[i++ % list.length]; };
const SEED = 7;
const HALL = { roomType: 'standard', variation: 'corridor' };
/** The first door from `start` on where the seed has not laid the Runner. */
const door = (start) => { let n = start; while (runnerRooms(SEED).has(n)) n += 1; return n; };

test('every regular has a clock of about five minutes', () => {
  const clocks = createClocks(null, from(0, 1, 0.5, 0.25));
  assert.deepEqual(Object.keys(clocks), Object.keys(REGULARS));
  assert.equal(Object.keys(REGULARS).length, 11);
  for (const { left, due } of Object.values(clocks)) {
    assert.ok(left >= VISITS.every - VISITS.spread && left <= VISITS.every + VISITS.spread, `${left}`);
    assert.equal(due, false);
  }
});

test('half of the tosses bring somebody, several at once if they fall that way', () => {
  const clocks = createClocks(null, () => 0.5);
  tickClocks(clocks, 299, 0.5, from(0.4, 0.5));
  assert.equal(Object.values(clocks).filter((clock) => clock.due).length, 0, 'not before five minutes');
  tickClocks(clocks, 2, 0.5, () => 0.4); // heads for everybody
  assert.equal(Object.values(clocks).filter((clock) => clock.due).length, Object.keys(REGULARS).length);
  const tails = createClocks(null, () => 0.5);
  tickClocks(tails, 301, 0.5, () => 0.6);
  assert.equal(Object.values(tails).filter((clock) => clock.due).length, 0);
  assert.ok(Object.values(tails).every((clock) => clock.left > 0), 'and the clocks are wound again');
  let heads = 0;
  const many = createClocks(null);
  for (let i = 0; i < 2000; i++) { tickClocks(many, 400); for (const clock of Object.values(many)) { if (clock.due) heads += 1; clock.due = false; } }
  assert.ok(Math.abs(heads / (2000 * Object.keys(REGULARS).length) - 0.5) < 0.03, `${heads}`);
});

test('the coin is half and half on Normal, bent by the difficulty and the Night Lamp, never certain', () => {
  assert.equal(visitChance(1, 0), 0.5);
  assert.ok(visitChance(0.7) < 0.5 && visitChance(1.2) > 0.5);
  assert.equal(visitChance(1, 0.1), 0.6);
  assert.equal(visitChance(1.75, 0.5), VISITS.most);
});

test('a saved run keeps its clocks, and anything odd starts again', () => {
  const kept = createClocks({ rush: { left: 12, due: true }, eyes: { left: 'x' }, ambush: { left: -5 }, screech: { left: 1e9 } }, () => 0.5);
  assert.deepEqual(kept.rush, { left: 12, due: true });
  for (const kind of ['eyes', 'ambush', 'screech', 'porter']) assert.deepEqual(kept[kind], { left: VISITS.every, due: false }, kind);
});

test('the servants’ bells bring everybody sooner, never later', () => {
  const clocks = { rush: { left: 200 }, eyes: { left: 60 }, ambush: { left: 5 } };
  hurryClocks(clocks);
  assert.deepEqual([clocks.rush.left, clocks.eyes.left, clocks.ambush.left], [80, VISITS.soonest, 5]);
  hurryClocks(null); // nobody's clocks yet
});

/** A game with only what the visits need: it writes down who came, and each stays until somebody takes them away. */
function game(over = {}) {
  const sent = [];
  const come = (kind, slot, more = {}) => { sent.push(kind); one[slot] = { room: one.currentRoomData, ...more }; };
  const one = {
    sessionSeed: SEED, currentRoomNum: door(70), currentRoomData: { ...HALL }, isAlive: true, mercy: 0, difficulty: { chance: 1 }, playerPos: { x: 0, z: 0 }, yaw: 0, pitch: 0,
    multiplayer: { mode: 'host', party: null, decidesMonsters: () => true, broadcast: (message) => sent.push(`told ${message.entityType}`) },
    spawnRushOrAmbush(isAmbush) { const kind = isAmbush ? 'ambush' : 'rush'; come(kind, 'rushEntity', { kind }); },
    spawnEyes() { come('eyes', 'eyesEntity'); },
    spawnScreech() { come('screech', 'screechEntity'); },
    spawnGloam() { come('gloam', 'gloamEntity'); },
    spawnDrizzle() { come('drizzle', 'drizzleEntity'); },
    spawnAuditor() { come('auditor', 'auditorEntity'); },
    spawnWakeup() { come('wakeup', 'wakeupEntity'); },
    spawnGuest(kind) { come(kind, `${kind}Entity`); },
    ...visitMethods,
    ...over,
  };
  return { one, sent };
}
const dueAll = (one) => { one.visits = createClocks(null, () => 0.5); for (const clock of Object.values(one.visits)) clock.due = true; };
/** Lets `seconds` pass in steps of half a second. */
const wait = (one, seconds) => { for (let t = 0; t < seconds; t += 0.5) one.stepVisits(0.5); };

test('they come one after another, the Rosace alone, one that rushes at a time, and never Gloam with Linen', () => {
  const { one, sent } = game();
  dueAll(one);
  one.stepVisits(0.016);
  assert.deepEqual(sent, ['rush'], 'one at a time');
  wait(one, 30);
  assert.deepEqual(sent, ['rush'], 'nobody talks over the Rosace');
  one.rushEntity = null;
  wait(one, 0.5);
  assert.deepEqual(sent, ['rush', 'eyes']);
  wait(one, VISITS.apart - 1);
  assert.deepEqual(sent, ['rush', 'eyes'], 'each is heard of before the next');
  wait(one, 60);
  assert.deepEqual(sent, ['rush', 'eyes', 'gloam', 'porter', 'ambush', 'sitter', 'auditor', 'wakeup'],
    'the Girandole after the pause, Linen not while Gloam is about, the Drizzle only in the evening, the Latchling only in the dark');
  one.gloamEntity = null;
  wait(one, VISITS.apart + 1);
  assert.equal(sent.at(-1), 'linen');
  one.currentRoomData = { roomType: 'dark', variation: 'corridor' };
  wait(one, VISITS.apart + 1);
  assert.equal(sent.at(-1), 'screech');
});

test('each keeps to its doors and hours', () => {
  const { one } = game();
  const can = (kind, number) => { one.currentRoomNum = number; return one.canVisit(kind, one.currentRoomData); };
  assert.deepEqual(Object.keys(REGULARS).filter((kind) => kind !== 'screech' && can(kind, door(2))), []);
  assert.ok(can('drizzle', door(20)) && !can('drizzle', door(70)), 'the Drizzle in the evening');
  assert.ok(can('auditor', door(70)) && !can('auditor', door(20)), 'the Night Auditor after midnight');
  assert.ok(can('wakeup', door(70)) && !can('wakeup', door(40)), 'the Wake-Up Call in the small hours');
  const carpet = [...runnerRooms(SEED)][0];
  assert.equal(can('porter', carpet), false, 'nobody comes into the Runner’s hall');
});

test('nobody comes into a set piece, or straight after one', () => {
  const { one, sent } = game({ currentRoomData: { roomType: 'library', variation: 'corridor' } });
  dueAll(one);
  wait(one, 5);
  assert.deepEqual(sent, []);
  one.currentRoomData = { ...HALL };
  wait(one, VISITS.rest - 1);
  assert.deepEqual(sent, [], 'the hall after it is quiet for a moment');
  wait(one, 2);
  assert.deepEqual(sent, ['rush']);
});

test('a lone player who has stopped stirring is left alone until they are back', () => {
  const { one, sent } = game();
  one.multiplayer.mode = 'solo';
  one.visits = createClocks(null, () => 0.5);
  wait(one, VISITS.idle + 1);
  one.visits.eyes.due = true;
  wait(one, 60);
  assert.deepEqual(sent, [], 'nobody comes to somebody who is away');
  one.playerPos.x = 1;
  wait(one, VISITS.rest - 1);
  assert.deepEqual(sent, [], 'not the moment they are back');
  one.playerPos.x = 2;
  wait(one, 2);
  assert.deepEqual(sent, ['eyes']);
});

test('only the game that decides sends anybody, only in the Hotel, and a fallen leader only tells', () => {
  const follower = game();
  follower.one.multiplayer.decidesMonsters = () => false;
  follower.one.stepVisits(1000);
  assert.equal(follower.one.visits, undefined);
  const below = game({ sessionSeed: seedForFloor(SEED, 2) });
  dueAll(below.one);
  wait(below.one, 100);
  assert.deepEqual(below.sent, []);
  const fallen = game({ isAlive: false });
  fallen.one.multiplayer.party = { leader: 'me' };
  dueAll(fallen.one);
  wait(fallen.one, 100);
  assert.deepEqual(fallen.sent.slice(0, 3), ['told rush', 'told eyes', 'told gloam']);
  assert.ok(fallen.sent.indexOf('told ambush') > 3, 'the second rusher waits twice as long: this game does not see the first pass');
  assert.equal(fallen.one.rushEntity, undefined, 'its own game stands still');
  assert.ok(fallen.sent.includes('auditor') && fallen.sent.includes('wakeup'), 'but it goes on leading these two');
});

test('a follower starts no clocks of its own while the leader’s page is silent', () => {
  const { one } = game();
  Object.assign(one.multiplayer, { mode: 'client', party: { leader: 'a' }, remotePlayers: new Map([['a', { lastSeen: performance.now() - 7000 }]]) });
  one.stepVisits(400);
  assert.equal(one.visits, undefined);
  one.multiplayer.remotePlayers.get('a').lastSeen = performance.now();
  one.stepVisits(1);
  assert.ok(one.visits);
});

test('one with no place in a room waits for the next one', () => {
  let asked = 0;
  const { one, sent } = game({ spawnGuest() { asked += 1; return false; } });
  one.visits = createClocks(null, () => 0.5);
  one.visits.porter.due = true;
  wait(one, 5);
  assert.deepEqual([asked, sent, one.visits.porter.due], [1, [], true], 'asked once in that room');
  one.currentRoomNum = door(one.currentRoomNum + 1);
  wait(one, 1);
  assert.equal(asked, 2);
});

test('the Porter leaves alone whoever hides as the Rosace or Gloam told them to', () => {
  const caught = (about) => {
    const hall = { origin: { x: 0, z: 0 }, length: 24, roomNum: 20, roomType: 'standard', variation: 'corridor' };
    const mesh = new THREE.Group();
    mesh.position.set(0, 0, -22.4);
    let hits = 0;
    const one = {
      porterEntity: { mesh, room: hall, creature: { play() {}, update() {} }, state: {}, sound: 0 }, playerPos: new THREE.Vector3(2, 1.7, -5), isHiding: true, guestSpeed: 0, screenShake: 0,
      sound: { playSqueak() {} }, showBanner() {}, openRooms: () => [], hotel: {}, atPeace: () => false,
      walkFigure(p, goal, speed, dt) { const dx = goal.x - p.mesh.position.x, dz = goal.z - p.mesh.position.z, far = Math.hypot(dx, dz) || 1, go = Math.min(far, speed * dt); p.mesh.position.x += (dx / far) * go; p.mesh.position.z += (dz / far) * go; },
      guestCatches() { hits += 1; return true; },
      clearGuest() { this.porterEntity = null; },
      ...about,
    };
    for (let t = 0; t < 30 && one.porterEntity; t += 1 / 30) guestMethods.updatePorter.call(one, 1 / 30);
    return hits > 0;
  };
  assert.deepEqual([caught({}), caught({ rushEntity: { kind: 'rush' } }), caught({ gloamEntity: {} })], [true, false, false]);
});

test('somebody who comes late is told who is about in the hall', () => {
  const hall = { ...HALL };
  const state = coverMethods.coverState.call({ currentRoomData: hall, porterEntity: { room: hall }, sitterEntity: { room: {} }, gloamEntity: { room: hall } });
  assert.deepEqual(state.about, ['gloam', 'porter']);
});
