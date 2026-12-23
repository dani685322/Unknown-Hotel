import assert from 'node:assert/strict';
import test from 'node:test';
import { DIFFICULTY_TIERS, difficultyTier } from '../src/data/balance.js';
import { fillDrawers } from '../src/core/closeUp.js';
import { DIFFICULTIES, HOUSE_RULES, goldFactor, isHard, isKind, lampsOut, readRules, rulesInWords, thinOut, toggleRule, withRules } from '../src/data/houseRules.js';
import { badgesForEscape } from '../src/data/register.js';
import { chooseEntityEncounter, createRoomPlan, createSeededRng } from '../src/world/legacyRoomGeneration.js';

const all = HOUSE_RULES.map(({ id }) => id);

test('only rules that exist are kept, each once, and never two that exclude each other', () => {
  for (const nonsense of [null, 'lights_out', { length: 3 }, 7, ['x', '__proto__', null, {}]]) assert.deepEqual(readRules(nonsense), []);
  assert.deepEqual(readRules(['night_light', 'lights_out', 'lights_out']), ['lights_out', 'night_light']);
  const kept = readRules(all);
  assert.ok(!(kept.includes('thin_skin') && kept.includes('feather_bed')));
  assert.deepEqual(toggleRule(['thin_skin', 'lights_out'], 'feather_bed'), ['lights_out', 'feather_bed'], 'the last click counts');
  assert.deepEqual(toggleRule(['lights_out'], 'lights_out'), []);
  assert.deepEqual(toggleRule([], 'bogus'), []);
});

test('harder is worth more gold, kinder less, and it is never nothing', () => {
  assert.deepEqual(DIFFICULTIES, Object.keys(DIFFICULTY_TIERS));
  assert.equal(goldFactor('Normal', []), 1);
  assert.equal(goldFactor('Normal', ['lights_out', 'thin_skin']), 1.7);
  assert.equal(goldFactor('Hell', []), 2);
  assert.ok(goldFactor('Easy', HOUSE_RULES.filter(({ gold }) => gold < 0).map(({ id }) => id)) >= 0.25);
  for (const { id, gold } of HOUSE_RULES) assert.ok(gold > 0 ? goldFactor('Normal', [id]) > 1 : goldFactor('Normal', [id]) < 1, id);
});

test('the rules change the difficulty for this run only', () => {
  const before = JSON.stringify(DIFFICULTY_TIERS);
  const hard = withRules(difficultyTier('Hard'), ['full_house', 'short_notice', 'thin_skin']);
  assert.equal(hard.label, 'Hard');
  assert.ok(hard.chance > 1.5 && hard.pause === 2 && Math.abs(hard.damage - 1.8) < 1e-9 && hard.warning < 0.61);
  assert.equal(withRules(difficultyTier('Hard'), []).pause, 3);
  assert.equal(withRules(difficultyTier('Normal'), ['feather_bed']).damage, 0.5);
  assert.deepEqual(withRules(difficultyTier(), undefined).rules, []);
  assert.equal(JSON.stringify(DIFFICULTY_TIERS), before);
});

test('a full house brings almost half as many monsters again, on every difficulty', () => {
  const met = (tier) => {
    let count = 0;
    for (let seed = 1; seed <= 60; seed++) {
      let lastEntityRoom = -10;
      for (let roomNum = 1; roomNum < 100; roomNum++) {
        const { roomType, variation } = createRoomPlan(roomNum, seed);
        if (['seek', 'library', 'dining'].includes(roomType)) continue; // see evaluateRoomEntitySpawns
        const kind = chooseEntityEncounter({ roomType, variation, roomNum, sessionSeed: seed, lastEntityRoom, chance: tier.chance, pause: tier.pause });
        if (!kind) continue;
        count += 1;
        if (kind !== 'screech') lastEntityRoom = roomNum;
      }
    }
    return count;
  };
  for (const name of DIFFICULTIES) {
    const more = met(withRules(difficultyTier(name), ['full_house'])) / met(withRules(difficultyTier(name), []));
    assert.ok(more > 1.33 && more < 1.6, `${name}: ${more.toFixed(2)} times as many`);
  }
});

test('lamps go out, but not where the way or a book has to be seen', () => {
  assert.equal(lampsOut(['lights_out'], 'standard'), true);
  for (const room of ['seek', 'library', 'finale', 'lostproperty']) assert.equal(lampsOut(['lights_out'], room), false, room);
  assert.equal(lampsOut([], 'standard'), false);
  assert.equal(lampsOut(undefined, 'standard'), false);
});

test('empty drawers are about half as full, and the key to the next door is always there', () => {
  let before = 0; let after = 0;
  for (let room = 0; room < 300; room++) {
    const filled = fillDrawers(createSeededRng(room + 1), room % 3 ? null : room + 1);
    const thin = thinOut(filled, room, room % 2);
    const count = (list) => list.filter(({ find }) => find && find.kind !== 'roomkey').length;
    before += count(filled); after += count(thin);
    assert.deepEqual(thin.map(({ find }) => find?.kind === 'roomkey'), filled.map(({ find }) => find?.kind === 'roomkey'));
  }
  assert.ok(after > before * 0.35 && after < before * 0.65, `${after} of ${before}`);
});

test('kinder rules earn no badges, three harder ones earn their own', () => {
  assert.equal(isKind(['night_light']), true);
  assert.equal(isKind(['lights_out']), false);
  assert.equal(isHard(['lights_out', 'thin_skin', 'night_light']), 2);
  assert.ok(badgesForEscape({ escaped: true, falls: 1, difficulty: 'Normal', hardRules: 3 }).includes('by_the_book'));
  assert.ok(!badgesForEscape({ escaped: true, falls: 1, difficulty: 'Normal', hardRules: 2 }).includes('by_the_book'));
});

test('the title screen says in a few words what is chosen', () => {
  assert.equal(rulesInWords('Normal', []), 'Normal');
  assert.equal(rulesInWords('Normal', ['lights_out']), '1 rule');
  assert.equal(rulesInWords('Hell', ['lights_out', 'thin_skin']), 'Hell, 2 rules');
});
