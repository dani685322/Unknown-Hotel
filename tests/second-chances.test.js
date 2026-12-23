// What happens when something goes wrong or ends twice: no storage, a lost file, a second death in one run.
import assert from 'node:assert/strict';
import test from 'node:test';

const store = {};
let full = false;
globalThis.localStorage = {
  getItem: (key) => store[key] ?? null,
  setItem: (key, value) => { if (full) throw new Error('QuotaExceededError'); store[key] = String(value); },
  removeItem: (key) => { delete store[key]; },
};
const { loadHouseRules, saveHouseRules } = await import('../src/data/houseRules.js');
const { bankRun, isSettled, loadWallet } = await import('../src/data/shop.js');
const { recordRunResult } = await import('../src/data/savedata.js');
const { patiently } = await import('../src/props/patiently.js');
const { shopMethods } = await import('../src/shopMethods.js');
const { linenLeft } = await import('../src/entities/guests.js');
const { chooseEntityEncounter } = await import('../src/world/legacyRoomGeneration.js');
const KEY = 'unknown-hotel.save-data';

test('house rules and the floor hold for the visit when nothing can be written down', () => {
  saveHouseRules({ difficulty: 'Easy', rules: [], floor: 1 });
  full = true;
  saveHouseRules({ difficulty: 'Hard', rules: ['lights_out'], floor: 2 });
  assert.deepEqual(loadHouseRules(), { difficulty: 'Hard', rules: ['lights_out'], floor: 2 });
  full = false;
  saveHouseRules({ difficulty: 'Normal', rules: [], floor: 1 });
  assert.deepEqual(loadHouseRules(), { difficulty: 'Normal', rules: [], floor: 1 }, 'the storage counts again as soon as it works');
});

/** A run as the game keeps it, reduced to its gold. `reload` is what an autosave brings back. */
const newRun = () => ({ id: 'run', gold: 0, goldBanked: 0, bankedSpent: 0, paidRun: null, changeGold: shopMethods.changeGold });
const settle = (run, bonus = 0) => {
  const spent = run.bankedSpent;
  const { amount } = bankRun({ id: run.id, gold: run.gold + spent, banked: run.goldBanked + spent, known: run.paidRun === run.id, bonus });
  run.goldBanked = run.gold;
  run.paidRun = run.id;
  return amount;
};
const reload = (run) => ({ ...run, paidRun: null });

for (const again of [false, true]) test(`gold found after some of it has gone to the Lodger or the Miscount is paid in full${again ? ', also after the page was closed' : ''}`, () => {
  store[KEY] = '{}';
  let run = newRun();
  run.gold = 120;
  assert.equal(settle(run), 120, 'the first death');
  run.changeGold(run.gold - 60); // rents, and doors that were counted twice
  assert.deepEqual([run.gold, run.goldBanked, run.bankedSpent], [60, 60, 60]);
  if (again) run = reload(run);
  const copy = reload(run);
  run.gold += 80;
  assert.equal(settle(run, 100), 180, '80 found and 100 for getting out');
  copy.gold += 80;
  assert.equal(settle(copy, 100), 0, 'the same run in another tab brings nothing');
  assert.equal(loadWallet().bank, 300);
});

test('a run counts once, however often somebody got up again in it', () => {
  store[KEY] = '{}';
  const end = (id, escaped) => { const { stats } = recordRunResult({ door: 9, escaped, again: isSettled(id) }); bankRun({ id, gold: 0 }); return [stats.runs, stats.deaths, stats.escapes]; };
  assert.deepEqual(end('a', false), [1, 1, 0]);
  assert.deepEqual(end('a', false), [1, 2, 0], 'a second death in the same run');
  assert.deepEqual(end('a', true), [1, 2, 1]);
  assert.deepEqual(end('b', false), [2, 3, 1]);
  assert.equal(isSettled(undefined), false);
});

test('a run that somebody gives up is a run, but no death and no escape', () => {
  store[KEY] = '{}';
  const { stats } = recordRunResult({ door: 12, gold: 40, abandoned: true });
  assert.deepEqual([stats.runs, stats.deaths, stats.escapes, stats.bestDoor], [1, 0, 0, 12]);
});

test('a file is asked for three times before the game does without it', async () => {
  let asked = 0;
  assert.equal(await patiently(async () => { asked += 1; if (asked < 3) throw new Error('away'); return 'here'; }, [1, 1]), 'here');
  asked = 0;
  await assert.rejects(patiently(async () => { asked += 1; throw new Error('gone'); }, [1, 1]), /gone/);
  assert.equal(asked, 3);
});

test('Linen keeps to the same side for the whole party, and to both sides equally often', () => {
  let left = 0;
  let halls = 0;
  for (const floor of [0, 2 ** 32]) for (let seed = 1; seed <= 60; seed++) for (let room = 1; room < 100; room++) {
    assert.equal(linenLeft(floor + seed, room), linenLeft(floor + seed, room));
    left += linenLeft(floor + seed, room);
    halls += 1;
  }
  assert.ok(Math.abs(left / halls - 0.5) < 0.03, `${left} of ${halls}`);
});

test('whoever comes in behind the leader meets the same monster', () => {
  const at = (roomNum, lastEntityRoom) => chooseEntityEncounter({ roomType: 'standard', variation: 'corridor', roomNum, sessionSeed: 4242, lastEntityRoom, chance: 1 });
  const met = new Set();
  for (let room = 5; room < 100; room++) { assert.equal(at(room, -10), at(room, -10)); met.add(at(room, -10)); }
  assert.ok(met.size > 4, 'not always the same one');
});
