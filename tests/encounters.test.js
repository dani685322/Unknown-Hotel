import assert from 'node:assert/strict';
import test from 'node:test';
import { chooseEntityEncounter, createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { difficultyTier } from '../src/data/balance.js';
import { suitsShape } from '../src/world/hallShapes.js';
import { lastRoomOf } from '../src/world/floors.js';

/** Plays many runs and counts who comes. */
function meet(label, runs = 120) {
  const { chance } = difficultyTier(label);
  const count = {};
  let longest = 0;
  for (let run = 1; run <= runs; run++) {
    const sessionSeed = run * 7331;
    let lastEntityRoom = -10;
    let quiet = 0;
    for (let roomNum = 1; roomNum < lastRoomOf(sessionSeed); roomNum++) {
      const { roomType, variation } = createRoomPlan(roomNum, sessionSeed);
      if (['library', 'seek', 'dining'].includes(roomType)) { quiet = 0; continue; } // see evaluateRoomEntitySpawns
      const kind = chooseEntityEncounter({ roomType, variation, roomNum, sessionSeed, lastEntityRoom, chance });
      if (kind) assert.ok(suitsShape(kind, variation), `${kind} in ${variation}`);
      if (!kind) { quiet++; longest = Math.max(longest, quiet); continue; }
      if (kind !== 'screech') { assert.ok(roomNum - lastEntityRoom >= 3); lastEntityRoom = roomNum; }
      quiet = 0;
      count[kind] = (count[kind] ?? 0) + 1;
    }
  }
  Object.keys(count).forEach((kind) => { count[kind] /= runs; });
  return { count, longest, big: Object.entries(count).reduce((sum, [kind, n]) => sum + (kind === 'screech' ? 0 : n), 0) };
}

test('on Normal a run meets everybody, the Rosace most of all, and is never quiet for long', () => {
  const { count, longest, big } = meet('Normal');
  assert.ok(big > 17 && big < 27, `${big} monsters in a run`);
  for (const [kind, n] of Object.entries(count)) { assert.ok(n >= 1, `${kind} comes ${n} times`); if (!['rush', 'screech'].includes(kind)) assert.ok(n < count.rush); }
  assert.equal(Object.keys(count).length, 11); // the Runner is no visitor: the chooser names nobody in its hall
  assert.ok(longest <= 12, `${longest} quiet rooms in a row`);
});

test('every step of difficulty brings more of them, and still all kinds', () => {
  const tiers = ['Easy', 'Normal', 'Hard', 'Extreme', 'Hell'].map((label) => meet(label));
  tiers.slice(1).forEach(({ big }, i) => assert.ok(big > tiers[i].big, `step ${i + 1}`));
  tiers.forEach(({ count }, i) => assert.equal(Object.values(count).filter((n) => n >= 0.9).length, 11, `tier ${i} misses somebody`));
});

test('nobody comes before their door, and the new guests keep to the hallways', () => {
  for (let run = 1; run <= 200; run++) for (const roomNum of [2, 3, 9, 13, 21, 29, 40, 77]) for (const roomType of ['standard', 'dark', 'dining', 'kitchen']) {
    const kind = chooseEntityEncounter({ roomType, roomNum, sessionSeed: run * 31, lastEntityRoom: -10, chance: 1.7 });
    const from = { rush: 4, ambush: 12, eyes: 5, gloam: 8, porter: 14, linen: 22, sitter: 30, screech: 1, drizzle: 10, auditor: 30, wakeup: 59 }[kind];
    if (kind) assert.ok(roomNum >= from, `${kind} behind Door ${roomNum}`);
    if (['porter', 'linen', 'sitter', 'drizzle', 'auditor', 'wakeup'].includes(kind)) assert.ok(['standard', 'dark'].includes(roomType), `${kind} in ${roomType}`);
    if (['linen', 'gloam'].includes(kind)) assert.notEqual(roomType, 'dark');
  }
});
