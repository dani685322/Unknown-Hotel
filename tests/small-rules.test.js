import assert from 'node:assert/strict';
import test from 'node:test';
import {
  LATCHLING, LODGER, SMALL_WORDS, THIMBLE, canCatch, catchThimble, createLatchling, createLodger, createThimble, enterWardrobe, latchlingFee, leaveWardrobe, payRent, rentOf, stepLatchling, stepLodger, stepThimble, thimbleWay,
} from '../src/entities/smallRules.js';
import { createWalkGrid, findPath, walkPath } from '../src/entities/pathing.js';
import { belowThings, planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../src/world/floors.js';
import { footOf } from '../src/world/furnishings.js';

const [WALK, SPRINT, REACTION, FRAME] = [6.25, 8.8, 0.6, 1 / 60];

// ---------------------------------------------------------------- the Latchling
/** `speedAt(time)` is how fast somebody moves. Returns what it did to them. */
function carry(speedAt, { fps = 60, seconds = 30, danger = () => false } = {}) {
  const state = createLatchling();
  let pinches = 0;
  for (let i = 0; i < seconds * fps; i++) {
    const time = i / fps;
    const event = stepLatchling(state, 1 / fps, { speed: speedAt(time), danger: danger(time) });
    if (event === 'pinches') pinches += 1;
    if (event === 'leaves' || event === 'drops') return { pinches, end: event, time };
  }
  return { pinches, end: null, time: seconds };
}

test('Latchling: whoever stops when the keys jingle is never pinched and is rid of it in two seconds', () => {
  for (const fps of [10, 30, 60, 144]) {
    const { pinches, end, time } = carry((now) => (now < REACTION ? WALK : 0), { fps });
    assert.equal(pinches, 0);
    assert.equal(end, 'leaves');
    assert.ok(time < REACTION + LATCHLING.still + 0.11, `${time.toFixed(2)} s, ${fps} pictures a second`);
  }
  assert.equal(carry((now) => (now < 1.9 ? SPRINT : 0)).pinches, 0, 'even who is slow to notice');
});

test('Latchling: walking on costs 32 at most, then it drops off without a coin', () => {
  for (const fps of [10, 60, 144]) for (const speed of [WALK, SPRINT, 3.25]) {
    const { pinches, end, time } = carry(() => speed, { fps });
    assert.equal(pinches * LATCHLING.damage, 32);
    assert.equal(end, 'drops');
    assert.ok(time > 7.9 && time < 8.4);
  }
});

test('Latchling: once you have stopped it does not pinch any more, and a moment of standing is not enough', () => {
  const late = carry((now) => (now < 1.99 || (now >= 2.5 && now < 2.55) ? WALK : 0));
  assert.equal(late.end, 'leaves');
  assert.ok(late.pinches <= 1);
  const stutter = carry((now) => (now % 1.1 < 0.3 ? WALK : 0), { seconds: 40 });
  assert.ok(stutter.pinches >= 3 && stutter.end !== 'leaves', 'little stops do not shake it off');
});

test('Latchling: standing still is not free, but it never takes more than there is', () => {
  assert.deepEqual([0, 1, 2, 3, 50, -4, undefined].map(latchlingFee), [0, 1, 2, 3, 3, 0, 0]);
  assert.match(SMALL_WORDS.latchling.leaves(3), /3 coins/);
  assert.match(SMALL_WORDS.latchling.leaves(0), /none/);
});

test('Latchling: while something big is about it does not pinch, so nobody has to stand still and run at once', () => {
  const { pinches } = carry(() => WALK, { danger: (now) => now < 6, seconds: 7.9 });
  assert.equal(pinches, 0);
  assert.equal(carry((now) => (now < 3 ? WALK : 0), { danger: () => true }).end, 'leaves');
});

// ---------------------------------------------------------------- Thimble
function* drawers(seeds) {
  for (const floor of [1, 2, 3]) for (let n = 1; n <= seeds; n++) {
    const seed = seedForFloor(n * 131, floor);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      if (!['standard', 'dark', 'locked', 'dupe'].includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed);
      if (plan.kit && !belowThings(plan.kit)) plan.kit = 'vault'; // a depth may be planned before its furniture is; here only the shape of the hall counts
      const hall = planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] });
      const { width, length, variation } = plan;
      const colliders = [...hall.colliders, ...hall.wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...hall.dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 })), ...hall.furniture.map(footOf)];
      const room = { originZ: 0, endZ: -length, width };
      for (const { x, z } of hall.dressers) yield { name: `${variation} ${roomNum}, seed ${seed}`, room, colliders, drawer: { x, z }, grid: createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, 0.4), width, length };
    }
  }
}

/** Somebody runs after him. Returns when they have him, or null if he gets away. */
function chase({ room, colliders, drawer, grid }, speed, gold = 20) {
  const state = createThimble(thimbleWay(drawer, room, colliders), gold);
  const me = { x: drawer.x - Math.sign(drawer.x) * 1.35, z: drawer.z };
  let path = [];
  for (let time = 0; state.mode !== 'gone'; time += FRAME) {
    stepThimble(state, FRAME);
    if (time > REACTION && Math.round(time * 60) % 12 === 0) path = findPath(grid, me, state.at);
    walkPath(me, path, speed * FRAME);
    if (time > THIMBLE.hops + THIMBLE.slips && canCatch(state, me)) return { time, gold: catchThimble(state, me), where: state.at };
  }
  return null;
}

test('Thimble: he can be caught at a walk from every drawer in every hall, long before he goes', () => {
  let looked = 0; let longest = 0;
  for (const one of drawers(3)) {
    const caught = chase(one, WALK);
    assert.ok(caught, `out of reach in ${one.name}`);
    assert.equal(caught.gold, 10);
    longest = Math.max(longest, caught.time);
    looked++;
  }
  assert.ok(looked > 500, `${looked}`);
  assert.ok(longest < 9, `${longest.toFixed(1)} s`);
});

test('Thimble: he runs along the wall to the far end, and stops where there is free floor', () => {
  for (const { name, room, colliders, drawer, width, length } of drawers(2)) {
    const way = thimbleWay(drawer, room, colliders);
    const end = way.marks.at(-1);
    assert.ok(Math.abs(end.z - drawer.z) >= length / 2 - 1.3, `the far end in ${name}`);
    assert.ok(Math.abs(end.x) <= width / 2 - 1.1 && end.z < -1 && end.z > -length + 1);
    assert.ok(!colliders.some((box) => end.x > box.minX - 0.4 && end.x < box.maxX + 0.4 && end.z > box.minZ - 0.4 && end.z < box.maxZ + 0.4), `he sits in something in ${name}`);
  }
});

test('Thimble: whoever does nothing loses five gold, and nobody grabs him the moment he jumps', () => {
  const way = thimbleWay({ x: 4.6, z: -6 }, { originZ: 0, endZ: -26, width: 10.5 });
  const state = createThimble(way, 20);
  assert.equal(state.took, 5);
  const events = [];
  let grabbed = false;
  for (let time = 0; state.mode !== 'gone' && time < 40; time += FRAME) {
    const event = stepThimble(state, FRAME);
    if (event) events.push(event);
    if (canCatch(state, { x: 3.3, z: -6 })) grabbed = true;
  }
  assert.deepEqual(events, ['runs', 'ticks', 'gone']);
  assert.equal(grabbed, false, 'hammering E beside the drawer is no use');
  assert.equal(catchThimble(state, state.at), 0, 'gone is gone');
});

test('Thimble: a sprint catches him on the way, he takes no more than there is, and pays only once', () => {
  const way = thimbleWay({ x: -4.6, z: -3 }, { originZ: 0, endZ: -29, width: 10.5 });
  const me = { x: -4.2, z: -3 };
  const state = createThimble(way, 2);
  assert.equal(state.took, 2);
  let ran = 0;
  while (!canCatch(state, me) && ran < 10) { stepThimble(state, FRAME); if (ran > REACTION) me.z -= SPRINT * FRAME; ran += FRAME; }
  assert.equal(state.mode, 'runs');
  assert.equal(catchThimble(state, me), 7);
  assert.equal(catchThimble(state, me), 0);
  assert.equal(createThimble(way, 0).took, 0);
  assert.equal(createThimble(way, 'much').took, 0);
  assert.equal(THIMBLE.borrows + THIMBLE.thanks, 10);
});

// ---------------------------------------------------------------- the Lodger
/** Sits in a wardrobe. `pays` with so much gold in hand. Returns what happened when. */
function stay({ gold = 0, pays = false, seconds = 60, danger = () => false, state = createLodger(), name = '12:0', fps = 60 }) {
  enterWardrobe(state, name);
  const log = [];
  let asked = null;
  for (let i = 1; i <= seconds * fps; i++) {
    const time = i / fps;
    const event = stepLodger(state, 1 / fps, { danger: danger(time) });
    if (event) log.push([event, Math.round(time * 10) / 10]);
    if (event === 'knocks') asked = time;
    if (event === 'waits') asked = null;
    if (pays && asked !== null && time > asked + REACTION) {
      const { paid } = payRent(state, gold);
      gold -= paid;
      if (paid) log.push([`paid ${paid}`, Math.round(time * 10) / 10]);
      asked = null;
    }
    if (event === 'opens') break;
  }
  return { log, gold, state };
}

test('Lodger: he knocks after six seconds and holds the door open after ten, and nobody is hurt', () => {
  for (const fps of [10, 60, 144]) assert.deepEqual(stay({ fps }).log.map(([event, time]) => [event, Math.round(time)]), [['knocks', 6], ['opens', 10]]);
  assert.equal(LODGER.damage, undefined, 'there is no damage in his rules');
});

test('Lodger: a rent of 2, 4 and 8 keeps you in, six seconds each, and then the wardrobe is not for hire', () => {
  const { log, gold } = stay({ gold: 50, pays: true });
  assert.deepEqual(log.map(([event]) => event), ['knocks', 'paid 2', 'knocks', 'paid 4', 'knocks', 'paid 8', 'knocks', 'opens']);
  assert.equal(gold, 36);
  log.forEach(([event, time], i) => { if (event === 'knocks' && i) assert.ok(Math.abs(time - log[i - 1][1] - LODGER.knocks) < 0.15, `${time}`); });
  assert.ok(log.at(-1)[1] < 32, 'nobody lives in a wardrobe');
  assert.match(SMALL_WORDS.lodger.knocks(4), /4 gold/);
  assert.match(SMALL_WORDS.lodger.knocks(null), /back now/);
});

test('Lodger: no gold puts you out, and he asks for the right rent in each wardrobe', () => {
  const state = createLodger();
  assert.deepEqual(stay({ gold: 1, pays: true, state }).log.map(([event]) => event), ['knocks', 'opens']);
  enterWardrobe(state, '12:0');
  assert.equal(payRent(state, 99).why, 'early', 'he has to ask first');
  for (let i = 0; i < 61; i++) stepLodger(state, 0.1);
  assert.equal(payRent(state, 1).why, 'poor');
  assert.equal(payRent(state, 2).paid, 2);
  leaveWardrobe(state);
  enterWardrobe(state, '12:0');
  assert.equal(rentOf(state), 4, 'he remembers, even if you go out and in again');
  enterWardrobe(state, '14:1');
  assert.equal(rentOf(state), 2);
  assert.equal(stepLodger(createLodger(), 5), null, 'nobody is in a wardrobe');
});

test('Lodger: hiding from something big is safe to the end, whenever it comes', () => {
  for (let from = 0; from < 9.9; from += 0.7) for (const long of [3, 6, 15, 40]) {
    const { log } = stay({ danger: (time) => time >= from && time < from + long });
    const out = log.find(([event]) => event === 'opens')[1];
    assert.ok(out >= from + long + LODGER.calm + (LODGER.opens - LODGER.knocks) - 0.2, `put out at ${out}, the danger was gone at ${(from + long).toFixed(1)}`);
    assert.ok(log.every(([event, time]) => event === 'waits' || time < from || time >= from + long), 'not a sound from him meanwhile');
  }
});

test('Lodger: a slow screen does not eat the time for paying', () => {
  const state = createLodger();
  enterWardrobe(state, 'a');
  assert.equal(stepLodger(state, 30), 'knocks');
  assert.equal(stepLodger(state, 3.9), null);
  assert.equal(payRent(state, 10).paid, 2);
});
