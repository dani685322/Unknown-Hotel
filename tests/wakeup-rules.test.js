import assert from 'node:assert/strict';
import test from 'node:test';
import {
  WAKEUP, WAKEUP_CALLS, WAKEUP_WORDS, canPress, clipOf, createWakeup, dialGlow, mergeWakeup, pressStop, readWakeup, springFor, stepWakeup, tellTime, tickGap,
  wakeupAbout, wakeupAt, wakeupDanger, wakeupFits, wakeupHall, wakeupState, wakeupWeight,
} from '../src/entities/wakeupRules.js';
import { createWalkGrid, findPath, walkPath } from '../src/entities/pathing.js';
import { belowThings, planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../src/world/floors.js';
import { SPECIAL_ROOMS } from '../src/world/specialRooms.js';
import { difficultyTier } from '../src/data/balance.js';
import { hourWords } from '../src/core/nightHours.js';
import { footOf } from '../src/world/furnishings.js';

const [WALK, REACTION, FRAME] = [6.25, 0.6, 1 / 60];
const HELL = 0.7;
const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];

/** The halls of some runs as the game builds them, each at the origin, where it may come: with furniture, its own view of them, and where a player can stand. */
function hallsOf(floor, seeds) {
  const halls = [];
  for (let n = 1; n <= seeds; n++) {
    const seed = seedForFloor(n * 97, floor);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      const plan = createRoomPlan(roomNum, seed);
      if (!ORDINARY.includes(roomType) || !wakeupFits({ roomType, variation: plan.variation, floor })) continue;
      if (plan.kit && !belowThings(plan.kit)) plan.kit = 'vault'; // as in cover-rules.test.js: here only the shape of the hall counts
      const built = planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] });
      const hall = wakeupHall({ ...plan, entranceX, exitX }, built);
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width: plan.width, length: plan.length, colliders: hall.solid }, 0.4);
      halls.push({ name: `${plan.variation} ${roomNum}, seed ${seed}`, seed, roomNum, roomType, variation: plan.variation, entranceX, exitX, built, hall, grid, spots: spotsOf(grid, { x: entranceX, z: -1.2 }) });
    }
  }
  return halls;
}
const cache = new Map();
const halls = (floor) => { if (!cache.has(floor)) cache.set(floor, hallsOf(floor, 3)); return cache.get(floor); };

/** All places on the floor that can be walked to from the door. */
function spotsOf({ cols, rows, open, minX, minZ }, door) {
  const placeAt = (cell) => ({ x: minX + (cell % cols) * 0.4, z: minZ + Math.floor(cell / cols) * 0.4 });
  const away = (cell) => Math.hypot(placeAt(cell).x - door.x, placeAt(cell).z - door.z);
  const cells = [...open.keys()].filter((cell) => open[cell]);
  const queue = [cells.reduce((best, cell) => (away(cell) < away(best) ? cell : best), cells[0])];
  const seen = new Set(queue);
  for (const cell of queue) {
    const col = cell % cols;
    for (const next of [cell - cols, cell + cols, col > 0 ? cell - 1 : -1, col < cols - 1 ? cell + 1 : -1]) if (next >= 0 && next < cols * rows && open[next] && !seen.has(next)) { seen.add(next); queue.push(next); }
  }
  return queue.map(placeAt);
}
const some = (spots, step) => spots.filter((_, i) => i % step === 0);

/**
 * Somebody stands somewhere in the hall when it finds them, reacts, walks to it by the shortest way and presses the stop the moment it is in reach.
 * `start`: the door of its round where it finds them. It is made to come at once, as it does after WAKEUP.waits seconds: then it can be farthest away.
 */
function goForIt(h, { start, from, factor = 1, fps = 60, speed = WALK }) {
  const state = createWakeup({ hall: h.hall, seed: h.seed, roomNum: h.roomNum, factor, start });
  state.inside = WAKEUP.waits;
  const me = { id: 'me', x: from.x, z: from.z };
  const events = [];
  let react = Infinity; let path = []; let plan = 0;
  for (let time = 0; time < 20 && wakeupAbout(state); time += 1 / fps) {
    const now = stepWakeup(state, 1 / fps, { guests: [me] });
    events.push(...now);
    if (now.includes('wakes')) react = time + REACTION;
    if (time < react || !wakeupAbout(state)) continue;
    if (pressStop(state, me) === 'stopped') break;
    if (time >= plan) { path = findPath(h.grid, me, wakeupAt(state)); plan = time + 0.25; }
    walkPath(me, path, speed / fps);
  }
  return { events, state };
}

// ---------------------------------------------------------------- fairness over real halls
test('whoever goes to it at a walk presses the stop before it rings, from anywhere in every hall of the hotel and the Cellars, on Normal and on Hell', (t) => {
  let looked = 0; let told = 0; let least = Infinity;
  for (const floor of [1, 2]) for (const h of halls(floor)) for (let start = 0; start < h.hall.doors.length; start++) for (const from of some(h.spots, 53)) {
    for (const factor of [1, HELL]) {
      const { events, state } = goForIt(h, { start, from, factor });
      assert.ok(events.includes('wakes'), `it never came in ${h.name}`);
      assert.ok(!events.includes('rings') && !events.includes('bursts'), `it rang for (${from.x.toFixed(1)}, ${from.z.toFixed(1)}), found at door ${start}, factor ${factor}, in ${h.name}`);
      assert.ok(['stopped', 'told'].includes(state.why), state.why);
      if (state.why === 'told') told++;
      else least = Math.min(least, state.left);
      looked++;
    }
  }
  assert.ok(looked > 5000, `${looked}`);
  assert.ok(least >= 1, `only ${least.toFixed(2)} s of its spring were left at the latest stop`);
  assert.ok(told < looked / 20, `${told} of ${looked} times a clock of the hall told it first`);
  t.diagnostic(`${looked} chases in ${halls(1).length} halls of the hotel and ${halls(2).length} of the Cellars; at the latest stop ${least.toFixed(2)} s of its spring were left; ${told} times a clock of the hall told it first`);
});

test('whoever walks through the hall, and goes for it when it strikes seven, stops it in time; whoever waits at the far door does not', () => {
  let walks = 0;
  for (const floor of [1, 2]) for (const h of halls(floor)) for (const factor of [1, HELL]) {
    const state = createWakeup({ hall: h.hall, seed: h.seed, roomNum: h.roomNum, factor });
    const me = { id: 'me', x: h.entranceX, z: -0.8 };
    const exit = { x: h.roomType === 'dupe' ? 2.4 : h.exitX, z: -h.hall.length + 1 };
    let path = findPath(h.grid, me, exit); let react = Infinity; let plan = 0; let woke = false; let rang = false;
    for (let time = 0; time < 60 && wakeupAbout(state); time += FRAME) {
      const events = stepWakeup(state, FRAME, { guests: [me] });
      rang ||= events.includes('rings');
      if (events.includes('wakes')) { woke = true; react = time + REACTION; }
      if (time < react) { walkPath(me, path, WALK * FRAME); continue; }
      if (pressStop(state, me) === 'stopped') break;
      if (time >= plan) { path = findPath(h.grid, me, wakeupAt(state)); plan = time + 0.25; }
      walkPath(me, path, WALK * FRAME);
    }
    assert.ok(woke, `nobody was found on the way through ${h.name}`);
    assert.equal(rang, false, `it rang in ${h.name}, factor ${factor}`);
    walks++;
  }
  assert.ok(walks > 800, `${walks}`);
  // Whoever stays at the far door and lets it come rings it, once, unless a clock of the hall tells it the time on the way.
  for (const h of halls(1).filter((one) => !one.hall.clocks.length).slice(0, 40)) {
    const state = createWakeup({ hall: h.hall, seed: h.seed, roomNum: h.roomNum });
    const me = { id: 'me', x: h.exitX, z: -h.hall.length + 1 };
    const events = [];
    for (let i = 0; i < 60 * 60 && wakeupAbout(state); i++) events.push(...stepWakeup(state, FRAME, { guests: [me] }));
    assert.deepEqual(['wakes', 'rings', 'bursts'].map((name) => events.filter((event) => event === name).length), [1, 1, 1], h.name);
  }
});

test('it keeps to its hall, never stands in the furniture, hops half a metre at most and never more often than the clip', () => {
  let looked = 0;
  for (const floor of [1, 2]) for (const h of halls(floor).filter((_, i) => i % 2 === 0)) for (const late of [false, true]) {
    const state = createWakeup({ hall: h.hall, seed: h.seed, roomNum: h.roomNum });
    const guest = { id: 'g', x: h.entranceX, z: -1 };
    const landings = [];
    let [hops, last, round] = [0, -Infinity, 0];
    for (let i = 0; i < 60 * 45 && wakeupAbout(state); i++) {
      if (late && i === 60 * 4) Object.assign(guest, { x: h.hall.width / 2 - 1.2, z: -h.hall.length / 2 }); // somebody who has gone on meanwhile
      const events = stepWakeup(state, FRAME, { guests: i > 60 * 20 || late ? [guest] : [] });
      if (events.includes('hops')) {
        hops++;
        if (state.mode === 'round') round++;
        assert.ok(Math.hypot(state.hop.to.x - state.hop.from.x, state.hop.to.z - state.hop.from.z) <= WAKEUP.hop.far + 0.002, 'places are told to a millimetre');
        assert.ok(i * FRAME - last >= WAKEUP.hop.seconds - 1e-6, `two hops ${(i * FRAME - last).toFixed(3)} s apart in ${h.name}`);
        last = i * FRAME;
      }
      if (events.includes('lands')) landings.push({ ...state.hop.to });
    }
    assert.ok(hops >= 3, `${hops} hops in ${h.name}`);
    if (!late && h.hall.doors.length > 1) assert.ok(round >= 6, `${round} hops of its round in ${h.name}: it does not go from door to door`);
    for (const { x, z } of landings) {
      assert.ok(Math.abs(x) < h.hall.width / 2 - WAKEUP.clearance + 0.05 && z < 0 && z > -h.hall.length, `out of the hall at (${x.toFixed(2)}, ${z.toFixed(2)}) in ${h.name}`);
      assert.ok(!h.hall.solid.some((box) => x > box.minX - 0.05 && x < box.maxX + 0.05 && z > box.minZ - 0.05 && z < box.maxZ + 0.05), `in the furniture at (${x.toFixed(2)}, ${z.toFixed(2)}) in ${h.name}`);
    }
    looked++;
  }
  assert.ok(looked > 400, `${looked}`);
});

test('it finds the doors of every hall, and where the walls have fewer than two the far door is one of them', () => {
  let without = 0; let one = 0;
  for (const floor of [1, 2]) for (const h of halls(floor)) {
    const { doors } = h.hall;
    assert.ok(doors.length >= 1, h.name);
    doors.forEach((door, i) => {
      if (i) assert.ok(door.z >= doors[i - 1].z, 'from the far end to the near one');
      const end = findPath(h.grid, { x: h.entranceX, z: -1.2 }, door).at(-1);
      assert.ok(end && Math.hypot(end.x - door.x, end.z - door.z) < 0.6, `a door that cannot be walked to in ${h.name}`);
    });
    const real = h.built.placements.filter(({ piece }) => /door/.test(piece));
    const inWalls = doors.filter(({ rotY }) => rotY !== Math.PI);
    inWalls.forEach(({ x, z }) => assert.ok(real.some((door) => Math.abs(door.z - z) < 0.01 && Math.sign(door.x) === Math.sign(x)), `no door behind (${x}, ${z}) in ${h.name}`));
    const far = doors.length > inWalls.length;
    assert.ok(!far || inWalls.length < 2, `the far door only where it is needed in ${h.name}`);
    assert.ok(far || inWalls.length > 0, `nowhere to listen in ${h.name}`);
    if (!inWalls.length) without++;
    if (inWalls.length === 1) one++;
  }
  assert.ok(without > 0 && without < 60, `${without} halls without a door in the walls`);
  assert.ok(one > 0, `${one} halls with one`);
  const clocks = halls(1).filter((h) => h.hall.clocks.length).length;
  assert.ok(clocks > 30, `${clocks} halls of the hotel have a clock that tells the time`);
  assert.equal(halls(2).filter((h) => h.hall.clocks.length).length, 0, 'the Cellars have none');
});

// ---------------------------------------------------------------- one clock, step by step
/**
 * A plain hall of the hotel, 22.75 m long and without furniture, with four guest doors. Its round, from the far end to the near one:
 * door 0 at (-4.45, -17.875), 1 at (4.45, -14.625), 2 at (4.45, -8.125), 3 at (-4.45, -4.875).
 */
const plainBuilt = (more = {}) => ({
  placements: [{ piece: 'guestdoor_a', x: -5.18, z: -4.875 }, { piece: 'guestdoor_b', x: 5.18, z: -8.125 }, { piece: 'guestdoor_open', x: 5.18, z: -14.625 }, { piece: 'guestdoor_a', x: -5.18, z: -17.875 }],
  props: [], colliders: [], wardrobes: [], dressers: [], ...more,
});
const plain = (more) => wakeupHall({ width: 10.5, length: 22.75, roomType: 'standard' }, plainBuilt(more));
const run = (state, seconds, options = {}, fps = 60) => { const events = []; for (let i = 0; i < Math.round(seconds * fps); i++) events.push(...stepWakeup(state, 1 / fps, options)); return events; };

test('left alone it strikes, whirrs, rings, and the house hears it once; then it rings itself to pieces', () => {
  for (const fps of [5, 15, 30, 60, 144]) {
    const state = createWakeup({ hall: plain(), start: 1 });
    const me = { id: 'me', x: 0, z: -15 }; // within six metres of its first door, in plain sight
    const at = {};
    for (let i = 1; i <= 25 * fps && state.mode !== 'gone'; i++) stepWakeup(state, 1 / fps, { guests: [me] }).forEach((event) => { at[event] ??= i / fps; });
    assert.deepEqual(Object.keys(at).filter((event) => ['wakes', 'whirrs', 'rings', 'bursts', 'gone'].includes(event)), ['wakes', 'whirrs', 'rings', 'bursts', 'gone'], `${fps} pictures a second`);
    const near = (value, wanted) => Math.abs(value - wanted) <= 1 / fps + 1e-6;
    assert.ok(near(at.rings - at.wakes, state.spring), `${fps}: rings after ${(at.rings - at.wakes).toFixed(3)} s, its spring is ${state.spring}`);
    assert.ok(near(at.whirrs, at.rings - WAKEUP.whirrs), `${fps}: whirrs`);
    assert.ok(near(at.bursts - at.rings, WAKEUP.carries + WAKEUP.late), `${fps}: bursts`);
    assert.equal(state.why, 'rang');
  }
  assert.equal(WAKEUP_CALLS, 'rush', 'it calls whoever comes through these halls: the Rosace, or Clatter in the Cellars');
});

test('it hops round the newer furniture that stands about (world/furnishings.js), not through it', () => {
  const table = { piece: 'cardtable', x: 0, z: -6.5, rotY: Math.PI / 2 }; // on the straight way from its third door to its fourth
  const box = footOf(table);
  const inside = ({ x, z }) => x > box.minX && x < box.maxX && z > box.minZ && z < box.maxZ;
  const went = (hall) => { const state = createWakeup({ hall, start: 2 }); return Array.from({ length: 20 * 60 }, () => { stepWakeup(state, FRAME); return wakeupAt(state); }); };
  assert.ok(went(plain()).some(inside), 'without the table that is its way');
  const round = went(plain({ furniture: [table] }));
  assert.ok(!round.some(inside), 'it goes round');
  assert.ok(round.some(({ x }) => x < -3), 'and gets to the other side');
});

test('its spring is as long as the difficulty says, and never shorter than a tired guest needs to it', () => {
  const tiers = ['Easy', 'Normal', 'Hard', 'Extreme', 'Hell'].map((label) => createWakeup({ hall: plain(), factor: difficultyTier(label).warning }));
  assert.deepEqual(tiers.map(({ fuse }) => Math.round(fuse * 100) / 100), [6.25, 5, 4.5, 4, 3.5]);
  tiers.slice(1).forEach((state, i) => assert.ok(state.carries < tiers[i].carries && state.carries >= WAKEUP.carries * WAKEUP.least - 1e-9));
  for (const odd of [undefined, NaN, 'much']) assert.equal(createWakeup({ hall: plain(), factor: odd }).fuse, WAKEUP.fuse, 'no number is an ordinary warning');
  const state = createWakeup({ hall: plain(), factor: HELL, start: 0 });
  assert.equal(springFor(state, { x: 0, z: -19 }), state.fuse, 'near enough: as the difficulty says');
  assert.ok(springFor(state, { x: 4, z: -1 }) > state.fuse + 0.5, 'far away: more time');
  assert.ok(Math.abs(springFor(state, { x: 4, z: -1 }) - (WAKEUP.needs.react + Math.hypot(4 + 4.45, 17.875 - 1) / WAKEUP.needs.walks)) < 0.01);
});

test('it finds whoever comes within six metres in plain sight, nobody in a wardrobe or behind a wall, and after a while whoever is in its hall', () => {
  // It stands at door 1, (4.45, -14.625), and listens there for 1.4 s before it goes on.
  const found = (guests, walls = [], seconds = 1.2) => { const hall = plain(); hall.walls = walls; const state = createWakeup({ hall, start: 1 }); return run(state, seconds, { guests }).includes('wakes') ? state.after : null; };
  assert.equal(found([{ id: 'a', x: 0, z: -7 }, { id: 'b', x: 0, z: -11 }]), 'b', 'the nearest');
  assert.equal(found([{ id: 'a', x: 4.45 - 5.9, z: -14.625 }]), 'a', 'just within six metres');
  assert.equal(found([{ id: 'a', x: 4.45 - 6.1, z: -14.625 }]), null, 'just beyond');
  assert.equal(found([{ id: 'a', x: 0, z: -11, hiding: true }]), null, 'in a wardrobe');
  assert.equal(found([{ id: 'a', x: 0, z: -11, down: true }]), null, 'down on the floor');
  assert.equal(found([{ id: 'a', x: 0, z: -11 }], [{ minX: -5.25, maxX: 5.25, minZ: -13.1, maxZ: -12.5 }]), null, 'behind a wall');
  assert.equal(found([{ id: 'a', x: 0, z: 0.5 }]), null, 'still in the room before');
  // A guest by the entrance whom its round never brings within six metres.
  assert.equal(found([{ id: 'a', x: 4, z: -1 }], [], WAKEUP.waits - 0.5), null);
  assert.equal(found([{ id: 'a', x: 4, z: -1 }], [], WAKEUP.waits + 0.1), 'a', 'by ear, after a while');
  assert.equal(found([{ id: 'a', x: 4, z: -1, hiding: true }], [], WAKEUP.waits + 3), null, 'but never a guest in a wardrobe');
});

test('while something else is about it finds nobody; only from seven on is it a danger, and a spring that runs runs on', () => {
  const state = createWakeup({ hall: plain(), start: 1 });
  const near = [{ id: 'a', x: 0, z: -13 }];
  assert.deepEqual(run(state, WAKEUP.waits + 2, { guests: near, danger: true }).filter((event) => event === 'wakes'), [], 'nobody can do both');
  assert.equal(wakeupDanger(state), false, 'on its round it asks nothing of anybody');
  const there = wakeupAt(state); // it has gone on with its round meanwhile
  near[0] = { id: 'a', x: there.x + (there.x > 0 ? -1.5 : 1.5), z: there.z };
  assert.deepEqual(run(state, 1, { guests: near, danger: true }).filter((event) => event === 'wakes'), [], 'not even right beside it');
  assert.ok(run(state, 0.2, { guests: near }).includes('wakes'), 'as soon as the other has gone');
  assert.equal(wakeupDanger(state), true);
  assert.ok(run(state, state.spring + 0.1, { guests: near, danger: true }).includes('rings'), 'its spring is not stopped by somebody else');
  assert.equal(pressStop(state, { id: 'a', ...wakeupAt(state) }), 'stopped');
  assert.equal(wakeupDanger(state), false);
});

test('on its round it goes from door to door, listens at each, and turns back at the last one', () => {
  const hall = plain();
  const state = createWakeup({ hall, start: 0 });
  const nearest = (at) => hall.doors.reduce((best, door, i) => (Math.hypot(door.x - at.x, door.z - at.z) < Math.hypot(hall.doors[best].x - at.x, hall.doors[best].z - at.z) ? i : best), 0);
  const visited = [];
  let listening = false;
  let hops = 0;
  for (let i = 0; i < 60 * 110; i++) {
    hops += stepWakeup(state, FRAME).filter((event) => event === 'hops').length;
    const now = !state.hop && state.listen > 0;
    if (now && !listening) visited.push(nearest(state.at));
    listening = now;
  }
  assert.deepEqual(visited.slice(0, 7), [0, 1, 2, 3, 2, 1, 0], 'toward the entrance first, then back');
  assert.ok(hops > 100, `${hops}`);
  assert.equal(stepWakeup(state, FRAME).filter((event) => event === 'wakes').length, 0, 'nobody to find');
});

test('the stop: from near enough only, before it has found anybody as well, and too late once the house has heard it', () => {
  const state = createWakeup({ hall: plain(), start: 1 });
  assert.equal(pressStop(state, { id: 'me', x: 0, z: -14.625 }), 'far');
  assert.equal(canPress(state, { x: 0, z: -14.625 }), false);
  assert.equal(canPress(state, { x: 3, z: -14.625 }), true);
  assert.equal(pressStop(state, { id: 'me', x: 3, z: -14.625 }), 'stopped', 'on its round');
  assert.equal(state.why, 'stopped');
  assert.deepEqual(run(state, 1), ['asleep']);
  assert.equal(pressStop(state, { id: 'me', x: 3, z: -14.625 }), null, 'asleep');
  assert.deepEqual(run(state, 30, { guests: [{ id: 'me', x: 4, z: -14 }] }), [], 'it does not wake again');

  const jumping = createWakeup({ hall: plain(), start: 1 });
  while (!(jumping.hop?.time > 0.3)) stepWakeup(jumping, FRAME, { guests: [{ id: 'me', x: 0, z: -13 }] });
  const inTheAir = wakeupAt(jumping);
  assert.equal(pressStop(jumping, { id: 'me', ...inTheAir }), 'stopped', 'in the air as well');
  assert.ok(Math.hypot(jumping.at.x - inTheAir.x, jumping.at.z - inTheAir.z) < 0.002 && jumping.hop === null, 'it comes down where it was');

  const ringing = createWakeup({ hall: plain(), start: 1 });
  const me = { id: 'me', x: 0, z: -13 };
  while (ringing.mode !== 'rings') stepWakeup(ringing, FRAME, { guests: [me] });
  const close = { id: 'me', ...wakeupAt(ringing) };
  run(ringing, ringing.carries - 0.1, { guests: [me] });
  assert.equal(canPress(ringing, close), true, 'it rings, but the house has not heard it yet');
  run(ringing, 0.2, { guests: [me] });
  assert.equal(pressStop(ringing, close), 'late');
  assert.deepEqual(run(ringing, WAKEUP.late + 0.05, { guests: [me] }), ['bursts']);
  assert.equal(pressStop(ringing, close), null);
});

test('a clock of the hall shows it the time, and so does the tower clock striking; neither helps once the house has heard it', () => {
  const hall = plain({ props: [{ kind: 'clock', x: 4.89, z: -11.375 }] });
  assert.deepEqual(hall.clocks, [{ x: 4.89, z: -11.375 }]);
  const state = createWakeup({ hall, start: 1 });
  const me = { id: 'me', x: 4, z: -9.5 }; // beyond the long-case clock: it comes past it to get here
  const events = run(state, 8, { guests: [me] });
  assert.deepEqual(events.filter((event) => ['wakes', 'told', 'rings'].includes(event)), ['wakes', 'told']);
  assert.equal(state.why, 'told');
  const wall = wakeupHall({ width: 10.5, length: 22.75 }, plainBuilt({ placements: [...plainBuilt().placements, { piece: 'wall_clock', x: 5.23, z: -11.375 }] }));
  assert.equal(wall.clocks.length, 1, 'a clock on the wall counts as well');

  const struck = createWakeup({ hall: plain(), start: 1 });
  run(struck, 2, { guests: [{ id: 'me', x: 0, z: -13 }] });
  assert.equal(tellTime(struck), 'told');
  assert.equal(struck.why, 'struck');
  const late = createWakeup({ hall: plain(), start: 1 });
  while (late.mode !== 'rings') stepWakeup(late, FRAME, { guests: [{ id: 'me', x: 0, z: -13 }] });
  run(late, late.carries + 0.05);
  assert.equal(tellTime(late), null, 'the house has heard it');
});

test('the seed says at which door it starts, in the far half of the hall, the same for everybody', () => {
  const hall = plain();
  for (let seed = 1; seed < 40; seed++) {
    const [a, b] = [0, 1].map(() => createWakeup({ hall, seed, roomNum: 70 }));
    assert.deepEqual(a.at, b.at);
    assert.ok(a.at.z < -hall.length / 2, `${a.at.z}`);
  }
  const starts = new Set(Array.from({ length: 40 }, (_, seed) => createWakeup({ hall, seed, roomNum: 70 }).at.z));
  assert.deepEqual([...starts].sort((a, b) => a - b), [-17.875, -14.625], 'both doors of the far half');
});

// ---------------------------------------------------------------- the night clock
// How often it comes next to everybody else is proven for all four newcomers together, by the test of their table (shared/tests/newcomers.test.js).
test('it is about only in the small hours, more often the nearer it gets to seven, in the hallways of the hotel and the Cellars', () => {
  assert.equal(hourWords(WAKEUP.from), '1 am');
  assert.equal(hourWords(WAKEUP.from - 1), 'midnight');
  assert.equal(wakeupWeight(WAKEUP.from - 1), 0);
  const weights = [59, 67, 75, 84, 92].map((door) => wakeupWeight(door));
  assert.deepEqual([59, 67, 75, 84, 92].map((door) => hourWords(door)), ['1 am', '2 am', '3 am', '4 am', '5 am']);
  weights.slice(1).forEach((weight, i) => assert.ok(weight > weights[i]));
  assert.ok(weights.at(-1) < 42, 'never as often as the Rosace');
  assert.equal(wakeupWeight(100), 0, 'six in the morning: the night is over');
  assert.ok(wakeupWeight(70, 2) > 0 && wakeupWeight(70, 2) < wakeupWeight(70, 1), 'the Cellars keep the hotel\'s hours, and it comes a little less often there');
  assert.equal(wakeupWeight(30, 3), 0);
  for (const roomType of ORDINARY) assert.ok(wakeupFits({ roomType, variation: 'corridor', floor: 1 }) && wakeupFits({ roomType, variation: 'corridor', floor: 2 }));
  assert.equal(wakeupFits({ roomType: 'standard', variation: 'salon', floor: 2 }), false, 'no rails for its ring to hum in');
  assert.equal(wakeupFits({ roomType: 'standard', variation: 'salon', floor: 1 }), true);
  assert.equal(wakeupFits({ roomType: 'standard', variation: 'service', floor: 3 }), false, 'the Back Stairs have their own clocks');
  for (const roomType of [...Object.keys(SPECIAL_ROOMS), 'library', 'dining', 'seek', 'railway', 'reception', 'finale', 'courtyard', 'backhall', 'timeoffice']) {
    assert.equal(wakeupFits({ roomType, floor: 1 }) || wakeupFits({ roomType, floor: 2 }), false, roomType);
  }
});

// ---------------------------------------------------------------- the party
test('a party sees one clock: the leader says where it hops and when the house has heard it, and everybody is told each time, however late', () => {
  for (let k = 0; k < 24; k++) {
    const hall = plain();
    const [leader, other] = [0, 1].map(() => createWakeup({ hall, seed: k, roomNum: 66 }));
    assert.deepEqual(leader.at, other.at, 'the seed says where it starts');
    const me = { id: 'lead', x: 2 - (k % 5), z: -7 - (k % 4) };
    const mail = []; const told = []; const said = [];
    for (let time = 0; time < 30 && leader.mode !== 'gone'; time += FRAME) {
      const events = stepWakeup(leader, FRAME, { guests: [me] });
      said.push(...events);
      if (events.some((event) => ['wakes', 'hops', 'rings', 'bursts'].includes(event))) mail.push({ at: time + 0.02 + (k % 6) * 0.04, state: JSON.parse(JSON.stringify(wakeupState(leader))) });
      while (mail[0]?.at <= time) assert.ok(mergeWakeup(other, mail.shift().state, true));
      told.push(...stepWakeup(other, FRAME * (k % 2 ? 0.97 : 1), { guests: [me], leads: false }));
    }
    for (const name of ['wakes', 'rings', 'bursts']) assert.equal(told.filter((event) => event === name).length, 1, `run ${k}: ${name}`);
    assert.ok(told.indexOf('wakes') < told.indexOf('rings') && told.indexOf('rings') < told.indexOf('bursts'), `run ${k}: ${told.filter((event) => event !== 'lands' && event !== 'hops')}`);
    assert.equal(told.filter((event) => event === 'hops').length, said.filter((event) => event === 'hops').length, `run ${k}: every hop the leader made`);
    assert.equal(told.filter((event) => event === 'lands').length, said.filter((event) => event === 'lands').length, `run ${k}: and every landing`);
    assert.deepEqual(other.at, leader.at, `run ${k}: it burst in the same place`);
  }
});

test('whoever of the party presses the stop has pressed it, and a word that comes a moment late still counts, but not after the house has heard it', () => {
  const hall = plain();
  const ring = () => {
    const [a, b] = [0, 1].map(() => createWakeup({ hall, start: 1 }));
    const me = { id: 'b', x: 0, z: -13 };
    while (a.mode !== 'rings') stepWakeup(a, FRAME, { guests: [me] });
    mergeWakeup(b, wakeupState(a), true);
    assert.deepEqual(stepWakeup(b, 0), ['wakes', 'whirrs', 'rings'], 'what the leader has told her');
    return [a, b];
  };
  // B presses it just in time on her own screen; her word reaches the leader 0.3 s later.
  let [leader, other] = ring();
  run(leader, other.carries - 0.05); run(other, other.carries - 0.05, { leads: false });
  assert.equal(pressStop(other, { id: 'b', ...wakeupAt(other) }), 'stopped');
  const word = JSON.parse(JSON.stringify(wakeupState(other)));
  assert.deepEqual(run(leader, 0.3), []);
  assert.ok(mergeWakeup(leader, word));
  assert.deepEqual(stepWakeup(leader, FRAME), ['stopped']);
  assert.equal(leader.by, 'b');
  assert.deepEqual(run(leader, 5).filter((event) => event === 'bursts'), [], 'nobody is called');
  // The same word half a second late: the leader has called whoever comes, and its burst is the end on every screen.
  [leader, other] = ring();
  run(leader, other.carries - 0.05); run(other, other.carries - 0.05, { leads: false });
  pressStop(other, { id: 'b', ...wakeupAt(other) });
  const lateWord = JSON.parse(JSON.stringify(wakeupState(other)));
  assert.deepEqual(run(leader, 0.5), ['bursts']);
  assert.ok(mergeWakeup(leader, lateWord));
  assert.equal(leader.mode, 'burst', 'it does not come back');
  assert.ok(mergeWakeup(other, wakeupState(leader), true));
  assert.deepEqual(stepWakeup(other, FRAME, { leads: false }), ['bursts']);
  // Whoever is not the leader never decides that the house has heard it, unless the leader has gone quiet for a long while.
  [leader, other] = ring();
  assert.deepEqual(run(other, other.carries + WAKEUP.lost - 0.1, { leads: false }), []);
  assert.deepEqual(run(other, 0.2, { leads: false }), ['bursts']);
});

test('nonsense from the network changes nothing, and a word from somebody who does not lead moves nothing but the stop', () => {
  const hall = plain();
  const state = createWakeup({ hall, start: 1 });
  run(state, 3, { guests: [{ id: 'a', x: 0, z: -12 }] });
  const good = wakeupState(state);
  const before = JSON.stringify(wakeupState(state));
  for (const bad of [null, 7, 'stop', {}, { ...good, mode: 'ringing' }, { ...good, at: { x: 99, z: -3 } }, { ...good, at: { x: 0, z: 4 } }, { ...good, door: 9 }, { ...good, door: 0.5 }, { ...good, way: 2 },
    { ...good, left: NaN }, { ...good, left: null }, { ...good, spring: 0 }, { ...good, left: 9, spring: 5 }, { ...good, hops: -1 }, { ...good, rang: -1 }, { ...good, why: 'bored' }, { ...good, time: Infinity },
    { ...good, hop: { from: { x: 0, z: -10 }, to: { x: 0, z: -12 }, time: 0.1 } }, { ...good, hop: { from: { x: 0, z: -10 }, to: { x: 0, z: -10.4 }, time: 3 } }]) {
    assert.equal(mergeWakeup(state, bad, true), false, JSON.stringify(bad)?.slice(0, 80));
  }
  assert.equal(JSON.stringify(wakeupState(state)), before);
  assert.equal(readWakeup({ ...good, after: 'x'.repeat(99) }, hall).after, null);
  assert.ok(mergeWakeup(state, { ...good, mode: 'rings', rang: 0.2, left: -0.2 }));
  assert.equal(state.mode, 'comes', 'only the leader says when it rings');
  assert.ok(mergeWakeup(state, { ...good, mode: 'settles', why: 'told', time: 0 }));
  assert.equal(state.mode, 'comes', 'nor what a clock of the hall has shown it');
  assert.ok(mergeWakeup(state, { ...good, mode: 'settles', why: 'struck', time: 0 }));
  assert.equal(state.why, 'struck', 'but anybody can hear the tower clock strike');
  assert.deepEqual(stepWakeup(state, FRAME), ['told']);
});

test('whoever comes in late is told where it stands and how far its spring has run', () => {
  const hall = plain();
  const leader = createWakeup({ hall, seed: 3, roomNum: 80 });
  run(leader, 2.5, { guests: [{ id: 'a', x: 0, z: -14 }] });
  const late = createWakeup({ hall, seed: 3, roomNum: 80 });
  assert.ok(mergeWakeup(late, JSON.parse(JSON.stringify(wakeupState(leader))), true));
  assert.ok(stepWakeup(late, FRAME, { leads: false }).includes('wakes'), 'with the warning');
  assert.ok(Math.abs(late.left - (leader.left - FRAME)) < 0.002);
  assert.deepEqual([late.spring, late.after, late.mode], [leader.spring, 'a', 'comes']);
});

// ---------------------------------------------------------------- how it looks
test('its dial only rises, holds and sinks: nothing blinks, let alone three times a second, and its ticks never come closer than seven a second', () => {
  const state = createWakeup({ hall: plain(), start: 1 });
  const me = { id: 'me', x: 0, z: -14 };
  let [last, rising, turns] = [dialGlow(state), false, 0];
  for (let i = 0; i < 240 * 14 && state.mode !== 'gone'; i++) {
    stepWakeup(state, 1 / 240, { guests: [me] });
    const glow = dialGlow(state);
    assert.ok(glow >= 0 && glow <= 1);
    if (glow > last + 1e-9) rising = true;
    if (glow < last - 1e-9 && rising) { turns++; rising = false; }
    last = glow;
    const gap = tickGap(state);
    if (gap !== null) assert.ok(gap >= 0.14 - 1e-9, `${gap}`);
  }
  assert.ok(turns <= 1, `${turns} times it went up and down again`);
  assert.equal(state.mode, 'gone');
  assert.deepEqual(['round', 'comes', 'rings', 'settles', 'asleep', 'burst'].map((mode) => clipOf({ mode, hop: null })), [null, null, 'ring', 'settle', 'settle', 'burst']);
  assert.equal(clipOf({ mode: 'comes', hop: { time: 0.1 } }), 'hop');
});

test('its hop keeps to the clip: on the ground until 0.175 s, in the air to 0.496 s, half a metre, the clang at 0.5', () => {
  const state = createWakeup({ hall: plain(), start: 1 });
  const me = { id: 'me', x: 0, z: -14 };
  const events = [];
  let hopAt = null;
  for (let i = 0; i < 600 && hopAt === null; i++) { const now = stepWakeup(state, 1 / 600, { guests: [me] }); events.push(...now); if (now.includes('hops')) hopAt = i; }
  const { from, to } = state.hop;
  const where = [];
  for (let i = 1; i <= 420; i++) { const now = stepWakeup(state, 1 / 600, { guests: [me] }); where.push({ time: i / 600, ...wakeupAt(state), lands: now.includes('lands') }); if (!state.hop) break; }
  const moved = (point) => Math.hypot(point.x - from.x, point.z - from.z);
  assert.ok(where.filter(({ time }) => time < WAKEUP.hop.up).every((point) => moved(point) < 1e-9), 'still on the ground');
  assert.ok(Math.abs(moved(where.find(({ time }) => time >= WAKEUP.hop.down)) - Math.hypot(to.x - from.x, to.z - from.z)) < 1e-9, 'down again');
  assert.ok(Math.abs(where.find(({ lands }) => lands).time - WAKEUP.hop.clang) < 2 / 600, 'the clang');
});

test('nothing it says borrows a name or a line from another game', () => {
  const BORROWED = [/\bRush\b/, /\bAmbush\b/, /\bScreech\b/, /\bEyes\b/, /\bHide\b/i, /\btimothy\b/i, /\bdupe\b/i, /\bSeek\b/, /\bFigure\b/, /Psst/, /Guiding/, /[Cc]rucifix/, /[Vv]itamins/, /[Ff]lashlight/, /[Ee]levator/, /You died/, /\bentity\b|\bentities\b/i, /rebound/i];
  const texts = Object.values(WAKEUP_WORDS).flatMap((word) => (typeof word === 'function' ? [word(null), word('Ada')] : [word]));
  for (const text of texts) for (const name of BORROWED) assert.ok(!name.test(text), `${text}`);
});
