import assert from 'node:assert/strict';
import fs from 'node:fs';
import test, { beforeEach } from 'node:test';
import { BADGES, RESIDENTS, badgesForEscape, countDrawer, earnBadge, loadRegister, meetResident, shownBadges, shownResidents } from '../src/data/register.js';
import { NOT_IN_THE_HOTEL } from '../src/entities/visitClock.js';

const KEY = 'unknown-hotel.save-data';
let store;
beforeEach(() => {
  store = {};
  globalThis.localStorage = { getItem: (key) => store[key] ?? null, setItem: (key, value) => { store[key] = String(value); }, removeItem: (key) => { delete store[key]; } };
});

test('a resident is new only once, and the book counts every meeting', () => {
  assert.deepEqual(loadRegister(), { met: {}, badges: [], drawers: 0 });
  assert.deepEqual(meetResident('rush'), { first: true, everybody: false, below: false });
  assert.deepEqual(meetResident('rush'), { first: false, everybody: false, below: false });
  assert.equal(loadRegister().met.rush, 2);
  assert.deepEqual(meetResident('constructor'), { first: false, everybody: false, below: false });
  assert.deepEqual(meetResident('livery'), { first: true, everybody: false, below: false }, 'who lives on a floor of their own counts for neither group');
  // "Everybody" of the Hotel is who still comes there: those who stay away are not asked for.
  RESIDENTS.filter(({ id, below, floor }) => id !== 'rush' && !below && !floor && !NOT_IN_THE_HOTEL.has(id)).forEach(({ id }, i, all) => assert.equal(meetResident(id).everybody, i === all.length - 1, id));
  RESIDENTS.filter(({ below }) => below).forEach(({ id }, i, all) => assert.equal(meetResident(id).below, i === all.length - 1, id));
});

test('badges are given once, and only those that exist', () => {
  assert.equal(earnBadge('checked_out').name, 'Checked Out');
  assert.equal(earnBadge('checked_out'), null);
  assert.equal(earnBadge('__proto__'), null);
  assert.deepEqual(loadRegister().badges, ['checked_out']);
  assert.equal(new Set(BADGES.map(({ id }) => id)).size, BADGES.length);
});

test('a badge nobody can earn any more is counted only for whoever has it, on the first page as on the badge page', () => {
  const old = BADGES.filter(({ retired }) => retired).map(({ id }) => id);
  assert.deepEqual(old, ['lucky_guess', 'after_you']);
  assert.equal(shownBadges([]).length, BADGES.length - old.length);
  assert.equal(shownBadges(old).length, BADGES.length);
  const book = fs.readFileSync(new URL('../src/ui/GuestRegister.js', import.meta.url), 'utf8');
  assert.match(book, /`\$\{badges\.length\} of \$\{shownBadges\(badges\)\.length\}`\]/, 'the first page');
  assert.match(book, /const shown = shownBadges\(badges\);/, 'the badge page');
});

test('the book has a page for somebody who does not come into the Hotel only for whoever has met them', () => {
  const pages = (met) => shownResidents(met).map(({ id }) => id);
  assert.equal(pages({}).length, RESIDENTS.length - NOT_IN_THE_HOTEL.size);
  assert.ok(pages({}).every((id) => !NOT_IN_THE_HOTEL.has(id)));
  assert.ok(pages({ concierge: 2, gloam: 1 }).includes('concierge') && pages({ concierge: 2, gloam: 1 }).includes('gloam'));
  assert.match(fs.readFileSync(new URL('../src/ui/GuestRegister.js', import.meta.url), 'utf8'), /shownResidents\(register\.met\)\[this\.page - 1\]/);
});

test('the end of a run brings what was earned', () => {
  assert.deepEqual(badgesForEscape({ escaped: false, falls: 0, difficulty: 'Hell' }), []);
  assert.deepEqual(badgesForEscape({ escaped: true, falls: 2, difficulty: 'Normal' }), ['checked_out']);
  assert.deepEqual(badgesForEscape({ escaped: true, falls: 2, difficulty: 'Normal', below: true }), ['daylight']);
  assert.deepEqual([true, false].map((late) => badgesForEscape({ escaped: true, falls: 0, difficulty: 'Hell', floor: 3, late })), [['clocked_out'], ['clocked_out', 'on_time']]);
  assert.deepEqual(badgesForEscape({ escaped: true, falls: 0, difficulty: 'Hell' }), ['checked_out', 'no_complaints', 'hard_mattress', 'suite_666']);
});

test('the book leaves the other save data alone and survives a broken save', () => {
  store[KEY] = JSON.stringify({ wallet: { bank: 90 }, register: { met: { rush: -4, eyes: '3', nobody: 5 }, badges: ['checked_out', 'checked_out', 7, 'bogus'], drawers: 'x' } });
  assert.deepEqual(loadRegister(), { met: { eyes: 3 }, badges: ['checked_out'], drawers: 0 });
  assert.equal(countDrawer(), 1);
  assert.equal(JSON.parse(store[KEY]).wallet.bank, 90);
  store[KEY] = 'not json';
  assert.equal(countDrawer(), 1);
  globalThis.localStorage = { getItem() { throw new Error('blocked'); }, setItem() { throw new Error('blocked'); } };
  assert.equal(meetResident('eyes').first, true, 'without storage the game goes on');
});

test('on a low screen the open book can be scrolled from its top: its row is as tall as the book, and nothing is centred upwards out of reach', () => {
  const css = fs.readFileSync(new URL('../src/ui/register.css', import.meta.url), 'utf8');
  const windows = [...css.matchAll(/\.book-window \{[^}]*\}/g)].map(([rule]) => rule);
  const rows = windows.filter((rule) => rule.includes('grid-template:'));
  assert.equal(rows.length, 2); // the wide spread and the single column
  for (const rule of rows) {
    assert.match(rule, /grid-template: (minmax\(max-content, 1fr\)|max-content) /); // the book's own min-height must not set the row
    assert.match(rule, /place-content: start center/);
  }
});
