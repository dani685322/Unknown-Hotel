// "New run" on the title screen ends the saved run: its gold must reach the bank, as when a run is abandoned or lost.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

const store = new Map();
globalThis.localStorage = { getItem: (key) => store.get(key) ?? null, setItem: (key, value) => store.set(key, String(value)), removeItem: (key) => store.delete(key) };
const { discardSavedRun } = await import('../src/data/rebuilt.js');
const { loadRunStats, loadSavedRun, saveRunData } = await import('../src/data/savedata.js');
const { bankRun, loadWallet } = await import('../src/data/shop.js');

const run = { mode: 'legacy', building: 3, runId: 'a-run', sessionSeed: 1203, currentRoomNum: 37, gold: 120, goldBanked: 0, bankedSpent: 0, difficulty: 'Normal', rules: [] };

test('a discarded run brings its gold to the bank once, and counts as a run, not as a fall', () => {
  store.clear();
  saveRunData(run);
  assert.equal(discardSavedRun(), 120);
  assert.equal(loadWallet().bank, 120);
  assert.equal(loadSavedRun(), null);
  assert.deepEqual([loadRunStats().runs, loadRunStats().deaths, loadRunStats().bestDoor, loadRunStats().bestGold], [1, 0, 37, 120]);
  saveRunData(run); // an old copy of it from another tab pays nothing twice
  assert.equal(discardSavedRun(), 0);
  assert.equal(loadWallet().bank, 120);
  assert.equal(loadRunStats().runs, 1);
});

test('what an earlier fall has banked is not paid again', () => {
  store.clear();
  bankRun({ id: 'a-run', gold: 50 }); // fell once, got up with the Night Lamp and went on
  saveRunData({ ...run, gold: 80, goldBanked: 50 });
  assert.equal(discardSavedRun(), 30);
  assert.equal(loadWallet().bank, 80);
});

test('without a saved run nothing happens, and the title screen uses it for "New run"', () => {
  store.clear();
  assert.equal(discardSavedRun(), 0);
  assert.equal(loadWallet().bank, 0);
  const game = fs.readFileSync(new URL('../src/legacyGame.js', import.meta.url), 'utf8');
  const handler = game.slice(game.indexOf("getElementById('btn-new-run')?.addEventListener"), game.indexOf("getElementById('old-menu-options')?.addEventListener"));
  assert.match(handler, /discardSavedRun\(\)/);
});
