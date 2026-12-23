import assert from 'node:assert/strict';
import test from 'node:test';
import { RACE, clockText, coatsText, createRace, holdBack, isTaken, mergeRace, raceState, readRace, sendAway, stepRace } from '../src/core/raceClock.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { clockRooms, createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../src/world/floors.js';

const FAR = { originZ: 0, endZ: -5000 };
const running = (difficulty) => Object.assign(createRace(difficulty), { running: true });

test('nobody follows before the first door opens, then one pair does, and every bell sends another', () => {
  const race = createRace();
  assert.deepEqual(stepRace(race, 50, FAR), []);
  assert.deepEqual([race.spent, race.pairs, race.z], [0, 1, -0.5]);
  race.running = true;
  const pairs = [];
  for (let t = 0; t < RACE.every * 6; t++) { stepRace(race, 1, FAR); if (t % RACE.every === 0) pairs.push(race.pairs); }
  assert.deepEqual(pairs, [1, 2, 3, 4, 5, 5]);
  assert.deepEqual([1.25, 1, 0.9, 0.8, 0.7, 0.3].map((warning) => createRace({ warning }).every), [25, 20, 18, 16, 14, 12]);
});

test('more pairs march faster, but never as fast as you can run', () => {
  assert.equal(RACE.speeds.length, RACE.most + 1);
  RACE.speeds.slice(1).forEach((speed, i) => assert.ok(speed > RACE.speeds[i] && speed < 8.8));
  const race = running();
  stepRace(race, RACE.starts, { originZ: 200, endZ: -5000 });
  assert.equal(race.z, -0.5, 'first they stand and ring');
  stepRace(race, 1, { originZ: 200, endZ: -5000 });
  assert.ok(Math.abs(race.z - (-0.5 - RACE.speeds[1])) < 1e-9);
});

test('a wound clock sends one pair away, once, however often it is reported', () => {
  const race = Object.assign(running(), { pairs: 3 });
  assert.equal(sendAway(race, 'c12'), true);
  assert.equal(sendAway(race, 'c12'), false);
  assert.equal(race.pairs, 2);
  for (const nonsense of [-1, 1.5, 9, Number.NaN]) assert.equal(sendAway(race, `n${nonsense}`, nonsense), false);
  sendAway(race, 'c13'); sendAway(race, 'c14'); sendAway(race, 'c15');
  assert.equal(race.pairs, 0, 'never less than nobody');
  const { z } = race;
  stepRace(race, 1, FAR);
  assert.equal(race.z, z, 'with nobody left they stand still');
  while (!race.pairs) stepRace(race, 1, FAR);
  assert.ok(race.pause > 0, 'the next ones have to get up first');
});

test('they are never far behind, and a shut door holds them', () => {
  const race = running();
  stepRace(race, RACE.starts + 2, { originZ: -300, endZ: -320 });
  assert.equal(race.z, -300 + RACE.lead);
  for (let i = 0; i < 100; i++) stepRace(race, 1, { originZ: -300, endZ: -320 });
  assert.equal(race.pairs, RACE.most);
  assert.equal(race.z, -320 + 1.2);
  assert.ok(isTaken(-318, race) && !isTaken(-319 - RACE.reach, race) && !isTaken(-300, race));
  holdBack(race, -290);
  assert.equal(race.z, -290);
  holdBack(race, 50);
  assert.equal(race.z, -0.5, 'never outside the building');
});

test('two players who have wound different clocks agree afterwards', () => {
  const [leader, guest] = [running(), running()];
  for (const race of [leader, guest]) Object.assign(race, { pairs: 4 });
  stepRace(leader, 10, FAR); stepRace(guest, 9.4, FAR);
  sendAway(leader, 'c5'); sendAway(guest, 'c9');
  const [fromLeader, fromGuest] = [raceState(leader), raceState(guest)];
  mergeRace(guest, fromLeader, true);
  mergeRace(leader, fromGuest, false);
  assert.deepEqual([leader.pairs, guest.pairs], [2, 2]);
  mergeRace(guest, raceState(leader), true);
  assert.deepEqual(guest.sent, leader.sent);
  assert.ok(Math.abs(guest.z - leader.z) < 0.01 && Math.abs(guest.spent - leader.spent) < 0.01);
  mergeRace(leader, raceState(guest, -3), false);
  assert.ok(leader.z >= -3, 'somebody who was nearly caught gets a head start in every game');
});

test('nonsense from the network changes nothing', () => {
  const race = running();
  const good = raceState(race);
  for (const bad of [null, 5, {}, { ...good, spent: -1 }, { ...good, z: 4 }, { ...good, pairs: 9 }, { ...good, pairs: 1.5 }, { ...good, sent: [] }, { ...good, bells: 'x' }, { ...good, spent: Infinity }]) assert.equal(mergeRace(race, bad, true), false);
  assert.deepEqual(readRace({ ...good, sent: { ok: 1, ['x'.repeat(41)]: 1, many: 77, text: '1' }, back: 9 }), { ...good, sent: { ok: 1 }, back: null });
  assert.equal(race.pairs, 1);
});

/** Somebody who walks from door to door, needs a while for every locked one, and winds the clocks if they want to. */
function walk(seed, { speed = 6.25, winds = true, searches = 5, difficulty } = {}) {
  const hotel = layOutHotel(seed);
  const clocks = clockRooms(seed);
  const race = running(difficulty);
  let z = -2.5; let most = 0;
  const pass = (seconds, metres = 0) => { for (let t = 0; t < seconds - 1e-9; t += 0.05) { z -= (metres / seconds) * 0.05; const room = hotel.find(({ endZ }) => z > endZ) ?? hotel.at(-1); stepRace(race, 0.05, room); most = Math.max(most, race.pairs); if (isTaken(z, race)) return true; } return false; };
  for (const { roomNum, length } of hotel.slice(1, -1)) {
    if (pass(length / 2 / speed, length / 2)) return { door: roomNum, most };
    if (createRoomPlan(roomNum, seed).roomType === 'locked' && pass(searches)) return { door: roomNum, most };
    if (winds && clocks.has(roomNum)) { if (pass(RACE.windSeconds + 0.8)) return { door: roomNum, most }; sendAway(race, `c${roomNum}`); }
    if (pass(length / 2 / speed, length / 2)) return { door: roomNum, most };
  }
  return { door: hotel.length - 1, most, pairs: race.pairs, seconds: race.spent };
}

test('whoever winds the clocks gets out at a walk, and whoever does not is caught or has to run', () => {
  const seeds = Array.from({ length: 40 }, (_, n) => seedForFloor(n * 71 + 3, 3));
  const wound = seeds.map((seed) => walk(seed));
  assert.ok(wound.filter(({ door }) => door === 36).length >= 39, `${wound.filter(({ door }) => door === 36).length} of 40 get out`);
  const lazy = seeds.map((seed) => walk(seed, { winds: false }));
  assert.ok(lazy.filter(({ door }) => door === 36).length <= 4, `${lazy.filter(({ door }) => door === 36).length} of 40 get out without winding`);
  assert.ok(lazy.every(({ door }) => door > 9), `the first is caught at ${Math.min(...lazy.map(({ door }) => door))}`);
  const slow = seeds.map((seed) => walk(seed, { searches: 9, speed: 5.6 }));
  assert.ok(slow.filter(({ door }) => door === 36).length >= 16, `${slow.filter(({ door }) => door === 36).length} of 40 slow ones get out`);
  const hell = seeds.map((seed) => walk(seed, { difficulty: { warning: 0.7 }, speed: 7.2, searches: 3 }));
  assert.ok(hell.filter(({ door }) => door === 36).length >= 25, `${hell.filter(({ door }) => door === 36).length} of 40 good ones get out on Hell`);
});

test('the words on the doors', () => {
  assert.deepEqual([0, 1, 5].map(coatsText), ['Nobody', '2 coats', '10 coats']);
  assert.deepEqual([0, 59.2, 125].map(clockText), ['0:00', '1:00', '2:05']);
});
