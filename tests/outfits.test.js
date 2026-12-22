import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

const store = {};
globalThis.localStorage = { getItem: (key) => store[key] ?? null, setItem: (key, value) => { store[key] = String(value); }, removeItem: (key) => { delete store[key]; } };
const { COATS, HATS, coatColor, loadOutfit, readOutfit, takeOutfit } = await import('../src/data/outfits.js');
const { bankRun, depositGold, loadWallet, spendGold } = await import('../src/data/shop.js');
const KEY = 'unknown-hotel.save-data';

test('a new guest wears their own cap and coat', () => {
  const { hat, coat, owned } = loadOutfit();
  assert.deepEqual([hat, coat], ['cap', 'own']);
  assert.deepEqual(owned, ['cap', 'own']);
});

test('things are paid for once, and can be changed for nothing afterwards', () => {
  depositGold(100);
  assert.equal(takeOutfit('hat', 'tophat').ok, false, 'too dear');
  assert.equal(loadWallet().bank, 100);
  assert.deepEqual([takeOutfit('hat', 'fez').bought, loadWallet().bank], [true, 40]);
  assert.equal(takeOutfit('coat', 'plum').ok, true);
  assert.equal(loadWallet().bank, 15);
  takeOutfit('hat', 'cap');
  assert.deepEqual([takeOutfit('hat', 'fez').bought, loadWallet().bank], [false, 15]);
  assert.deepEqual([loadOutfit().hat, loadOutfit().coat], ['fez', 'plum']);
  assert.equal(takeOutfit('hat', 'bogus').ok, false);
  assert.equal(takeOutfit('constructor', 'fez').ok, false);
  assert.equal(spendGold(16), false);
  assert.equal(spendGold(-5), false);
  assert.equal(loadWallet().bank, 15);
});

test('nobody wears what they do not own, and a broken save does no harm', () => {
  store[KEY] = JSON.stringify({ wallet: { bank: 7 }, outfit: { hat: 'rosette', coat: 'soot', owned: ['soot', 'soot', 7, null] } });
  const { hat, coat, owned } = loadOutfit();
  assert.deepEqual([hat, coat], ['cap', 'soot']);
  assert.deepEqual(owned, ['cap', 'own', 'soot']);
  store[KEY] = '{"outfit": 5}';
  assert.equal(loadOutfit().hat, 'cap');
});

test('a full storage takes nothing out of the bank', () => {
  store[KEY] = JSON.stringify({ wallet: { bank: 475 } });
  const write = globalThis.localStorage.setItem;
  globalThis.localStorage.setItem = () => { throw new Error('QuotaExceededError'); };
  for (let i = 0; i < 3; i++) assert.equal(takeOutfit('hat', 'tophat').ok, false);
  globalThis.localStorage.setItem = write;
  assert.equal(loadWallet().bank, 475);
  assert.equal(takeOutfit('hat', 'tophat').ok, true);
  assert.deepEqual([loadWallet().bank, loadOutfit().hat], [355, 'tophat']);
});

test('the gold of a run is paid once, in however many tabs it is resumed', () => {
  store[KEY] = JSON.stringify({ wallet: { bank: 0 } });
  assert.equal(bankRun({ id: 'a', gold: 300 }).amount, 300);
  assert.equal(bankRun({ id: 'a', gold: 300 }).amount, 0, 'an old copy in another tab');
  assert.equal(bankRun({ id: 'a', gold: 320 }).amount, 20, 'what was found since');
  assert.equal(bankRun({ id: 'a', gold: 170, banked: 120, known: true }).amount, 50, 'after a revive and a visit to the shop');
  assert.equal(bankRun({ id: 'b', gold: 100, bonus: 100, factor: 1.7 }).amount, 340);
  assert.equal(bankRun({ id: 'b', gold: 100, bonus: 100, factor: 1.7 }).amount, 0, 'nobody escapes twice from one run');
  assert.equal(loadWallet().bank, 710);
  for (let i = 0; i < 40; i++) bankRun({ id: `r${i}`, gold: 1 });
  assert.ok(JSON.parse(store[KEY]).paidRuns.length <= 20, 'the list does not grow for ever');
});

test('what teammates send is checked', () => {
  assert.deepEqual(readOutfit({ hat: 'tophat', coat: 'moss' }), { hat: 'tophat', coat: 'moss' });
  for (const wrong of [null, undefined, {}, { hat: '__proto__', coat: '<b>' }, { hat: 7, coat: ['moss'] }]) assert.deepEqual(readOutfit(wrong), { hat: 'cap', coat: 'own' });
  assert.equal(coatColor('own'), null);
});

test('every hat has a model and a picture', () => {
  const bytes = fs.readFileSync(new URL('../src/assets/creatures/hats.glb', import.meta.url));
  const { nodes, scenes } = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  const names = new Set(scenes[0].nodes.map((index) => nodes[index].name));
  HATS.filter(({ id }) => id !== 'cap').forEach(({ id }) => assert.ok(names.has(id), `${id} is not in hats.glb`));
  HATS.forEach(({ id }) => assert.ok(fs.existsSync(new URL(`../src/assets/icons/hats/${id}.webp`, import.meta.url)), `no picture of ${id}`));
  const figure = fs.readFileSync(new URL('../src/assets/creatures/explorer.glb', import.meta.url));
  assert.ok(JSON.parse(figure.subarray(20, 20 + figure.readUInt32LE(12)).toString()).nodes.some(({ name }) => name === 'cap'), 'the cap comes off');
  assert.equal(new Set([...HATS, ...COATS].map(({ id }) => id)).size, HATS.length + COATS.length);
});
