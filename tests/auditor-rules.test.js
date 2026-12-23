import assert from 'node:assert/strict';
import test from 'node:test';
import {
  AUDITOR, AUDITOR_RESIDENT, AUDIT_WORDS, accountOf, auditDanger, auditEnd, auditGrid, auditKeepsDoor, auditStart, auditState, auditorFits, billFor, canCrank, crankAt, createAudit,
  dismissAudit, keepsOffice, lampLevel, laneHits, mergeAudit, owed, ownPlace, pullCrank, readAudit, settleAudit, stepAudit,
} from '../src/entities/auditorRules.js';
import { createWalkGrid, findPath, walkPath } from '../src/entities/pathing.js';
import { belowThings, planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { FLOORS, seedForFloor } from '../src/world/floors.js';
import { RESIDENTS } from '../src/data/register.js';
import { footOf } from '../src/world/furnishings.js';

const [WALK, REACTION, FRAME] = [6.25, 0.6, 1 / 60];
const HELL = 0.7;
const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];

/** Its steps return plain words, as in coverRules.js; what goes with each stands on the state. This puts the two together, for the checks below. */
const described = (state, type) => ({
  type,
  ...(type === 'hits' || type === 'caught' ? { who: state.caught?.who, gold: state.caught?.gold, damage: AUDITOR.damage } : {}),
  ...(type === 'settled' ? { by: state.settled?.by, how: state.settled?.how, paid: state.settled?.paid } : {}),
  ...(type === 'refund' ? { how: state.refund?.how, paid: state.refund?.paid } : {}),
  ...(type === 'counts' ? { lane: state.lane && { ...state.lane } } : {}),
  ...(['bows', 'leaves'].includes(type) && state.why ? { why: state.why } : {}),
  ...(type === 'gone' && auditEnd(state) ? { why: auditEnd(state) } : {}),
});

/** The halls of some runs as the game builds them, each at the origin: with furniture, and with the grid of where a player can stand. */
function hallsOf(floor, seeds) {
  const halls = [];
  for (let n = 1; n <= seeds; n++) {
    const seed = seedForFloor(n * 97, floor);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      if (!ORDINARY.includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed);
      if (plan.kit && !belowThings(plan.kit)) plan.kit = 'vault'; // a depth may be planned before its furniture is; here only the shape of the hall counts
      const hall = planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] });
      const { width, length, variation } = plan;
      const colliders = [...hall.colliders, ...hall.wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...hall.dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 })), ...hall.furniture.map(footOf)];
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, 0.4);
      halls.push({ name: `${variation} ${roomNum} on floor ${floor}, seed ${seed}`, floor, seed, roomNum, roomType, variation, width, length, originZ: 0, endZ: -length, entranceX, exitX, colliders, wardrobes: hall.wardrobes, grid, spots: spotsOf(grid, { x: entranceX, z: -1.2 }) });
    }
  }
  return halls;
}
const cache = new Map();
const halls = (floor) => { if (!cache.has(floor)) cache.set(floor, hallsOf(floor, 3)); return cache.get(floor); };
/** The hotel and the Cellars, where it keeps office. */
const officeHalls = () => [1, 2].flatMap((floor) => halls(floor));

const lengthOf = (from, path) => path.reduce((sum, point, i) => sum + Math.hypot(point.x - (path[i - 1] ?? from).x, point.z - (path[i - 1] ?? from).z), 0);
/** The shortest way to one of several places, or null. */
function shortest(grid, from, places) {
  let best = null;
  for (const place of places) {
    const path = findPath(grid, from, place);
    const end = path.at(-1);
    if (!end || Math.hypot(end.x - place.x, end.z - place.z) > 0.5) continue;
    const long = lengthOf(from, path);
    if (!best || long < best.long) best = { path, long, place };
  }
  return best;
}
/** All places on the floor that can be walked to from the door. */
function spotsOf({ cols, rows, open, minX, minZ }, door) {
  const placeOf = (cell) => ({ x: minX + (cell % cols) * 0.4, z: minZ + Math.floor(cell / cols) * 0.4 });
  const away = (cell) => Math.hypot(placeOf(cell).x - door.x, placeOf(cell).z - door.z);
  const cells = [...open.keys()].filter((cell) => open[cell]);
  const queue = [cells.reduce((best, cell) => (away(cell) < away(best) ? cell : best), cells[0])];
  const seen = new Set(queue);
  for (const cell of queue) {
    const col = cell % cols;
    for (const next of [cell - cols, cell + cols, col > 0 ? cell - 1 : -1, col < cols - 1 ? cell + 1 : -1]) if (next >= 0 && next < cols * rows && open[next] && !seen.has(next)) { seen.add(next); queue.push(next); }
  }
  return queue.map(placeOf);
}
/** The nearest places that fit, tried by the straight distance first. */
const nearestSpots = (spots, from, fits, count = 6) => spots.filter(fits).sort((a, b) => Math.hypot(a.x - from.x, a.z - from.z) - Math.hypot(b.x - from.x, b.z - from.z)).slice(0, count);
/** Where a guest stands when the lamp comes on: they have just come in, or are already some way into the hall. */
const startsIn = (hall) => [0.08, 0.3, 0.55].map((share) => nearestSpots(hall.spots, { x: hall.entranceX, z: -hall.length * share }, () => true, 1)[0]);

/**
 * One visit, from its lamp to its going, of a guest with 140 gold. `act(state, me, time, events)` is what the guest does after every picture.
 * Returns what happened: hits, the events with their times, when the door opened.
 */
function visit(hall, from, { factor = 1, act = () => {}, seconds = 60, fps = 60, until = () => false, gold = 140, danger = () => false } = {}) {
  const me = { id: 'me', x: from.x, z: from.z, gold };
  const state = createAudit({ hall, colliders: hall.colliders, guests: [me], factor });
  const seen = [];
  let [hits, time, opened] = [0, 0, null];
  while (time < seconds && state.mode !== 'gone' && !until(state, seen)) {
    const events = stepAudit(state, 1 / fps, { guests: [me], me: 'me', danger: danger(time) });
    time += 1 / fps;
    for (const type of events) {
      const event = { ...described(state, type), time };
      seen.push(event);
      if (type === 'hits') { hits += 1; me.gold -= event.gold; }
    }
    act(state, me, time, events);
    if (opened === null && !auditKeepsDoor(state)) opened = time;
  }
  return { state, me, hits, time, seen, opened };
}
const count = (seen, type) => seen.filter((event) => event.type === type).length;

/** Somebody who settles up a reaction after it begins to count, or after `after` seconds. */
const settler = (after = Infinity) => {
  let pays = after;
  return (state, me, time, events) => {
    if (events.includes('counts')) pays = Math.min(pays, time + REACTION);
    if (time < pays || !auditKeepsDoor(state)) return;
    const bill = owed(state);
    me.paid = settleAudit(state, me);
    assert.equal(me.paid.paid, bill, 'what the strip says, no more');
    me.gold -= me.paid.paid;
  };
};
/** Somebody who stands where they are until it begins to count, and then, a reaction later, walks to the nearest place out of its lane. `spare` gets the seconds they had left each time. */
const dodger = (hall, spare = []) => {
  let react = Infinity;
  let path = null;
  let outAt = null;
  return (state, me, time, events) => {
    if (events.includes('strikes') && outAt !== null) spare.push(time - outAt);
    if (events.includes('counts')) { react = time + REACTION; path = null; outAt = null; }
    if (time >= react && !path) path = shortest(hall.grid, me, nearestSpots(hall.spots, me, (spot) => !laneHits(state.lane, spot, 0.25)))?.path ?? [];
    if (path) walkPath(me, path, WALK * FRAME);
    if (path && outAt === null && !laneHits(state.lane, me)) outAt = time;
  };
};
/**
 * Somebody who goes for its crank. While it counts they step out of its lane, to the side of its crank if that is hardly farther, and wait there;
 * a reaction after its drawer has missed them they go for the crank, and pull it as soon as it stands still within reach.
 */
const cranker = (hall) => {
  let react = Infinity;
  let path = [];
  let think = 0;
  return (state, me, time, events) => {
    if (events.includes('counts') || events.includes('strikes')) { react = time + REACTION; think = 0; }
    if (time < react || !auditKeepsDoor(state)) return;
    if (canCrank(state, me)) { assert.ok(pullCrank(state, 'me', me)); return; }
    if (time >= think) {
      think = time + 0.1;
      const danger = state.mode === 'counts' || (state.mode === 'charges' && state.time < AUDITOR.out);
      if (danger) {
        const clear = (spot) => !laneHits(state.lane, spot, 0.25);
        if (clear(me)) path = [];
        else {
          const [anyway, crankSide] = [nearestSpots(hall.spots, me, clear, 4), nearestSpots(hall.spots, me, (spot) => clear(spot) && ownPlace(state, spot).x > 0, 4)].map((spots) => shortest(hall.grid, me, spots));
          path = (crankSide && (!anyway || crankSide.long < anyway.long + 0.8) ? crankSide : anyway)?.path ?? [];
        }
      } else path = shortest(hall.grid, me, nearestSpots(hall.spots, me, (spot) => canCrank(state, spot), 4))?.path ?? [];
    }
    walkPath(me, path, WALK * FRAME);
  };
};

// ---------------------------------------------------------------- when and where
test('it keeps office in the small hours of the hotel and from C30 in the Cellars, never on the Back Stairs and never in a room of the table', () => {
  const doors = (floor) => Array.from({ length: FLOORS[floor].rooms + 1 }, (_, room) => room).filter((room) => keepsOffice(room, floor));
  const hotel = doors(1);
  assert.equal(hotel[0], 51, 'after the Long Corridor at midnight');
  assert.equal(hotel.at(-1), 91, 'the books close at five');
  assert.ok(!hotel.includes(71) && !hotel.includes(85), 'the Long Way Round and the Library have work of their own');
  assert.deepEqual(hotel.filter((room) => room < 50 || room > 91), []);
  const cellars = doors(2);
  assert.deepEqual([cellars[0], cellars.at(-1)], [30, 99]);
  assert.ok(!cellars.includes(37) && !cellars.includes(57) && !cellars.includes(77));
  assert.deepEqual(doors(3), [], 'the Back Stairs have no time for accounts');
  for (const odd of [NaN, 60.5, -3, undefined, 'sixty']) assert.equal(keepsOffice(odd, 1), false);
  assert.equal(keepsOffice('60', 1), true, 'a door number in words counts, as everywhere in floors.js');
  assert.equal(keepsOffice(60, 7), false, 'a floor nobody has heard of');
});

test('only the ordinary halls suit it', () => {
  for (const roomType of ORDINARY) assert.ok(auditorFits({ roomType }, 1) && auditorFits({ roomType }, 2), roomType);
  for (const roomType of ['library', 'dining', 'kitchen', 'ballroom', 'railway', 'lake', 'longhall', 'lostproperty', 'seek', 'winehall', 'finale']) assert.equal(auditorFits({ roomType }, 1), false, roomType);
  assert.equal(auditorFits({ roomType: 'standard' }, 3), false);
  assert.equal(auditorFits({}, 1), false);
});

// ---------------------------------------------------------------- the bill
test('the bill: a tenth of the purse, at least 3 and at most 25, never more than there is, and one more for every two lines up to fifteen', () => {
  assert.deepEqual([0, 1, 2, 3, 5, 30, 31, 140, 250, 999].map(billFor), [0, 1, 2, 3, 3, 3, 4, 14, 25, 25]);
  for (const odd of [NaN, -40, undefined, null, 'lots']) assert.equal(billFor(odd), 0);
  assert.equal(billFor('60'), 6, 'a number in words is still a number');
  assert.deepEqual([0, 1, 2, 3, 29, 30, 31, 400].map((lines) => owed({ base: 14, lines })), [14, 14, 15, 15, 28, 29, 29, 29]);
  assert.equal(owed({ base: 0, lines: 40 }), 0, 'an empty purse owes nothing, however much it walks');
  assert.ok(AUDITOR.bill.most + AUDITOR.interest.most <= 40, 'never more than fair');
});

test('it goes over the account of the richest guest in the hall: of two as rich the first in the alphabet, never one on the floor or outside', () => {
  const at = { x: 0, z: -3 };
  assert.deepEqual(accountOf([{ id: 'mia', ...at, gold: 40 }, { id: 'ben', ...at, gold: 90 }, { id: 'ali', ...at, gold: 12 }]), { id: 'ben', gold: 90 });
  assert.equal(accountOf([{ id: 'mia', gold: 50 }, { id: 'ben', gold: 50 }]).id, 'ben');
  assert.equal(accountOf([{ id: 'mia', gold: 500, down: true }, { id: 'ben', gold: 5 }]).id, 'ben');
  assert.equal(accountOf([{ id: 'mia', gold: 500, inside: false }, { id: 'ben', gold: 5 }]).id, 'ben');
  assert.equal(accountOf([{ id: '__proto__', gold: 500 }, { id: 7, gold: 500 }]), null);
  const hall = { roomType: 'standard', originZ: 0, endZ: -22, entranceX: 0, exitX: 0, width: 10.5, length: 22 };
  const state = createAudit({ hall, guests: [{ id: 'mia', ...at, gold: 40 }, { id: 'ben', x: 1, z: -2, gold: 90 }] });
  assert.deepEqual([state.account, state.base, owed(state)], ['ben', 9, 9]);
});

// ---------------------------------------------------------------- where its lamp comes on
test('its lamp comes on by the far door on free floor in every hall of the hotel and the Cellars, and from there it can walk the whole hall', () => {
  let looked = 0;
  for (const hall of officeHalls()) {
    const grid = auditGrid(hall, hall.colliders);
    const come = { x: hall.entranceX, z: -1.2 };
    const start = auditStart(hall, hall.colliders, come, grid);
    assert.ok(start.z <= hall.endZ + 4.5, `${start.z.toFixed(1)} in ${hall.name}: it should stand by the far door`);
    assert.ok(Math.abs(start.x) <= hall.width / 2 - 0.4, hall.name);
    assert.ok(!hall.colliders.some((box) => start.x > box.minX - 0.42 && start.x < box.maxX + 0.42 && start.z > box.minZ - 0.42 && start.z < box.maxZ + 0.42), `it stands in something in ${hall.name}`);
    const way = findPath(grid, start, come).at(-1);
    assert.ok(way && Math.hypot(way.x - come.x, way.z - come.z) < 1.2, `it cannot walk to the door you came in by in ${hall.name}`);
    assert.ok(Math.hypot(start.x - come.x, start.z - come.z) > 12, `${hall.name}: it must have far to come`);
    const far = auditStart(hall, hall.colliders, { x: 0, z: hall.endZ + 2 }, grid);
    assert.ok(far.z >= -4.5, `whoever is far in has it come from the door they came in by, in ${hall.name}`);
    looked++;
  }
  assert.ok(looked > 300, `${looked}`);
});

test('before two doors it stands between them, so it does not tell which one is right', () => {
  const twins = officeHalls().filter(({ roomType }) => roomType === 'dupe');
  assert.ok(twins.length > 10);
  for (const hall of twins) {
    const [left, right] = [-2.4, 2.4].map((exitX) => auditStart({ ...hall, exitX }, hall.colliders, { x: hall.entranceX, z: -1.2 }));
    assert.deepEqual(left, right, hall.name);
  }
});

// ---------------------------------------------------------------- whoever does nothing
test('whoever does nothing is caught once: its drawer takes what the strip says, 25 health, and then it bows and goes', () => {
  let looked = 0;
  for (const hall of officeHalls().filter((_, i) => i % 9 === 0)) {
    const [from] = startsIn(hall);
    const { hits, seen, opened, me } = visit(hall, from);
    if (!seen.some(({ type }) => type === 'counts')) continue; // furniture between it and you all the time: that is cover
    assert.equal(hits, 1, hall.name);
    const caught = seen.find(({ type }) => type === 'hits');
    assert.equal(caught.damage, AUDITOR.damage);
    assert.ok(caught.gold >= 14 && caught.gold <= 14 + AUDITOR.interest.most, `${caught.gold}`);
    assert.equal(me.gold, 140 - caught.gold);
    assert.deepEqual(seen.filter(({ type }) => ['hits', 'bows', 'leaves', 'gone'].includes(type)).map(({ type }) => type), ['hits', 'bows', 'leaves', 'gone']);
    assert.ok(Math.abs(opened - caught.time) < 0.02, 'the door opens when the account is closed');
    looked++;
  }
  assert.ok(looked > 30, `${looked}`);
});

// ---------------------------------------------------------------- the fairness of it
test('FAIR: whoever settles up a reaction after it begins to count is never touched, in every hall of the hotel and the Cellars, on Normal and on Hell', (t) => {
  let looked = 0;
  const [bills, warned] = [[], []];
  for (const hall of officeHalls().filter((_, i) => i % 2 === 0)) for (const from of startsIn(hall)) for (const factor of [1, HELL]) {
    const { hits, me, state, seen, opened, time } = visit(hall, from, { factor, act: settler() });
    assert.equal(hits, 0, `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}, factor ${factor}`);
    if (!me.paid) continue; // it never had a clear line to count them: nothing to pay, and nothing touched them
    assert.equal(me.paid.how, 'coins');
    assert.equal(state.mode, 'gone', `it has not gone in ${hall.name}`);
    bills.push(me.paid.paid);
    warned.push(seen.find(({ type }) => type === 'counts').time);
    const paidAt = seen.find(({ type }) => type === 'counts').time + REACTION;
    assert.ok(Math.abs(opened - paidAt) < 0.05, 'the door opens the moment you pay');
    assert.ok(time - paidAt < AUDITOR.fetchesFor + 5, `${(time - paidAt).toFixed(1)} s to collect the coins in ${hall.name}`);
    assert.deepEqual(seen.filter(({ type }) => ['tallies', 'takes', 'pockets', 'bows', 'leaves', 'gone'].includes(type)).map(({ type }) => type), ['tallies', 'takes', 'pockets', 'bows', 'leaves', 'gone']);
    looked++;
  }
  assert.ok(looked > 500, `${looked}`);
  t.diagnostic(`${looked} visits paid for; a guest with 140 gold paid ${Math.min(...bills)} to ${Math.max(...bills)} gold; the first count came ${Math.min(...warned).toFixed(1)} s after the lamp at the soonest`);
});

test('FAIR: whoever steps out of its lane a reaction after it begins to count is never touched, at a walk, on Normal and on Hell, however often it comes again', (t) => {
  let looked = 0;
  let strikes = 0;
  const spare = { 1: [], [HELL]: [] };
  for (const hall of officeHalls().filter((_, i) => i % 2 === 1)) for (const from of startsIn(hall)) for (const factor of [1, HELL]) {
    const { hits, seen } = visit(hall, from, { factor, act: dodger(hall, spare[factor]), seconds: 45, until: (state, events) => count(events, 'strikes') >= 3 });
    assert.equal(hits, 0, `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}, factor ${factor}`);
    strikes += count(seen, 'strikes');
    looked++;
  }
  assert.ok(looked > 500 && strikes > looked * 2.5, `${looked} visits, ${strikes} charges stepped out of`);
  t.diagnostic(`${looked} visits, ${strikes} charges stepped out of; out of its lane with at least ${Math.min(...spare[1]).toFixed(2)} s to spare on Normal and ${Math.min(...spare[HELL]).toFixed(2)} s on Hell`);
});

test('FAIR: whoever steps out of its lane to the side of its crank and pulls it before it counts again ends the visit unhurt and pays nothing', (t) => {
  let [looked, rung, first] = [0, 0, 0];
  for (const hall of officeHalls().filter((_, i) => i % 3 === 0)) for (const factor of [1, HELL]) {
    const [, from] = startsIn(hall);
    const { hits, state, me, seen } = visit(hall, from, { factor, act: cranker(hall), seconds: 45 });
    assert.equal(hits, 0, `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}, factor ${factor}`);
    if (state.settled?.how === 'crank') { rung++; assert.equal(me.gold, 140); if (!count(seen, 'strikes')) first++; }
    looked++;
  }
  assert.ok(looked > 200 && rung >= looked * 0.6, `${rung} of ${looked} rang up NO SALE`);
  t.diagnostic(`${rung} of ${looked} visits ended at the crank, ${first} of them before it had charged even once`);
});

// ---------------------------------------------------------------- the ways past it, one by one
const plain = { roomType: 'standard', originZ: 0, endZ: -22, entranceX: 0, exitX: 0, width: 10.5, length: 22 };
const walkUntil = (state, guests, test, seconds = 30, me = 'me', leads = true, danger = false) => {
  const all = [];
  for (let t = 0; t < seconds && !test(state, all); t += FRAME) all.push(...stepAudit(state, FRAME, { guests, me, leads, danger }).map((type) => described(state, type)));
  return all;
};

test('a receipt settles for nothing; the guest it audits settles with all they have if it is less; anybody else puts down the whole bill', () => {
  const me = { id: 'me', x: 0, z: -3, gold: 140 };
  const shown = createAudit({ hall: plain, guests: [me] });
  assert.deepEqual(settleAudit(shown, { ...me, receipts: 1 }), { paid: 0, how: 'receipt' });
  assert.equal(auditKeepsDoor(shown), false);
  const events = walkUntil(shown, [me], (state) => state.mode === 'gone');
  assert.deepEqual(events.filter(({ type }) => !['prints', 'clank'].includes(type)).map(({ type }) => type), ['reads', 'bows', 'leaves', 'gone'], 'the next step tells that it reads the receipt');
  assert.equal(auditEnd(shown), 'receipt');
  const poor = { id: 'me', x: 0, z: -3, gold: 140 };
  const state = createAudit({ hall: plain, guests: [poor] });
  assert.deepEqual(settleAudit(state, { ...poor, gold: 5 }), { paid: 5, how: 'coins' }, 'it takes what there is');
  const other = createAudit({ hall: plain, guests: [poor, { id: 'zoe', x: 1, z: -2, gold: 3 }] });
  assert.deepEqual(settleAudit(other, { id: 'zoe', x: 1, z: -2, gold: 3 }), { paid: 0, why: 'poor' }, 'a friend must have the whole bill');
  assert.deepEqual(settleAudit(other, { id: 'zoe', x: 1, z: -2, gold: 30 }), { paid: 14, how: 'coins' });
  assert.deepEqual(settleAudit(other, { id: 'zoe', x: 1, z: -2, gold: 30 }), { paid: 0, why: 'closed' }, 'once is enough');
  const broke = createAudit({ hall: plain, guests: [poor] });
  assert.deepEqual(settleAudit(broke, { ...poor, gold: 0 }), { paid: 0, why: 'poor' });
  assert.deepEqual(settleAudit(broke, { id: 'me', gold: 99 }), { paid: 0, why: 'closed' }, 'nobody pays from nowhere');
});

test('its crank is reached from its side only, not in front of its drawer, not while it turns by itself, and by anybody', () => {
  const state = createAudit({ hall: plain, account: 'me', base: 14, at: { x: 0, z: -10, heading: 0 } }); // it looks along +z, toward the door you came in by
  const handle = crankAt(state);
  assert.ok(Math.abs(handle.x - AUDITOR.crank.x) < 1e-9 && Math.abs(handle.z - (-10 + AUDITOR.crank.z)) < 1e-9, 'on its +x side: on your right as it faces you');
  assert.equal(canCrank(state, { x: 0.9, z: -10.1 }), false, 'while it looks up the account, the crank turns');
  state.mode = 'walks';
  assert.ok(canCrank(state, { x: 0.9, z: -10.1 }));
  assert.ok(canCrank(state, { x: 1.4, z: -10.4 }));
  const own = ownPlace(state, { x: 1.4, z: -10.4 });
  assert.ok(Math.abs(own.x - 1.4) < 1e-9 && Math.abs(own.z + 0.4) < 1e-9, 'x toward its crank, z toward its drawer');
  assert.equal(canCrank(state, { x: -0.9, z: -10.1 }), false, 'the other side has no crank');
  assert.equal(canCrank(state, { x: 0, z: -8.9 }), false, 'in front of its drawer');
  assert.equal(canCrank(state, { x: 2.2, z: -10.1 }), false, 'too far');
  for (const mode of ['counts', 'charges', 'looks']) {
    Object.assign(state, { mode, time: 0.1, lane: { x: 0, z: -10, heading: 0, skid: 1.6 } });
    assert.equal(canCrank(state, { x: 0.9, z: -10.1 }), false, `not while it ${mode}`);
  }
  Object.assign(state, { mode: 'recovers', time: 0.2 });
  assert.ok(pullCrank(state, 'zoe', { x: 0.9, z: -10.1 }), 'a friend may pull it while it stands after a charge');
  assert.deepEqual([state.mode, state.settled.how, state.settled.by, auditKeepsDoor(state)], ['rings', 'crank', 'zoe', false]);
  assert.deepEqual(stepAudit(state, 0), ['rings'], 'and the next step tells it, for NO SALE');
  assert.equal(pullCrank(state, 'me', { x: 0.9, z: -10.1 }), false, 'NO SALE once');
  const turned = createAudit({ hall: plain, account: 'me', base: 14, at: { x: 0, z: -10, heading: Math.PI / 2 } }); // looking along +x, its crank is on the side toward the far end
  turned.mode = 'walks';
  assert.ok(canCrank(turned, { x: 0, z: -11 }) && !canCrank(turned, { x: 0, z: -9 }));
});

test('the way on stays shut while the account is open, and opens the moment it is closed, however it is closed', () => {
  const me = { id: 'me', x: 0, z: -3, gold: 140 };
  for (const close of [
    (state) => settleAudit(state, me),
    (state) => settleAudit(state, { ...me, receipts: 2 }),
    (state) => { Object.assign(state, { x: 0, z: -3.8, heading: Math.PI }); return pullCrank(state, 'me', { x: -0.9, z: -3.9 }); },
    (state) => dismissAudit(state),
  ]) {
    const state = createAudit({ hall: plain, guests: [me] });
    walkUntil(state, [me], (s) => s.mode === 'walks');
    assert.equal(auditKeepsDoor(state), true);
    assert.ok(close(state));
    assert.equal(auditKeepsDoor(state), false, close.toString());
    walkUntil(state, [me], (s) => s.mode === 'gone');
    assert.equal(state.mode, 'gone');
  }
  const nil = createAudit({ hall: plain, guests: [{ ...me, gold: 0 }] });
  assert.equal(auditKeepsDoor(nil), false, 'an empty purse keeps no door shut');
  const events = walkUntil(nil, [{ ...me, gold: 0 }], (s) => s.mode === 'gone');
  assert.deepEqual(events.filter(({ type }) => !['prints', 'clank'].includes(type)).map(({ type }) => type), ['bows', 'leaves', 'gone']);
  assert.equal(nil.why, 'nil');
});

test('the sign sends it away as its drawer reaches you, and nothing is taken', () => {
  const me = { id: 'me', x: 0, z: -3, gold: 140 };
  const state = createAudit({ hall: plain, guests: [me] });
  const events = walkUntil(state, [me], (s, all) => all.some(({ type }) => type === 'hits'));
  assert.ok(events.some(({ type }) => type === 'hits'));
  assert.ok(dismissAudit(state));
  assert.deepEqual([state.caught, state.why, state.mode], [null, 'sign', 'leaves']);
  assert.equal(dismissAudit(state), false, 'once');
  assert.deepEqual(stepAudit(state, 0), ['leaves'], 'the next step tells that it goes');
  walkUntil(state, [me], (s) => s.mode === 'gone');
  assert.deepEqual([state.mode, auditEnd(state)], ['gone', 'sign']);
});

test('in a wardrobe it waits outside and prints nothing; whoever climbs out has time to step aside; whoever goes back out of the hall is waited for at the door', () => {
  const front = { x: -2.6, z: -11 }; // where you stand when you climb out of a wardrobe by the left wall
  const me = { id: 'me', ...front, gold: 140, hiding: true };
  const state = createAudit({ hall: plain, guests: [me] });
  walkUntil(state, [me], (s) => s.mode === 'waits');
  assert.equal(state.mode, 'waits');
  const lines = state.lines;
  assert.ok(Math.abs(Math.hypot(state.x - front.x, state.z - front.z) - AUDITOR.waits) < 0.2, 'it keeps its distance');
  const quiet = walkUntil(state, [me], () => false, 20);
  assert.deepEqual([quiet.filter(({ type }) => ['prints', 'counts', 'strikes', 'hits'].includes(type)), state.lines, state.mode], [[], lines, 'waits'], 'twenty quiet seconds');
  // Out again: it counts, and a reaction later they step aside, across its lane.
  me.hiding = false;
  let [react, hits, aside] = [Infinity, 0, null];
  for (let time = 0; time < 8; time += FRAME) {
    const events = stepAudit(state, FRAME, { guests: [me], me: 'me' });
    if (events.includes('counts')) { react = time + REACTION; aside = { x: me.x + Math.cos(state.lane.heading) * 1.6, z: me.z - Math.sin(state.lane.heading) * 1.6 }; }
    if (events.includes('hits')) hits++;
    if (time >= react) walkPath(me, [aside], WALK * FRAME);
  }
  assert.ok(react < Infinity, 'it counted them when they came out');
  assert.equal(hits, 0);
  const stays = { id: 'me', ...front, gold: 140 };
  const careless = createAudit({ hall: plain, guests: [{ ...stays, hiding: true }] });
  walkUntil(careless, [{ ...stays, hiding: true }], (s) => s.mode === 'waits');
  assert.equal(walkUntil(careless, [stays], (s) => s.mode === 'bows').filter(({ type }) => type === 'hits').length, 1, 'whoever climbs out and stands there is caught');
  // Somebody else goes back through the door they came in by.
  const away = { id: 'me', x: 0, z: 1.5, gold: 140, inside: false };
  const waiting = createAudit({ hall: plain, guests: [{ ...away, inside: true, z: -2 }] });
  walkUntil(waiting, [away], (s) => s.mode === 'waits');
  assert.ok(Math.hypot(waiting.x - plain.entranceX, waiting.z - (plain.originZ - AUDITOR.fromDoor)) < 0.3, `${waiting.x}, ${waiting.z}`);
  assert.equal(auditKeepsDoor(waiting), true, 'nobody gets on without the account');
  // A minute later the leader's word still makes sense.
  walkUntil(waiting, [away], () => false, 70);
  assert.ok(waiting.time > 60 && readAudit(auditState(waiting)), 'a long wait is no nonsense');
});

test('whoever falls, or leaves the party, closes the account: it goes without a bow, and takes nothing', () => {
  const me = { id: 'me', x: 0, z: -3, gold: 140 };
  const state = createAudit({ hall: plain, guests: [me] });
  walkUntil(state, [me], (s) => s.mode === 'walks');
  const events = walkUntil(state, [{ ...me, down: true }], (s) => s.mode === 'gone');
  assert.deepEqual(events.filter(({ type }) => ['bows', 'leaves', 'gone', 'hits'].includes(type)).map(({ type, why }) => `${type}${why ? ` ${why}` : ''}`), ['leaves closed', 'gone closed']);
  const left = createAudit({ hall: plain, guests: [me] });
  walkUntil(left, [me], (s) => s.mode === 'walks');
  walkUntil(left, [], (s) => s.mode === 'gone');
  assert.equal(left.why, 'closed');
  const follower = createAudit({ hall: plain, account: 'me', base: 14, at: { x: 0, z: -20, heading: Math.PI } });
  walkUntil(follower, [], () => false, 3, 'other', false);
  assert.deepEqual([follower.mode, follower.why], ['walks', null], 'only the leader closes an account');
});

test('while something else is about it begins no count, and a count it had begun is lost; only its count and its drawer are a danger', () => {
  const me = { id: 'me', x: 0, z: -3, gold: 140 };
  const state = createAudit({ hall: plain, guests: [me] });
  const busy = walkUntil(state, [me], () => false, 12, 'me', true, true);
  assert.deepEqual(busy.filter(({ type }) => ['counts', 'charges', 'hits'].includes(type)), [], 'nobody can do both');
  assert.equal(auditDanger(state), false);
  walkUntil(state, [me], (s) => s.mode === 'counts');
  assert.equal(auditDanger(state), true, 'it counts as soon as the other has gone');
  walkUntil(state, [me], (s) => s.time > 0.5);
  const lost = walkUntil(state, [me], (s) => s.mode !== 'counts', 1, 'me', true, true);
  assert.deepEqual(lost.map(({ type }) => type), ['recovers'], 'it loses count');
  assert.equal(walkUntil(state, [me], (s) => s.mode === 'bows').filter(({ type }) => type === 'hits').length, 1, 'and then begins again');
  // Only the leader loses count: whoever follows waits for the word.
  const follower = createAudit({ hall: plain, account: 'me', base: 14, at: { x: 0, z: -6, heading: Math.PI } });
  Object.assign(follower, { mode: 'counts', time: 0.2, lane: { x: 0, z: -6, heading: Math.PI, skid: 1.6 } });
  assert.deepEqual(walkUntil(follower, [me], (s) => s.time > 0.6, 1, 'other', false, true).filter(({ type }) => type === 'recovers'), []);
});

// ---------------------------------------------------------------- the same on every screen
test('a slow screen changes nothing: whoever stands still is caught once, at the same moment, and every clank is heard', () => {
  const at = [];
  for (const fps of [5, 15, 60, 144]) {
    const { hits, seen } = visit(plain, { x: 0.4, z: -3 }, { fps });
    assert.equal(hits, 1, `${fps} pictures a second`);
    assert.equal(count(seen, 'clank'), 4, 'two when it looks up the account and two when it counts');
    at.push(seen.find(({ type }) => type === 'hits').time);
  }
  for (const time of at) assert.ok(Math.abs(time - at[2]) <= 0.2 + 1e-6, `${at.map((t) => t.toFixed(2))}`);
});

test('its lamp never flashes: it swells no more than three times a second and never jumps, and the count clip keeps its two clanks in step', () => {
  for (const factor of [1, HELL]) {
    const hall = officeHalls().find(({ variation }) => variation === 'narrow');
    const [from] = startsIn(hall);
    const me = { id: 'me', ...from, gold: 140 };
    const state = createAudit({ hall, colliders: hall.colliders, guests: [me], factor });
    const levels = [];
    const act = dodger(hall);
    for (let time = 0; time < 30 && state.mode !== 'gone'; time += FRAME) {
      const events = stepAudit(state, FRAME, { guests: [me], me: 'me' });
      act(state, me, time, events);
      levels.push(lampLevel(state));
    }
    for (let i = 1; i < levels.length; i++) assert.ok(Math.abs(levels[i] - levels[i - 1]) < 0.06, `a jump of ${(levels[i] - levels[i - 1]).toFixed(3)} at ${(i * FRAME).toFixed(2)} s`);
    const peaks = levels.map((level, i) => i > 0 && i < levels.length - 1 && level > levels[i - 1] && level >= levels[i + 1]).map((peak, i) => (peak ? i * FRAME : null)).filter((t) => t !== null);
    for (let i = 0; i < peaks.length; i++) assert.ok(peaks.filter((t) => t >= peaks[i] && t < peaks[i] + 1).length <= 3, `swells at ${peaks.slice(i, i + 5).map((t) => t.toFixed(2))}`);
    assert.ok(Math.max(...levels) <= 1.4 && levels[0] < 0.1);
  }
  const counting = createAudit({ hall: plain, account: 'me', base: 14, at: { x: 0, z: -6, heading: 0 }, factor: HELL });
  Object.assign(counting, { mode: 'counts', time: 0, lane: { x: 0, z: -6, heading: 0, skid: 1.6 } });
  const clanks = [];
  for (let t = 0; t < counting.counts; t += 0.01) if (stepAudit(counting, 0.01, { guests: [{ id: 'me', x: 3, z: -3, gold: 140 }], me: 'me' }).includes('clank')) clanks.push(t + 0.01);
  assert.deepEqual(clanks.map((t) => Math.round((t / counting.counts) * 1.6 * 100) / 100), [0.51, 1.31], 'the clanks of the clip, played faster on Hell');
});

test('on harder floors it counts faster and walks faster, but its feet keep pace and no difficulty takes more than its part', () => {
  const of = (factor) => createAudit({ hall: plain, account: 'me', base: 14, at: { x: 0, z: -20, heading: Math.PI }, factor });
  const [easy, normal, hell] = [1.25, 1, 0.7].map(of);
  assert.deepEqual([easy.counts, normal.counts].map((s) => Math.round(s * 100) / 100), [2, 1.6]);
  assert.ok(Math.abs(hell.counts - 1.12) < 1e-9 && of(0.4).counts === hell.counts);
  assert.ok(easy.walks < normal.walks && normal.walks < hell.walks && hell.walks <= AUDITOR.fastest);
  for (const odd of [undefined, NaN, 'much']) assert.deepEqual([of(odd).counts, of(odd).walks], [normal.counts, normal.walks], 'no number is an ordinary visit');
  assert.ok(hell.counts > REACTION + 0.3, 'even on Hell there is time to react and step aside');
});

// ---------------------------------------------------------------- the party
/** A leader and a follower who tell each other what changes, `late` seconds late. `act(name, state, me, time, events)` is what each player does. */
function party({ guests, late = 0.08, act = () => {}, seconds = 30, fps = 60 }) {
  const leader = createAudit({ hall: plain, guests });
  const follower = createAudit({ hall: plain, account: leader.account, base: leader.base, at: { x: leader.x, z: leader.z, heading: leader.heading } });
  const mail = [];
  const told = { lead: [], follow: [] };
  const send = (time, to, state, from) => mail.push({ at: time + late, to, state: JSON.parse(JSON.stringify(auditState(state))), from });
  let [time, sentAt] = [0, 0];
  const closedBy = (state) => JSON.stringify([state.settled, state.caught, state.why]);
  while (time < seconds && (leader.mode !== 'gone' || follower.mode !== 'gone')) {
    time += 1 / fps;
    const [beforeLeader, beforeFollower] = [closedBy(leader), closedBy(follower)];
    const leads = stepAudit(leader, 1 / fps, { guests, me: 'lead', leads: true });
    const follows = stepAudit(follower, 1 / fps, { guests, me: 'follow', leads: false });
    told.lead.push(...leads.map((type) => ({ ...described(leader, type), time })));
    told.follow.push(...follows.map((type) => ({ ...described(follower, type), time })));
    act('lead', leader, guests.find(({ id }) => id === 'lead'), time, leads);
    act('follow', follower, guests.find(({ id }) => id === 'follow'), time, follows);
    if (leads.some((type) => !['prints', 'clank'].includes(type)) || closedBy(leader) !== beforeLeader || time - sentAt > 0.5) { send(time, 'follow', leader, 'lead'); sentAt = time; }
    if (follows.includes('hits') || closedBy(follower) !== beforeFollower) send(time, 'lead', follower, 'follow');
    while (mail.length && mail[0].at <= time) {
      const { to, state, from } = mail.shift();
      const closed = closedBy(leader);
      const target = to === 'follow' ? follower : leader;
      assert.ok(mergeAudit(target, state, to === 'follow', { from, me: to }), 'every word makes sense');
      told[to].push(...stepAudit(target, 0).map((type) => ({ ...described(target, type), time, merged: true }))); // what the word has changed, as the next step tells it
      if (to === 'lead' && closedBy(leader) !== closed) { send(time, 'follow', leader, 'lead'); sentAt = time; } // the leader tells everybody what it has taken on
    }
  }
  return { leader, follower, told, time };
}

test('in a party the leader decides when it counts; the guest it audits is told in time and judges their own catch, and everybody sees it bow', () => {
  for (const late of [0.02, 0.1, 0.25]) {
    const guests = [{ id: 'lead', x: 3, z: -4, gold: 20 }, { id: 'follow', x: 0, z: -3, gold: 140 }];
    const { leader, follower, told } = party({ guests, late });
    assert.equal(leader.account, 'follow', 'the richer guest');
    assert.equal(told.lead.filter(({ type }) => type === 'hits').length, 0, 'the leader never judges somebody else');
    const hits = told.follow.filter(({ type }) => type === 'hits');
    assert.equal(hits.length, 1, `${late} s late`);
    assert.ok(told.follow.some(({ type, merged }) => type === 'counts' && merged), 'the follower was told that it counts');
    assert.deepEqual([leader.mode, follower.mode, leader.caught, follower.caught], ['gone', 'gone', follower.caught, { who: 'follow', gold: hits[0].gold }]);
    assert.ok(told.lead.some(({ type }) => type === 'caught'), 'the leader heard of the catch');
  }
});

test('in a party anybody can settle the account; of two who pay at once one is paid back, and the door is open for both', () => {
  // The follower pays for the leader, who is audited.
  const guests = [{ id: 'lead', x: 0, z: -3, gold: 140 }, { id: 'follow', x: 2, z: -2, gold: 60 }];
  let [paid, bill] = [null, null];
  const { leader, follower, told } = party({
    guests, act: (who, state, me, time) => { if (who === 'follow' && time > 3 && !paid) { bill = owed(state); paid = settleAudit(state, me); } },
  });
  assert.deepEqual(paid, { paid: bill, how: 'coins' }, 'what the strip said on the screen of whoever paid');
  assert.equal(leader.settled.paid, bill);
  assert.deepEqual([leader.settled.by, follower.settled.by, leader.mode, follower.mode], ['follow', 'follow', 'gone', 'gone']);
  assert.ok(told.lead.some(({ type, by }) => type === 'settled' && by === 'follow'));
  assert.equal(told.lead.filter(({ type }) => type === 'hits').length + told.follow.filter(({ type }) => type === 'hits').length, 0);
  // Both pay in the same moment: the leader's word stands, and the follower's coins jump back.
  const both = [{ id: 'lead', x: 0, z: -3, gold: 140 }, { id: 'follow', x: 2, z: -2, gold: 60 }];
  const pays = {};
  const race = party({ guests: both, late: 0.2, act: (who, state, me, time) => { if (time > 3 && !pays[who]) pays[who] = settleAudit(state, me); } });
  assert.equal(race.leader.settled.by, 'lead');
  assert.equal(race.follower.settled.by, 'lead');
  assert.deepEqual(race.told.follow.filter(({ type }) => type === 'refund').map(({ how, paid: back }) => [how, back]), [['coins', pays.follow.paid]]);
  assert.equal(race.told.lead.filter(({ type }) => type === 'refund').length, 0);
  assert.equal(auditKeepsDoor(race.leader) || auditKeepsDoor(race.follower), false);
});

test('nonsense from the network changes nothing, a friend cannot say that somebody else was caught, and it does not come back', () => {
  const me = { id: 'me', x: 0, z: -3, gold: 140 };
  const state = createAudit({ hall: plain, guests: [me] });
  walkUntil(state, [me], (s) => s.mode === 'walks');
  const good = auditState(state);
  const before = JSON.stringify(auditState(state));
  for (const bad of [null, 5, 'walks', {}, { ...good, mode: 'dances' }, { ...good, time: -1 }, { ...good, time: NaN }, { ...good, time: 1e6 }, { ...good, base: 26 }, { ...good, base: 2.5 }, { ...good, x: 1e9 },
    { ...good, account: '__proto__' }, { ...good, account: 12 }, { ...good, lane: { x: 0, z: -3, heading: 0, skid: 9 } }, { ...good, lane: 'there' }, { ...good, settled: { by: 'zoe', how: 'charm', paid: 1, x: 0, z: 0 } },
    { ...good, settled: { by: 'zoe', how: 'coins', paid: -4, x: 0, z: 0 } }, { ...good, caught: { who: 'me', gold: 1e6 } }, { ...good, why: 'bored' }, { ...good, lines: -1 }, { ...good, charges: 1.5 }]) {
    assert.equal(mergeAudit(state, bad, true), false, JSON.stringify(bad)?.slice(0, 80));
    assert.equal(readAudit(bad), null);
  }
  assert.equal(JSON.stringify(auditState(state)), before);
  // Only the guest it audits can tell of their own catch, only the leader can close an account for another reason.
  assert.equal(mergeAudit(state, { ...good, caught: { who: 'me', gold: 14 } }, false, { from: 'zoe' }), true);
  assert.deepEqual(stepAudit(state, 0), []);
  assert.equal(mergeAudit(state, { ...good, why: 'closed' }, false, { from: 'zoe' }), true);
  assert.deepEqual(stepAudit(state, 0), []);
  assert.equal(JSON.stringify(auditState(state)), before);
  assert.ok(mergeAudit(state, { ...good, caught: { who: 'me', gold: 14 }, mode: 'bows', time: 0 }, false, { from: 'me' }));
  assert.ok(stepAudit(state, 0).includes('caught'));
  assert.equal(state.mode, 'bows');
  walkUntil(state, [me], (s) => s.mode === 'gone');
  assert.equal(mergeAudit(state, good, true), true);
  assert.deepEqual(stepAudit(state, 0), [], 'it does not come back');
  assert.equal(state.mode, 'gone');
});

test('a word that puts its clock back a little does not make its drawer come out twice', () => {
  const me = { id: 'me', x: 0, z: -9.2, gold: 140 }; // 1.8 m before its drawer: in its lane
  const mine = createAudit({ hall: plain, account: 'me', base: 14, at: { x: 0, z: -11, heading: 0 } });
  assert.ok(laneHits({ x: 0, z: -11, heading: 0, skid: 1.6 }, me));
  const word = { ...auditState(mine), mode: 'charges', time: 0.25, charges: 1, lane: { x: 0, z: -11, heading: 0, skid: 1.6 } };
  mergeAudit(mine, word, true, { me: 'me' });
  const first = walkUntil(mine, [{ ...me, x: 3 }], (s) => s.time >= 0.4, 1, 'me', false); // aside when it strikes
  assert.deepEqual(first.filter(({ type }) => ['strikes', 'hits'].includes(type)).map(({ type }) => type), ['strikes']);
  mergeAudit(mine, { ...word, time: 0.27 }, true, { me: 'me' }); // the same charge, told again a moment late
  const again = walkUntil(mine, [me], (s) => s.mode !== 'charges', 2, 'me', false); // now in its lane
  assert.deepEqual(again.filter(({ type }) => ['strikes', 'hits'].includes(type)), [], 'one charge, one strike');
  mergeAudit(mine, { ...word, time: 0.1, charges: 2 }, true, { me: 'me' }); // a new charge
  const next = walkUntil(mine, [me], (s) => s.mode !== 'charges', 2, 'me', false);
  assert.deepEqual(next.filter(({ type }) => ['strikes', 'hits'].includes(type)).map(({ type }) => type), ['hits']);
});

test('whoever comes in later is given the same visit as far as it has got', () => {
  const guests = [{ id: 'lead', x: 0, z: -3, gold: 140 }];
  const leader = createAudit({ hall: plain, guests });
  walkUntil(leader, guests, (s) => s.mode === 'counts', 30, 'lead');
  walkUntil(leader, guests, (s) => s.time > 0.4, 2, 'lead');
  const word = JSON.parse(JSON.stringify(auditState(leader)));
  const late = createAudit({ hall: plain, account: word.account, base: word.base, at: { x: word.x, z: word.z, heading: word.heading } });
  assert.ok(mergeAudit(late, word, true, { me: 'late' }));
  assert.ok(stepAudit(late, 0).includes('counts'));
  assert.deepEqual(auditState(late), auditState(leader));
  assert.equal(owed(late), owed(leader));
});

// ---------------------------------------------------------------- its words
test('its words are its own, and so is its page in the register', () => {
  const BORROWED = [
    /\bRush\b|\bRUSH\b/, /\bAmbush\b|\bAMBUSH\b/, /\bScreech\b|\bSCREECH\b/, /\bEyes\b|\bEYES\b/, /\bHIDE\b|\bHide\b/, /\btimothy\b/i, /\bdupe\b/i, /\bSeek\b|\bSEEK\b/, /\bFigure\b|\bFIGURE\b/,
    /Psst/, /Guiding/, /[Cc]rucifix|CRUCIFIX/, /[Vv]itamins/, /[Ff]lashlight/, /[Ee]levator/, /You died/, /Eliminated by/, /rebound/i, /\bentity\b|\bentities\b/i, /Shadow (arms|hands)/, /Electrical Room/, /Doors-style/i,
  ];
  const texts = [...Object.values(AUDIT_WORDS).map((words) => (typeof words === 'function' ? words('Mia', 14) : words)), ...Object.values(AUDITOR_RESIDENT).map(String)];
  for (const text of texts) for (const name of BORROWED) assert.ok(!name.test(text), text);
  assert.deepEqual(RESIDENTS.filter(({ id, name }) => id === AUDITOR_RESIDENT.id || name === AUDITOR_RESIDENT.name), [AUDITOR_RESIDENT], 'its page in the book, once');
  assert.ok(keepsOffice(AUDITOR_RESIDENT.from, 1) && !keepsOffice(AUDITOR_RESIDENT.from - 1, 1), 'the first door it is met behind');
  assert.equal(AUDIT_WORDS.caught(0).includes('0 gold'), false);
});
