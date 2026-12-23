import assert from 'node:assert/strict';
import test from 'node:test';
import { clearRunData, loadRunStats, loadSaveData, loadSavedRun, saveRunData } from '../src/data/savedata.js';
import { BUILDING, closeOldRun } from '../src/data/rebuilt.js';
import { loadWallet } from '../src/data/shop.js';

/** Storage that forgets nothing, with what an earlier version has left in it. */
function storeWith(save) {
  const values = new Map([['unknown-hotel.save-data', JSON.stringify(save)]]);
  globalThis.localStorage = {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
  };
  return values;
}

test('run saves persist, reload, and clear independently from account data', () => {
  const values = storeWith({ account: 'HuNao' });
  const run = { mode: 'legacy', sessionSeed: 42, currentRoomNum: 42, gold: 35 };

  assert.equal(saveRunData(run), true);
  assert.deepEqual(loadSavedRun(), run);
  assert.equal(clearRunData(), true);
  assert.equal(loadSavedRun(), null);
  assert.equal(JSON.parse(values.get('unknown-hotel.save-data')).account, 'HuNao');
});

test('save helpers report when browser storage is unavailable', () => {
  globalThis.localStorage = {
    getItem: () => null,
    setItem: () => { throw new Error('storage unavailable'); },
  };

  assert.equal(saveRunData({ mode: 'legacy' }), false);
  assert.equal(clearRunData(), false);
});

test('a run from before the hotel was rebuilt that cannot go on is over, its gold is paid once, and nothing else in the save changes', () => {
  const kept = { account: 'HuNao', register: { met: { rush: 3 }, badges: ['first_night'], drawers: 7 }, outfit: { hat: 'fez' } };
  const old = { mode: 'legacy', runId: 'old-1', sessionSeed: 42, currentRoomNum: 140, gold: 35, goldBanked: 10 }; // more doors than this building has; one that fits goes on (old-runs.test.js)
  storeWith({ ...kept, wallet: { bank: 100, loadout: { lockpick: 1 } }, run: old });
  assert.equal(closeOldRun(), 25, 'ten of it were in the bank already');
  assert.equal(loadSavedRun(), null);
  assert.equal(loadWallet().bank, 125);
  assert.equal(closeOldRun(), null, 'there is nothing left to close');
  saveRunData(old); // the same run again, out of another tab that was still open
  assert.equal(closeOldRun(), 0, 'and it is not paid a second time');
  assert.equal(loadWallet().bank, 125);
  const { account, register, outfit } = loadSaveData();
  assert.deepEqual({ account, register, outfit }, kept);
  assert.deepEqual(loadWallet().loadout, { lockpick: 1 });
  const now = { mode: 'legacy', building: BUILDING, currentRoomNum: 12, gold: 5 };
  saveRunData(now);
  assert.equal(closeOldRun(), null);
  assert.deepEqual(loadSavedRun(), now, 'a run in the new building goes on');
});

test('a best door from a building with more doors is the last door of this one', () => {
  storeWith({ stats: { bestDoor: 120, bestBelow: 120, bestStairs: 60, deaths: 4, runs: 'x', bestGold: -3 } });
  const { bestDoor, bestBelow, bestStairs, deaths, runs, bestGold } = loadRunStats();
  assert.deepEqual([bestDoor, bestBelow, bestStairs, deaths, runs, bestGold], [100, 100, 36, 4, 0, 0]);
});
