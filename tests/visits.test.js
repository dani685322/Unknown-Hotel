// The Hotel's visitors come by their own clocks, not with the doors (entities/visitClock.js and visitMethods.js).
import assert from 'node:assert/strict';
import test from 'node:test';
import { NOT_IN_THE_HOTEL, REGULARS, VISITS, createClocks, hurryClocks, staysAway, tickClocks, visitChance } from '../src/entities/visitClock.js';
import { visitMethods } from '../src/entities/visitMethods.js';
import { conciergeMethods } from '../src/entities/concierge.js';
import { seedForFloor } from '../src/world/floors.js';

/** Numbers from a list, over and over. */
const from = (...list) => { let i = 0; return () => list[i++ % list.length]; };

test('every regular has a clock of about five minutes', () => {
  const clocks = createClocks(null, from(0, 1, 0.5, 0.25));
  assert.deepEqual(Object.keys(clocks), Object.keys(REGULARS));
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
  for (const kind of ['eyes', 'ambush', 'screech']) assert.deepEqual(kept[kind], { left: VISITS.every, due: false }, kind);
});

test('the servants’ bells bring everybody sooner, never later', () => {
  const clocks = { rush: { left: 200 }, eyes: { left: 60 }, ambush: { left: 5 } };
  hurryClocks(clocks);
  assert.deepEqual([clocks.rush.left, clocks.eyes.left, clocks.ambush.left], [80, VISITS.soonest, 5]);
  hurryClocks(null); // nobody's clocks yet
});

test('the Concierge keeps no door in the Hotel: his corridor is open', () => {
  const door = { type: 'door', desc: 'Open', locked: true, onInteract: () => {} };
  const room = { roomNum: 50, plan: { placements: [], size: { width: 8, length: 66 } }, interactables: [door], group: { add() {} } };
  const hall = { sessionSeed: 7, takeConciergeAway() {}, sound: {}, ...conciergeMethods, putLampsOut() {} };
  hall.numberGuestDoors(room);
  assert.equal(door.locked, false);
  assert.equal(room.calls.over, true);
  assert.equal(hall.conciergeComes.call({ sessionSeed: seedForFloor(7, 2) }), true, 'only the Hotel is without him');
});

test('who does not come into the Hotel on their own, and who still comes below', () => {
  for (const kind of ['gloam', 'porter', 'linen', 'sitter', 'concierge', 'drizzle', 'runner', 'auditor', 'wakeup']) assert.ok(staysAway(kind, 1) && !staysAway(kind, 2), kind);
  for (const kind of Object.keys(REGULARS)) assert.ok(!NOT_IN_THE_HOTEL.has(kind), kind);
});

/** A game with only what the visits need: it writes down who was sent. */
function game(over = {}) {
  const sent = [];
  const one = {
    sessionSeed: 7, currentRoomNum: 20, currentRoomData: { roomType: 'standard', variation: 'corridor' }, isAlive: true, mercy: 0, difficulty: { chance: 1 },
    multiplayer: { party: null, decidesMonsters: () => true, broadcast: (message) => sent.push(message.entityType) },
    rushEntity: null, eyesEntity: null, screechEntity: null,
    spawnRushOrAmbush(isAmbush) { sent.push(isAmbush ? 'ambush' : 'rush'); this.rushEntity = {}; },
    spawnEyes() { sent.push('eyes'); this.eyesEntity = {}; },
    spawnScreech() { sent.push('screech'); this.screechEntity = {}; },
    ...visitMethods,
    ...over,
  };
  return { one, sent };
}
const dueAll = (one) => { one.visits = createClocks(null, () => 0.5); for (const clock of Object.values(one.visits)) clock.due = true; };

test('they come when their coin has said so and the room suits them, one that rushes at a time', () => {
  const { one, sent } = game();
  dueAll(one);
  one.stepVisits(0.016);
  assert.deepEqual(sent, ['rush', 'eyes'], 'the Girandole waits for the Rosace to leave, the Latchling for a dark room');
  one.rushEntity = null;
  one.stepVisits(VISITS.rest - 1);
  assert.deepEqual(sent, ['rush', 'eyes'], 'not straight after it');
  one.stepVisits(2);
  assert.deepEqual(sent, ['rush', 'eyes', 'ambush']);
  one.currentRoomData = { roomType: 'dark', variation: 'corridor' };
  one.stepVisits(0.016);
  assert.deepEqual(sent, ['rush', 'eyes', 'ambush', 'screech']);
});

test('nobody comes too early in the run, into a set piece, or straight after one', () => {
  const early = game({ currentRoomNum: 2 });
  dueAll(early.one);
  early.one.stepVisits(1);
  assert.deepEqual(early.sent, [], 'not before their doors');
  const { one, sent } = game({ currentRoomData: { roomType: 'library', variation: 'corridor' } });
  dueAll(one);
  one.stepVisits(1);
  assert.deepEqual(sent, []);
  one.currentRoomData = { roomType: 'standard', variation: 'corridor' };
  one.stepVisits(VISITS.rest - 1);
  assert.deepEqual(sent, [], 'the hall after it is quiet for a moment');
  one.stepVisits(2);
  assert.deepEqual(sent, ['rush', 'eyes']);
});

test('only the game that decides sends anybody, only in the Hotel, and a fallen leader only tells', () => {
  const follower = game();
  follower.one.multiplayer.decidesMonsters = () => false;
  follower.one.stepVisits(1000);
  assert.equal(follower.one.visits, undefined);
  const below = game({ sessionSeed: seedForFloor(7, 2) });
  dueAll(below.one);
  below.one.stepVisits(1000);
  assert.deepEqual(below.sent, []);
  const fallen = game({ isAlive: false });
  fallen.one.multiplayer.party = { leader: 'me' };
  dueAll(fallen.one);
  fallen.one.stepVisits(1);
  assert.deepEqual(fallen.sent, ['rush', 'eyes']);
  assert.equal(fallen.one.rushEntity, null, 'its own game stands still');
  fallen.one.visits.ambush.due = true;
  fallen.one.stepVisits(VISITS.rest);
  assert.deepEqual(fallen.sent, ['rush', 'eyes'], 'and waits longer for what it cannot see pass');
});
