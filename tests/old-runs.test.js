// Old saves keep working: a run that the live game (or an earlier copy of this one) saved goes on behind the same door in the rebuilt hotel.
// The saves are made with the live game's own save code (tests/fixtures/liveSaves.js), next to everything else a player keeps on the device.
import assert from 'node:assert/strict';
import test from 'node:test';
import * as live from './fixtures/liveSaves.js';
import { KEPT, OLD_PRICES, SOME_PRICE, carriedWords, carryRun, liveDoorName } from '../src/core/oldRuns.js';
import { BUILDING, carryOldRun } from '../src/data/rebuilt.js';
import { loadSaveData, loadSavedRun, saveRunData } from '../src/data/savedata.js';
import { loadWallet } from '../src/data/shop.js';
import { FLOORS, doorName, floorOfRun, lastRoomOf } from '../src/world/floors.js';

/** Everything outside the run that a player of the live game can have in the save. None of it may change. */
const AROUND = {
  account: 'Guest42',
  wallet: { bank: 340, loadout: { lockpick: 2, revive: 1 } },
  paidRuns: [{ id: 'mh0aa11-old00001', gold: 80, bonus: false }],
  register: { met: { rush: 3, figure: 1 }, badges: ['first_night'], drawers: 41 },
  outfit: { owned: ['fez'], hat: 'fez' },
  stats: { bestDoor: 52, bestBelow: 12, runs: 9, deaths: 7, escapes: 1, bestGold: 260 },
};
const OTHER_KEYS = [['unknown-hotel.settings', '{"volume":0.4,"graphics":"low"}'], ['unknown-hotel.house-rules', '{"difficulty":"Hard","rules":["lights_out"],"floor":2}']];

/** A browser store with what the live game had left in it, and then the run it saves with its own code. */
function liveDevice(player, write = live.snapshot) {
  const values = new Map([['unknown-hotel.save-data', JSON.stringify(AROUND)], ...OTHER_KEYS]);
  globalThis.localStorage = { getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) };
  assert.equal(live.saveRunData(write.call(player)), true);
  return values;
}
const aroundOf = (values) => {
  const { run, saveVersion, savedAt, ...rest } = JSON.parse(values.get('unknown-hotel.save-data'));
  return { rest, others: OTHER_KEYS.map(([key]) => [key, values.get(key)]) };
};
const ROOM_STATE = ['originZ', 'playerPos', 'yaw', 'pitch', 'books', 'paper', 'drawers', 'gone', 'errands', 'fuses', 'book', 'board', 'ring', 'round', 'lost'];
const roomStateOf = (run) => ROOM_STATE.filter((key) => key in run);
/** The test of the title screen's resume button (DoorsHotelGame.hasSavedRun), on what is saved now. */
const resumable = (run) => run?.mode === 'legacy' && run.building === BUILDING && Number.isInteger(run.currentRoomNum) && run.currentRoomNum >= 0
  && run.currentRoomNum <= lastRoomOf(run.sessionSeed) && Number.isSafeInteger(run.sessionSeed) && run.sessionSeed > 0 && FLOORS[floorOfRun(run.sessionSeed)].saves;

test('the live game names its doors as this building expects: room N of the hotel is Door N, room N of the Cellars was Door 1NN', () => {
  for (const [room, base] of [[0, 4321], [37, 4321], [100, 4321], [1, 999999]]) {
    for (const floor of [1, 2]) {
      const seed = live.seedForFloor(base, floor);
      assert.equal(liveDoorName(room, seed), live.doorName(room, seed));
      assert.equal(floorOfRun(seed), live.floorOfRun(seed), 'the same seeds are the Cellars here');
    }
  }
  assert.equal(doorName(37, live.seedForFloor(4321, 2)), 'C37');
  assert.equal(live.doorName(37, live.seedForFloor(4321, 2)), '137');
});

test('a hotel run of the live game at Door 037 goes on at Door 037, with its gold, health, revives, things, numbers and run id', () => {
  const seed = 777123;
  const player = live.livePlayer({
    seed, room: 37, hp: 64.5, gold: 123, revivesLeft: 2, goldBanked: 10, bankedSpent: 5, difficulty: 'Hard', rules: ['lights_out', 'nonsense'], unhurtDoors: 7, assisted: false, fell: true,
    bag: [live.LIGHTER, live.CLOAKROOM.flashlight, live.roomKey(38, seed), live.CLOAKROOM.lockpick, live.CLOAKROOM.lockpick, live.drawerFind('lockpick', 'Lockpick'), live.drawerFind('vitamins', 'Vitamins'), live.REVIVE_GIFT],
    drawers: [1, 4], gone: ['painting-2'],
  });
  player.inventory[0].charges = 41.5; // the lighter has burnt for a while
  player.inventory[1].charges = 73.25;
  player.selectedSlot = 4; // the vitamins, behind the key
  assert.deepEqual(player.inventory.map(({ id, charges, maxCharges }) => [id, charges, maxCharges]), [['lighter', 41.5, 100], ['flashlight', 73.25, 100], ['key', 1, 1], ['lockpick', 5, 50], ['vitamins', 1, 50], ['crucifix', 1, 50]], 'the bag as the live game kept it');
  const values = liveDevice(player);
  const before = aroundOf(values);

  const news = carryOldRun();
  assert.deepEqual(news, { carried: true, door: '037', words: 'The hotel has been rebuilt since your last visit. Your run goes on at Door 037.' });
  const run = loadSavedRun();
  assert.ok(resumable(run), 'the title screen offers to resume it');
  assert.equal(doorName(run.currentRoomNum, run.sessionSeed), '037');
  assert.equal(floorOfRun(run.sessionSeed), 1);
  assert.deepEqual({ ...run, inventory: undefined }, {
    mode: 'legacy', building: BUILDING, runId: 'mj3k2a1-abcd1234', sessionSeed: seed, currentRoomNum: 37, hp: 64.5, gold: 123, inventory: undefined, selectedSlot: 3, itemLightOn: true,
    revivesLeft: 2, goldBanked: 10, bankedSpent: 5, lastEntityRoom: 33, difficulty: 'Hard', rules: ['lights_out'], assisted: false, fell: true, unhurtDoors: 7,
  });
  assert.deepEqual(run.inventory, [
    { id: 'lighter', name: 'Lighter', icon: '🔥', charges: 41.5, maxCharges: 100 },
    { id: 'flashlight', name: 'Torch', icon: '🔦', charges: 73.25, maxCharges: 100 },
    { id: 'lockpick', name: 'Hairpin', icon: '📌', charges: 5, maxCharges: 50 },
    { id: 'vitamins', name: 'Night coffee', icon: '☕', charges: 1, maxCharges: 50 },
    { id: 'crucifix', name: 'Do Not Disturb sign', icon: '🔕', charges: 1, maxCharges: 50 },
  ], 'our own names; the key to Door 038 stays with the room, whose puzzle starts afresh');
  assert.deepEqual(roomStateOf(run), [], 'the room starts afresh, and you stand at its entrance');
  assert.deepEqual(aroundOf(values), before, 'the bank, the loadout, badges, stats, settings and house rules are as they were');
  assert.equal(loadWallet().bank, 340);
  assert.equal(carryOldRun(), null, 'it is told once');
  assert.deepEqual(loadSavedRun(), run);
});

test('a Cellars run of the live game goes on at the same door below: its Door 164 is C64, its Door 200 is C100', () => {
  const seed = live.seedForFloor(4321, 2);
  const player = live.livePlayer({ seed, room: 64, hp: 30, gold: 410, bag: [live.LIGHTER, live.drawerFind('crucifix', 'Crucifix'), live.roomKey(65, seed)] });
  assert.equal(live.doorName(64, seed), '164', 'how the live game showed it');
  liveDevice(player);
  const news = carryOldRun();
  assert.deepEqual(news, { carried: true, door: 'C64', words: 'The Cellars have been rebuilt since your last visit. Your run goes on at Door C64, which was Door 164.' });
  const run = loadSavedRun();
  assert.ok(resumable(run));
  assert.deepEqual([run.sessionSeed, floorOfRun(run.sessionSeed), run.currentRoomNum, doorName(run.currentRoomNum, run.sessionSeed), run.hp, run.gold], [seed, 2, 64, 'C64', 30, 410]);
  assert.deepEqual(run.inventory.map(({ name, charges }) => [name, charges]), [['Lighter', 100], ['Do Not Disturb sign', 1]]);

  const last = carryRun(live.snapshot.call(live.livePlayer({ seed, room: 100, roomType: 'finale' })), BUILDING);
  assert.deepEqual([last.door, last.was, last.floor, FLOORS[2].fixed[100].subtitle], ['C100', '200', 2, 'The Winding House']);
  const first = carryRun(live.snapshot.call(live.livePlayer({ seed, room: 0, roomType: 'reception' })), BUILDING);
  assert.deepEqual([first.door, first.was], ['C00', '100']);
});

test('a run saved in the middle of a room that this building builds otherwise starts at its entrance with fresh puzzles', () => {
  const seed = 31337;
  // The live Library behind Door 050: two of the books taken, the paper found, a drawer searched, and the player far inside it.
  const reading = live.livePlayer({ seed, room: 50, roomType: 'library', books: [0, 3], paper: true, drawers: [2], gone: ['ladder'], gold: 77, bag: [live.CLOAKROOM.flashlight] });
  reading.playerPos = { x: -6.5, z: reading.currentRoomData.origin.z - 31 };
  const saved = live.snapshot.call(reading);
  assert.deepEqual([saved.books, saved.paper, saved.drawers], [[0, 3], true, [2]], 'the live save holds the puzzle');
  liveDevice(reading);
  assert.equal(carryOldRun().door, '050');
  const run = loadSavedRun();
  assert.equal(FLOORS[1].fixed[50].roomType, 'library', 'here Door 050 is the library again, built anew');
  assert.deepEqual([run.currentRoomNum, run.gold, run.inventory[0].name, roomStateOf(run)], [50, 77, 'Torch', []]);

  // The live game's last door: its fuse box was never written down, and here the Power House starts with five fuses to find.
  const last = live.livePlayer({ seed, room: 100, roomType: 'finale', gold: 990, revivesLeft: 0, bag: [live.LIGHTER] });
  liveDevice(last);
  assert.equal(carryOldRun().door, '100');
  const end = loadSavedRun();
  assert.equal(FLOORS[1].fixed[100].roomType, 'finale');
  assert.deepEqual([end.currentRoomNum, end.gold, end.revivesLeft, roomStateOf(end)], [100, 990, 0, []]);
});

test('something this building does not have is paid at its shop price, and that is said once on the screen', () => {
  // A thing out of a later live build, which this one has never heard of: the least the Cloakroom asks for one thing.
  const seed = 2024;
  const player = live.livePlayer({ seed, room: 12, gold: 40, bag: [live.LIGHTER, { id: 'compass', name: 'Brass compass', icon: '🧭', charges: 1, maxCharges: 1 }] });
  player.selectedSlot = 1;
  liveDevice(player);
  const news = carryOldRun();
  assert.equal(news.words, 'The hotel has been rebuilt since your last visit. Your run goes on at Door 012. Your Brass compass is not made any more, so you have its price instead: 20 gold.');
  const run = loadSavedRun();
  assert.deepEqual([run.gold, run.inventory.map(({ id }) => id), run.selectedSlot], [40 + SOME_PRICE, ['lighter'], 0]);
  assert.equal(carryOldRun(), null, 'and only once');

  // Should torches and pass keys ever leave the game, a live save is paid what the live Cloakroom asked for each one.
  const lamps = live.livePlayer({ seed, room: 12, gold: 5, bag: [live.CLOAKROOM.flashlight, live.CLOAKROOM.lockpick, live.drawerFind('lockpick', 'Lockpick'), live.drawerFind('vitamins', 'Vitamins')] });
  const carried = carryRun(live.snapshot.call(lamps), BUILDING, KEPT.filter((id) => !['flashlight', 'lockpick'].includes(id)));
  assert.deepEqual(carried.sold.map(({ name, pieces, gold }) => [name, pieces, gold]), [['Torch', 1, OLD_PRICES.flashlight], ['Hairpin', 3, 3 * OLD_PRICES.lockpick]]);
  assert.deepEqual([carried.run.gold, carried.run.inventory.map(({ id, charges }) => [id, charges])], [5 + 90 + 69, [['vitamins', 1]]]);
  assert.equal(carriedWords(carried), 'The hotel has been rebuilt since your last visit. Your run goes on at Door 012. Your Torch and Hairpin are not made any more, so you have their price instead: 159 gold.');
  assert.deepEqual(carryRun(live.snapshot.call(live.livePlayer({ seed, room: 12, bag: [{ ...live.LIGHTER, charges: 0 }, { id: 'compass', name: 'Brass compass', icon: '', charges: 0, maxCharges: 1 }] })), BUILDING).run.inventory.map(({ id, charges }) => [id, charges]),
    [['lighter', 0]], 'an empty lamp is kept, as it was; a thing used up is worth nothing');
  const odd = carryRun({ mode: 'legacy', sessionSeed: 9, currentRoomNum: 3, gold: 1, inventory: [{ id: 'toString', charges: 1 }, { id: '__proto__', name: '', charges: 2 }] }, BUILDING);
  assert.deepEqual([odd.run.gold, odd.sold.map(({ name, gold }) => [name, gold])], [1 + 2 * SOME_PRICE, [['thing', SOME_PRICE], ['thing', SOME_PRICE]]], 'odd names in a save are just things');
});

test('the oldest saves of the live game (1.0.2.3, before revives, the bank and run ids) go on as well', () => {
  const player = live.livePlayer({ seed: 55555, room: 12, hp: 81, gold: 64, inventory: [
    { id: 'lighter', name: 'Lighter', icon: '🔥', charges: 12, maxCharges: 100 },
    { id: 'vitamins', name: 'Vitamins', icon: '💊', charges: 2, maxCharges: 2 },
    { id: 'key', name: 'Key 013', icon: '🔑', charges: 1, maxCharges: 1 }, // keys had their door only in the name then
  ] });
  liveDevice(player, live.oldestSnapshot);
  assert.equal(loadSaveData().run.runId, undefined);
  assert.equal(carryOldRun().door, '012');
  const run = loadSavedRun();
  assert.ok(resumable(run));
  assert.deepEqual({ ...run, inventory: undefined }, {
    mode: 'legacy', building: BUILDING, sessionSeed: 55555, currentRoomNum: 12, hp: 81, gold: 64, inventory: undefined, selectedSlot: 0, itemLightOn: true,
    revivesLeft: 1, goldBanked: 0, bankedSpent: 0, difficulty: 'Normal', rules: [], assisted: false, fell: false, unhurtDoors: 0,
  }, 'one revive, as the live game gave such a save; the run gets its id when it goes on');
  assert.deepEqual(run.inventory.map(({ id, charges, maxCharges }) => [id, charges, maxCharges]), [['lighter', 12, 100], ['vitamins', 2, 50]]);
});

test('a run of an earlier copy of the big update goes on behind the same door, without what lay in its room', () => {
  const values = new Map([['unknown-hotel.save-data', JSON.stringify({ ...AROUND, run: {
    mode: 'legacy', building: 2, runId: 'b2-run', sessionSeed: 2 ** 32 + 99, currentRoomNum: 45, hp: 55, gold: 12, revivesLeft: 1, lampsLit: 2, inventory: [{ id: 'lockpick', name: 'Pass key', icon: '🗝️', charges: 2, maxCharges: 50 }],
    errands: { now: 'x' }, fuses: { taken: [0, 1] }, lost: { found: ['umbrella'] }, ring: { time: 3 }, round: null, playerPos: { x: 1, z: -900 }, originZ: -880,
  } })]]);
  globalThis.localStorage = { getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) };
  assert.deepEqual(carryOldRun(), { carried: true, door: 'C45', words: 'The Cellars have been rebuilt since your last visit. Your run goes on at Door C45.' });
  const run = loadSavedRun();
  assert.deepEqual([run.building, run.runId, run.currentRoomNum, run.lampsLit, run.inventory[0].charges, roomStateOf(run)], [BUILDING, 'b2-run', 45, 2, 2, []]);
});

test('a save that cannot be understood ends as before: its gold goes to the Cloakroom once, and nothing else changes', () => {
  const broken = [
    { mode: 'legacy', runId: 'old-1', sessionSeed: 'forty-two', currentRoomNum: 37, gold: 35, goldBanked: 10 }, // no seed to build it from
    { mode: 'legacy', runId: 'old-1', sessionSeed: 42, currentRoomNum: 140, gold: 35, goldBanked: 10 }, // more doors than this building has
    { mode: 'legacy', runId: 'old-1', sessionSeed: 42, currentRoomNum: 12.5, gold: 35, goldBanked: 10 },
    { runId: 'old-1', roomIndex: 3, roomLabel: 'Hall', gold: 35, goldBanked: 10 }, // the first engine of all
    { mode: 'legacy', building: BUILDING + 1, runId: 'old-1', sessionSeed: 42, currentRoomNum: 37, gold: 35, goldBanked: 10 }, // a building newer than this one
    { mode: 'legacy', building: 2, runId: 'old-1', sessionSeed: 2 * 2 ** 32 + 7, currentRoomNum: 5, gold: 35, goldBanked: 10 }, // the Back Stairs keep no saves
  ];
  for (const run of broken) {
    assert.equal(carryRun(run, BUILDING), null, JSON.stringify(run));
    const values = new Map([['unknown-hotel.save-data', JSON.stringify({ ...AROUND, paidRuns: [], run })], ...OTHER_KEYS]);
    globalThis.localStorage = { getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) };
    const { rest, others } = aroundOf(values);
    assert.deepEqual(carryOldRun(), { carried: false, gold: 25, words: 'The hotel has been rebuilt, so the run you had saved is over. Its 25 gold is in your bank.' }, 'ten of it were in the bank already');
    assert.equal(loadSavedRun(), null);
    assert.equal(loadWallet().bank, AROUND.wallet.bank + 25);
    saveRunData(run); // the same run again, out of another tab that was still open
    assert.deepEqual(carryOldRun(), { carried: false, gold: 0, words: 'The hotel has been rebuilt, so the run you had saved is over.' }, 'and it is not paid a second time');
    const after = aroundOf(values);
    assert.deepEqual({ ...after.rest, wallet: undefined, paidRuns: undefined }, { ...rest, wallet: undefined, paidRuns: undefined });
    assert.deepEqual([after.rest.wallet.loadout, after.others], [AROUND.wallet.loadout, others]);
  }
});

test('a Cellars run of the building before goes on as it was, without a word: only hotel doors were rebuilt', () => {
  const run = { mode: 'legacy', building: 3, runId: 'c3', sessionSeed: 2 ** 32 + 99, currentRoomNum: 45, hp: 55, gold: 12, errands: { now: 'x' }, playerPos: { x: 1, z: -900 } };
  const values = new Map([['unknown-hotel.save-data', JSON.stringify({ ...AROUND, run })]]);
  globalThis.localStorage = { getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) };
  assert.equal(carryOldRun(), null);
  assert.deepEqual(loadSavedRun(), { ...run, building: BUILDING });
});

test('a run of this building, and a device without one, are left as they are', () => {
  const now = { mode: 'legacy', building: BUILDING, runId: 'now', sessionSeed: 12, currentRoomNum: 12, gold: 5, playerPos: { x: 1, z: -200 }, errands: { now: 'x' } };
  const values = new Map([['unknown-hotel.save-data', JSON.stringify({ ...AROUND, run: now })]]);
  globalThis.localStorage = { getItem: (key) => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) };
  assert.equal(carryOldRun(), null);
  assert.deepEqual(loadSavedRun(), now);
  assert.equal(carryRun(now, BUILDING), null);
  values.set('unknown-hotel.save-data', JSON.stringify(AROUND));
  assert.equal(carryOldRun(), null);
  assert.equal(loadSavedRun(), null);
});

test('a carried run keeps the lost things found, and the library at Door 050 still has its entrance to make', () => {
  const run = { mode: 'legacy', building: 3, runId: 'b3', sessionSeed: 12, currentRoomNum: 50, hp: 90, gold: 3, inventory: [], lost: { found: ['x'] } };
  const carried = carryRun(run, BUILDING).run;
  assert.deepEqual(carried.lost, run.lost);
  assert.equal(carried.libraryMet, false);
});
