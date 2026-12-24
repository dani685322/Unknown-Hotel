// The table of the four newcomers (world/newcomers.js): where each of them comes, and that together they do not crowd the halls.
// Before legacyRoomGeneration.js knows them, a copy of its chooser with the newcomers added is checked against the game's own, and measured.
// Once it knows them (WIRING.md, step 1), the game's own chooser is measured, and checked against the copy, so that it chooses exactly as proposed.
import assert from 'node:assert/strict';
import test from 'node:test';
import { MAKING_ROOM, NEWCOMERS, NEWCOMER_VISITORS, firstDoorOf, keepsOffice, makingRoom, newcomerFits, newcomerWeight, wakeupWeight } from '../src/world/newcomers.js';
import { chooseEntityEncounter, createRoomPlan, createSeededRng, visitorFits } from '../src/world/legacyRoomGeneration.js';
import { FLOORS, floorOfRun, floorRecord, lastRoomOf, seedForFloor } from '../src/world/floors.js';
import { suitsShape } from '../src/world/hallShapes.js';
import { SPECIAL_ROOMS } from '../src/world/specialRooms.js';
import { difficultyTier } from '../src/data/balance.js';
import { hourWords } from '../src/core/nightHours.js';
import { STAIR_RUNNER, runnerFits, runnerRooms } from '../src/entities/runnerRules.js';
import { WAKEUP, wakeupFits } from '../src/entities/wakeupRules.js';
import { DRIZZLE } from '../src/entities/drizzleRules.js';
import { AUDITOR_RESIDENT, auditorFits } from '../src/entities/auditorRules.js';

const NEW = ['drizzle', 'runner', 'auditor', 'wakeup'];
/** The three who are chosen like the other visitors. The Runner is laid by the seed, and the chooser names nobody in its hall. */
const ROLLED = ['drizzle', 'auditor', 'wakeup'];
const OLD_KINDS = ['rush', 'ambush', 'eyes', 'gloam', 'porter', 'linen', 'sitter', 'screech'];
const HALLWAYS = ['standard', 'dark', 'locked', 'dupe'];
const TIERS = ['Easy', 'Normal', 'Hard', 'Extreme', 'Hell'];
/** Rooms where evaluateRoomEntitySpawns asks nobody (LegacyEntitySystem.js). */
const ASKS_NOBODY = ['seek', 'library', 'dining', 'finale', 'lostproperty', 'longhall', 'backhall', 'timeoffice'];

// ---------------------------------------------------------------- a copy of the chooser of legacyRoomGeneration.js
/** Its visitors as they stood before the newcomers. */
const OLD = [['rush', 4, () => 42], ['ambush', 12, (room) => 4 + room * 0.07], ['eyes', 5, () => 20], ['gloam', 8, () => 10], ['porter', 14, () => 12], ['linen', 22, () => 18], ['sitter', 30, () => 14.5]]
  .map(([kind, from, weight]) => ({ kind, from, weight, fits: ({ roomType, variation, floor }) => visitorFits(kind, { roomType, variation }, floor) }));
/** And as WIRING.md proposes them: the Rosace makes room for the newcomers, who come after the others. */
const PROPOSED = [...OLD.map((row) => (row.kind === MAKING_ROOM.kind ? { ...row, weight: (room, floor, plan) => makingRoom(row.kind, 42, room, floor, plan) } : row)), ...NEWCOMER_VISITORS];

/** chooseEntityEncounter with another table: `laid` also asks runnerRooms, before anybody else, as WIRING.md proposes. */
function choose(table, laid, { roomType, variation, roomNum, sessionSeed, lastEntityRoom, chance = 1, pause = 3 }) {
  const roll = createSeededRng(sessionSeed + roomNum * 7919 + 0x5f3759df);
  const [whether, which, screech] = [roll(), roll(), roll()];
  const mode = floorRecord(sessionSeed).monsters;
  if (SPECIAL_ROOMS[roomType]?.quiet || roomType === 'railway') return null;
  if (laid && runnerFits({ roomType, variation }) && runnerRooms(sessionSeed).has(roomNum)) return null; // the Runner lies there: no visitor comes in
  if (roomType === 'dark' && screech < Math.min(pause < 3 ? 0.93 : 0.85, (mode?.screech ?? 0.45) * chance)) return 'screech';
  const quiet = roomNum - Math.max(0, lastEntityRoom);
  if (roomNum < 4 || quiet < (mode ? mode.quiet - 3 + pause : pause)) return null;
  const likely = (0.36 + Math.min(0.16, roomNum * 0.002)) * chance * (mode?.chance ?? 1) + Math.max(0, quiet - 6) * (mode?.longQuiet ?? 0.09);
  if (whether >= Math.min(pause < 3 ? 0.93 : 0.9, likely)) return null;
  const floor = floorOfRun(sessionSeed);
  const able = table.filter(({ kind, from, fits }) => roomNum >= from && (mode?.only.includes(kind) ?? true) && suitsShape(kind, variation, floor) && fits({ roomType, variation, floor }))
    .map(({ kind, weight }) => ({ kind, weight: weight(roomNum, floor, { roomType, variation }) })).filter(({ weight }) => weight > 0);
  let left = which * able.reduce((sum, { weight }) => sum + weight, 0);
  for (const { kind, weight } of able) { left -= weight; if (left <= 0) return kind; }
  return able.at(-1)?.kind ?? null;
}
const copyBefore = (asked) => choose(OLD, false, asked);
const copyAfter = (asked) => choose(PROPOSED, true, asked);

/** Every door of some runs on every floor, with a few histories, difficulties and pauses. */
function* askEverything(runs = 30) {
  for (const floor of [1, 2, 3]) for (let run = 1; run <= runs; run++) {
    const sessionSeed = seedForFloor(run * 613, floor);
    for (let roomNum = 1; roomNum <= lastRoomOf(sessionSeed); roomNum++) {
      const { roomType, variation } = createRoomPlan(roomNum, sessionSeed);
      for (const lastEntityRoom of [-10, roomNum - 3, roomNum - 5]) for (const [chance, pause] of [[0.7, 3], [1, 3], [1.75, 3], [1.35, 2]]) yield { floor, asked: { roomType, variation, roomNum, sessionSeed, lastEntityRoom, chance, pause } };
    }
  }
}
/** Whether the game's own chooser knows the newcomers yet. */
const wired = (() => { for (const { asked } of askEverything(6)) if (ROLLED.includes(chooseEntityEncounter(asked))) return true; return false; })();
const chooser = wired ? chooseEntityEncounter : copyAfter;

/**
 * Plays many runs as evaluateRoomEntitySpawns does and counts who comes, door by door. The Latchling leaves no quiet doors behind.
 * After the newcomers, the halls the seed has laid the Runner in are counted too: it is there, though the chooser names nobody.
 */
function meet(pick, label, floor, runs = 120) {
  const { chance } = difficultyTier(label);
  const after = pick !== copyBefore;
  const count = {};
  const seen = [];
  let visitors = 0;
  for (let run = 1; run <= runs; run++) {
    const sessionSeed = seedForFloor(run * 7331, floor);
    const laid = runnerRooms(sessionSeed);
    let lastEntityRoom = -10;
    for (let roomNum = 1; roomNum < lastRoomOf(sessionSeed); roomNum++) {
      const plan = createRoomPlan(roomNum, sessionSeed);
      if (ASKS_NOBODY.includes(plan.roomType)) continue;
      if (after && laid.has(roomNum) && runnerFits(plan)) { count.runner = (count.runner ?? 0) + 1 / runs; seen.push({ kind: 'runner', roomNum, sessionSeed, plan, floor }); }
      const kind = pick({ roomType: plan.roomType, variation: plan.variation, roomNum, sessionSeed, lastEntityRoom, chance });
      if (!kind) continue;
      if (kind !== 'screech') { lastEntityRoom = roomNum; visitors += 1 / runs; }
      count[kind] = (count[kind] ?? 0) + 1 / runs;
      if (NEW.includes(kind)) seen.push({ kind, roomNum, sessionSeed, plan, floor });
    }
  }
  return { count, seen, visitors };
}
const cache = new Map();
const measured = (pick, label, floor) => { const key = `${pick === copyBefore ? 'before' : 'after'} ${label} ${floor}`; if (!cache.has(key)) cache.set(key, meet(pick, label, floor)); return cache.get(key); };

// ---------------------------------------------------------------- the chooser
test(wired ? 'the game chooses exactly as WIRING.md proposes' : 'the copy chooses exactly as the game does, as long as the newcomers are left out of it', () => {
  let asked = 0;
  for (const { floor, asked: one } of askEverything()) {
    if (wired) assert.equal(chooseEntityEncounter(one), copyAfter(one), `Door ${one.roomNum} on floor ${floor}`);
    else assert.equal(copyBefore(one), chooseEntityEncounter(one), `Door ${one.roomNum} on floor ${floor}`);
    asked++;
  }
  assert.ok(asked > 80000, `${asked}`);
});

test('the Back Stairs keep their visitors exactly as they were', () => {
  for (const { floor, asked } of askEverything()) if (floor === 3) assert.equal(chooser(asked), copyBefore(asked), `Door ${asked.roomNum}`);
});

// ---------------------------------------------------------------- where they come
test('none of them comes before Door 010, into a big room, a landmark, or on the Back Stairs, and never two into one room', () => {
  for (const kind of NEW) assert.ok(firstDoorOf(kind) >= 10, kind);
  let met = 0;
  for (const floor of [1, 2]) for (const label of ['Easy', 'Hell']) {
    for (const { kind, roomNum, sessionSeed, plan } of measured(chooser, label, floor).seen) {
      assert.ok(roomNum >= 10, `${kind} behind Door ${roomNum}`);
      assert.ok(HALLWAYS.includes(plan.roomType) && !Object.hasOwn(floorRecord(sessionSeed).fixed, roomNum), `${kind} in a ${plan.roomType} behind Door ${roomNum}`);
      assert.ok(newcomerFits(kind, plan, floor), `${kind} in a ${plan.variation} on floor ${floor}`);
      if (kind !== 'runner') assert.ok(newcomerWeight(kind, roomNum, floor) > 0, `${kind} outside its hours, behind Door ${roomNum}`);
      met++;
    }
  }
  assert.ok(met > 1000, `${met}`);
  // The chooser names one visitor for a room, so two never come into one. Into the Runner's hall comes nobody at all, not even the Latchling of a dark room.
  let laid = 0;
  for (let run = 1; run <= 40; run++) {
    const sessionSeed = seedForFloor(run * 7331, 1);
    for (const roomNum of runnerRooms(sessionSeed)) for (const lastEntityRoom of [-10, roomNum - 6]) for (const chance of [1, 1.75]) {
      const { roomType, variation } = createRoomPlan(roomNum, sessionSeed);
      assert.equal(chooser({ roomType, variation, roomNum, sessionSeed, lastEntityRoom, chance }), null, `Door ${roomNum}`);
      laid++;
    }
  }
  assert.ok(laid > 200, `${laid}`);
  for (const floor of [2, 3]) for (let run = 1; run <= 20; run++) assert.equal(runnerRooms(seedForFloor(run * 7331, floor)).size, 0, `floor ${floor}`);
});

test('each has its part of the night: the Drizzle the evening, the Night Auditor midnight to five, the Wake-Up Call from one in the morning', () => {
  const hours = (kind) => [...new Set(Array.from({ length: 100 }, (_, room) => room).filter((room) => newcomerWeight(kind, room, 1) > 0).map((room) => hourWords(room)))];
  assert.deepEqual(hours('drizzle'), ['7 pm', '8 pm', '9 pm', '10 pm', '11 pm']);
  assert.deepEqual(hours('auditor'), ['midnight', '1 am', '2 am', '3 am', '4 am']);
  assert.deepEqual(hours('wakeup'), ['1 am', '2 am', '3 am', '4 am', '5 am']);
  assert.deepEqual([51, 91, 50, 92, 71, 85].map((room) => keepsOffice(room, 1)), [true, true, false, false, false, false]);
  assert.deepEqual([29, 30, 99, 37, 57, 77].map((room) => keepsOffice(room, 2)), [false, true, true, false, false, false], 'below, where no clock tells the hour, from C30, never in a landmark');
  assert.deepEqual([59, 67, 75, 84, 92].map((room) => wakeupWeight(room, 1)), [12, 15, 18, 21, 24]);
  assert.equal(newcomerFits('wakeup', { roomType: 'standard', variation: 'salon' }, 2), false, 'below, its ring calls Clatter, who keeps to his rails');
  assert.equal(newcomerFits('runner', { roomType: 'standard', variation: 'corridor' }, 2), false, 'below, the rails run down the middle');
  for (const kind of NEW) for (const roomType of [...Object.keys(SPECIAL_ROOMS), 'reception', 'courtyard', 'seek', 'railway', 'finale', 'backhall', 'timeoffice']) assert.equal(newcomerFits(kind, { roomType, variation: 'corridor' }, 1) || newcomerFits(kind, { roomType, variation: 'corridor' }, 2), false, `${kind} in ${roomType}`);
  for (const kind of NEW) assert.equal(newcomerFits(kind, { roomType: 'standard', variation: 'service' }, 3), false, `${kind} on the Back Stairs`);
});

test('every one of them reads where it comes from this table', () => {
  assert.equal(WAKEUP.from, NEWCOMERS.wakeup.doors[0]);
  assert.equal(DRIZZLE.from, NEWCOMERS.drizzle.doors[0]);
  assert.equal(DRIZZLE.to, NEWCOMERS.drizzle.doors[1]);
  assert.equal(STAIR_RUNNER.from, NEWCOMERS.runner.doors[0]);
  assert.equal(AUDITOR_RESIDENT.from, Array.from({ length: 100 }, (_, room) => room).find((room) => keepsOffice(room, 1)), 'its page in the book says the first door upstairs');
  for (const roomType of [...HALLWAYS, 'library', 'kitchen']) for (const variation of ['corridor', 'salon']) for (const floor of [1, 2, 3]) {
    const room = { roomType, variation };
    assert.equal(wakeupFits({ ...room, floor }), newcomerFits('wakeup', room, floor));
    assert.equal(auditorFits(room, floor), newcomerFits('auditor', room, floor));
    if (floor === 1) assert.equal(runnerFits(room), newcomerFits('runner', room, 1));
  }
});

// ---------------------------------------------------------------- how often
test('in the hotel everybody is still met on every difficulty, the newcomers about once a run, and the Rosace still most of all', (t) => {
  t.diagnostic(TIERS.map((label) => `${label}: ${Object.entries(measured(chooser, label, 1).count).map(([kind, n]) => `${kind} ${n.toFixed(2)} (${measured(copyBefore, label, 1).count[kind]?.toFixed(2) ?? 'new'})`).join(', ')}`).join(' | '));
  const shown = [];
  for (const label of TIERS) {
    const { count, visitors } = measured(chooser, label, 1);
    const before = measured(copyBefore, label, 1);
    assert.deepEqual(Object.keys(count).sort(), [...OLD_KINDS, ...NEW].sort(), label);
    for (const kind of [...OLD_KINDS, ...NEW]) assert.ok(count[kind] >= 0.9, `${label}: ${kind} comes ${count[kind].toFixed(2)} times a run`); // Doors 045 to 049, the Run Chase, take no visitors
    for (const kind of OLD_KINDS) if (kind !== MAKING_ROOM.kind) assert.ok(count[kind] >= before.count[kind] * 0.8, `${label}: ${kind} comes ${count[kind].toFixed(2)} times a run instead of ${before.count[kind].toFixed(2)}`);
    assert.ok(count.rush >= before.count.rush * 0.55, `${label}: the Rosace ${count.rush.toFixed(2)} instead of ${before.count.rush.toFixed(2)}`);
    for (const kind of [...OLD_KINDS, ...NEW]) if (kind !== 'rush' && kind !== 'screech') assert.ok(count[kind] < count.rush, `${label}: ${kind} ${count[kind].toFixed(2)}, the Rosace ${count.rush.toFixed(2)}`);
    assert.ok(visitors <= before.visitors + 0.3, `${label}: ${visitors.toFixed(1)} visitors a run instead of ${before.visitors.toFixed(1)}: they must not crowd the halls`);
    assert.ok(count.runner > 1.5 && count.runner < 3, `${label}: ${count.runner.toFixed(2)} Runner halls a run`);
    shown.push(`${label}: ${NEW.map((kind) => `${kind} ${count[kind].toFixed(2)}`).join(', ')}, the Rosace ${before.count.rush.toFixed(2)} -> ${count.rush.toFixed(2)}, visitors ${before.visitors.toFixed(1)} -> ${visitors.toFixed(1)}`);
  }
  t.diagnostic(shown.join(' | '));
});

test('in the Cellars everybody is still met on every difficulty, Clatter still most of all, and the three who come down there about once a run', (t) => {
  t.diagnostic(TIERS.map((label) => `${label}: ${Object.entries(measured(chooser, label, 2).count).map(([kind, n]) => `${kind} ${n.toFixed(2)} (${measured(copyBefore, label, 2).count[kind]?.toFixed(2) ?? 'new'})`).join(', ')}`).join(' | '));
  const shown = [];
  for (const label of TIERS) {
    const { count, visitors } = measured(chooser, label, 2);
    const before = measured(copyBefore, label, 2);
    // Five come through these halls, not seven, so each newcomer weighs more down here: everybody keeps three quarters of their visits at least.
    for (const kind of Object.keys(before.count)) assert.ok(count[kind] >= before.count[kind] * 0.75 && count[kind] >= 0.9, `${label}: ${kind} comes ${count[kind].toFixed(2)} times a run instead of ${before.count[kind].toFixed(2)}`);
    for (const kind of ['drizzle', 'auditor', 'wakeup']) assert.ok(count[kind] >= (label === 'Easy' ? 0.75 : 0.85), `${label}: ${kind} comes ${count[kind]?.toFixed(2)} times a run`);
    assert.equal(count.runner, undefined, 'no Runner below');
    for (const kind of Object.keys(count)) if (kind !== 'rush' && kind !== 'screech') assert.ok(count[kind] < count.rush, `${label}: ${kind} ${count[kind].toFixed(2)}, Clatter ${count.rush.toFixed(2)}`);
    assert.ok(visitors <= before.visitors + 0.3, `${label}: ${visitors.toFixed(1)} visitors a run instead of ${before.visitors.toFixed(1)}`);
    shown.push(`${label}: ${['drizzle', 'auditor', 'wakeup'].map((kind) => `${kind} ${count[kind].toFixed(2)}`).join(', ')}, Clatter ${before.count.rush.toFixed(2)} -> ${count.rush.toFixed(2)}`);
  }
  t.diagnostic(shown.join(' | '));
});

test('the Rosace makes room only where a newcomer may come, and never below its least', () => {
  assert.equal(makingRoom('rush', 42, 30, 1, { roomType: 'library', variation: 'straight' }), 42, 'nobody new comes into the library');
  assert.equal(makingRoom('rush', 42, 8, 1, { roomType: 'standard', variation: 'corridor' }), 42, 'nor before Door 010');
  assert.equal(makingRoom('rush', 42, 30, 1, { roomType: 'standard', variation: 'corridor' }), 42 - NEWCOMERS.drizzle.weight[1]);
  assert.equal(makingRoom('rush', 42, 95, 1, { roomType: 'standard', variation: 'corridor' }), 42 - wakeupWeight(95, 1));
  assert.equal(makingRoom('rush', 42, 70, 1, { roomType: 'standard', variation: 'corridor' }), Math.max(MAKING_ROOM.least[1], 42 - NEWCOMERS.auditor.weight[1] - wakeupWeight(70, 1)));
  assert.equal(makingRoom('rush', 42, 70, 2, { roomType: 'standard', variation: 'corridor' }), 42, 'below, Clatter keeps his place');
  assert.equal(makingRoom('rush', 42, 20, 3, { roomType: 'standard', variation: 'service' }), 42, 'the Back Stairs have no newcomers');
  assert.equal(makingRoom('eyes', 20, 70, 1, { roomType: 'standard', variation: 'corridor' }), 20, 'and nobody else gives up anything');
  for (let room = 10; room < 100; room++) assert.ok(makingRoom('rush', 42, room, 1, { roomType: 'dark', variation: 'narrow' }) >= MAKING_ROOM.least[1]);
});

test('the table imports only what imports nothing, so that legacyRoomGeneration.js can read it without a circle', async () => {
  const fs = await import('node:fs');
  const read = (url) => fs.readFileSync(new URL(url), 'utf8');
  const importsOf = (code) => [...code.matchAll(/^import .* from '([^']+)';/gm)].map(([, from]) => from);
  const own = new URL('../src/world/newcomers.js', import.meta.url);
  assert.deepEqual(importsOf(read(own)).sort(), ['../core/nightHours.js', './floors.js']);
  for (const leaf of [(await import.meta.resolve('../src/core/nightHours.js')), (await import.meta.resolve('../src/world/floors.js'))]) assert.deepEqual(importsOf(read(leaf)), [], leaf);
});
