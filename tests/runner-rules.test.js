import assert from 'node:assert/strict';
import test from 'node:test';
import {
  STAIR_RUNNER, RUNNER_WORDS, runnerStrip, createCaptive, createRunner, freeGuest, freedAt, holdGuest, mergeRunner, onRunner, readRunner, restsAt, rockCaptive, roomBehind,
  rolledAt, runnerAt, runnerCatches, runnerDanger, runnerFits, runnerHolds, runnerRooms, runnerState, runnerWarning, springRunner, stepCaptive, stepRunner, stepUnroll, unrollCaptive,
  unrollRunner,
} from '../src/entities/runnerRules.js';
import { createWalkGrid, findPath, lineClear, walkPath } from '../src/entities/pathing.js';
import { belowThings, planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { FLOORS, seedForFloor } from '../src/world/floors.js';
import { NEWCOMERS } from '../src/world/newcomers.js';
import { footOf } from '../src/world/furnishings.js';

const [WALK, REACTION, FRAME] = [6.25, 0.6, 1 / 60];
const HELL = 0.7;
const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];
const [AHEAD, BEHIND] = [0.9, 0.55]; // how close to the end walls of a hall the game lets a player stand (hotelLayout.js)

/** The halls of some runs as the game builds them, each at the origin: those the Runner suits, with furniture, and with the grid of where a player can stand. */
function hallsOf(floor, seeds) {
  const halls = [];
  for (let n = 1; n <= seeds; n++) {
    const seed = seedForFloor(n * 97, floor);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      if (!ORDINARY.includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed);
      if (!runnerFits(plan)) continue;
      if (plan.kit && !belowThings(plan.kit)) plan.kit = 'vault'; // a depth may be planned before its furniture is; here only the shape of the hall counts
      const hall = planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] });
      const { width, length, variation } = plan;
      const colliders = [...hall.colliders, ...hall.wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...hall.dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 })), ...hall.furniture.map(footOf)];
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, 0.4);
      const spots = spotsOf(grid, { x: entranceX, z: -1.2 }).filter(({ z }) => z <= -BEHIND && z >= -length + AHEAD);
      halls.push({ name: `${variation} ${roomType} ${roomNum}, seed ${seed}`, seed, roomNum, roomType, variation, width, length, originZ: 0, endZ: -length, entranceX, exitX, colliders, wardrobes: hall.wardrobes, grid, spots });
    }
  }
  return halls;
}
const cache = new Map();
const halls = (floor) => { if (!cache.has(floor)) cache.set(floor, hallsOf(floor, 3)); return cache.get(floor); };
const everyHall = () => [1, 2].flatMap((floor) => halls(floor));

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
/** Only some of them, spread over the hall. */
const some = (spots, step) => spots.filter((_, i) => i % step === 0);
/** The nearest places that fit, tried by the straight distance first. */
const nearestSpots = (spots, from, fits, count = 8) => spots.filter(fits).sort((a, b) => Math.hypot(a.x - from.x, a.z - from.z) - Math.hypot(b.x - from.x, b.z - from.z)).slice(0, count);
/** Both feet on the floor beside it or before a door, with a hand's breadth to spare. */
const offIt = (carpet, { x, z }) => Math.abs(x) >= STAIR_RUNNER.off + 0.1 || z - carpet.far < -STAIR_RUNNER.foot - 0.1 || z - carpet.far > carpet.length + STAIR_RUNNER.foot + 0.1;
/** Places on the carpet that the roll can reach before it rests. */
const onItsWay = (carpet, spot) => onRunner(carpet, spot) && spot.z - carpet.far <= carpet.last + STAIR_RUNNER.tuck;

/** A hall's Runner, stirring from now on. */
const stirring = (hall, factor = 1) => { const state = createRunner({ ...hall, factor }); springRunner(state); return state; };

/** Somebody stands at a place when the tassels begin to stir, and steps off by the shortest way, or does nothing. Returns how often it took them. */
function onTheRunner(hall, from, { factor = 1, way = null, hiding = false } = {}) {
  const state = stirring(hall, factor);
  const me = { ...from, hiding };
  const path = way ? [...way.path] : null;
  let taken = 0;
  for (let time = 0; state.mode !== 'rests' && time < 20; time += FRAME) {
    if (path && time >= REACTION) walkPath(me, path, WALK * FRAME);
    stepRunner(state, FRAME);
    if (runnerCatches(state, me)) taken += 1;
  }
  assert.equal(state.mode, 'rests', `it has not come to rest in ${hall.name}`);
  return taken;
}

// ---------------------------------------------------------------- where it lies
test('Runner: it lies in ordinary halls of the hotel with a free middle, from Door 10 on, at least five doors apart, the same for everybody, never below', (t) => {
  const perRun = [];
  for (const floor of [1, 2, 3]) {
    for (let n = 1; n <= 60; n++) {
      const seed = seedForFloor(n * 131, floor);
      const rooms = [...runnerRooms(seed)];
      assert.deepEqual(rooms, [...runnerRooms(seed)], 'the seed alone says where');
      if (floor !== 1) { assert.equal(rooms.length, 0, floor === 2 ? 'Clatter\'s rails run down the middle of the Cellars' : 'the Livery is enough on the Back Stairs'); continue; }
      perRun.push(rooms.length);
      rooms.forEach((room, i) => {
        const plan = createRoomPlan(room, seed);
        assert.ok(ORDINARY.includes(plan.roomType) && plan.variation !== 'salon', `${plan.roomType} ${plan.variation} behind Door ${room}`);
        assert.ok(room >= NEWCOMERS.runner.doors[0] && room <= NEWCOMERS.runner.doors[1] && room < FLOORS[floor].rooms, `Door ${room}`);
        if (i) assert.ok(room - rooms[i - 1] >= NEWCOMERS.runner.apart, `${rooms[i - 1]} and ${room}`);
      });
    }
  }
  const mean = perRun.reduce((sum, count) => sum + count, 0) / perRun.length;
  assert.ok(mean > 1.5 && mean < 3, `${mean.toFixed(1)} halls a run`);
  assert.equal(STAIR_RUNNER.from, NEWCOMERS.runner.doors[0]);
  t.diagnostic(`${FLOORS[1].name}: ${mean.toFixed(1)} halls a run, from ${Math.min(...perRun)} to ${Math.max(...perRun)}`);
  for (const kind of ['library', 'dining', 'longhall', 'seek', 'courtyard', 'lostproperty', 'railway', 'lake', 'kitchen', 'bedrooms', 'finale', 'reception']) assert.equal(runnerFits({ roomType: kind, variation: 'straight' }), false, kind);
  assert.equal(runnerFits({ roomType: 'standard', variation: 'salon' }), false, 'a billiard table stands in the middle of a sitting room');
  assert.ok(['corridor', 'narrow', 'arches', 'screens', 'columns', 'alcove', 'gallery', 'service', 'drift'].every((variation) => runnerFits({ roomType: 'locked', variation })));
});

test('Runner: the carpet lies clear down the middle of every hall it suits, the roll passes everything, and there is bare floor before both doors', () => {
  let looked = 0;
  for (const hall of everyHall()) {
    const carpet = runnerStrip(hall);
    assert.ok(lineClear(hall.colliders, { x: 0, z: carpet.far }, { x: 0, z: carpet.near }, STAIR_RUNNER.wide), `something stands in the way of the roll in ${hall.name}`);
    assert.ok(carpet.last > STAIR_RUNNER.behind, `no room to unroll in ${hall.name}`);
    // Before the far door and inside the near one there is floor to stand on that the carpet does not cover.
    assert.ok(hall.spots.some((spot) => spot.z - carpet.far < -STAIR_RUNNER.foot - 0.1 && Math.abs(spot.x - (hall.roomType === 'dupe' ? 0 : hall.exitX)) < 1), `no bare floor before the far door of ${hall.name}`);
    assert.ok(hall.spots.some((spot) => spot.z - carpet.far > carpet.length + STAIR_RUNNER.foot + 0.1 && Math.abs(spot.x - hall.entranceX) < 1), `no bare floor inside the door of ${hall.name}`);
    looked++;
  }
  assert.ok(looked > 350, `${looked}`);
  assert.ok(STAIR_RUNNER.ends - STAIR_RUNNER.foot - AHEAD >= 0.4, 'a player fits between the carpet and the far door');
});

// ---------------------------------------------------------------- fair
test('Runner: whoever steps off when the tassels stir is never taken, from anywhere on its way, at a walk, on Normal and on Hell', (t) => {
  let looked = 0;
  let tightest = Infinity;
  for (const hall of everyHall()) {
    const carpet = runnerStrip(hall);
    for (const from of some(hall.spots.filter((spot) => onItsWay(carpet, spot)), 19)) {
      const way = shortest(hall.grid, from, nearestSpots(hall.spots, from, (spot) => offIt(carpet, spot)));
      assert.ok(way, `nowhere to step off from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}`);
      tightest = Math.min(tightest, runnerWarning(HELL) - REACTION - way.long / WALK);
      for (const factor of [1, HELL]) assert.equal(onTheRunner(hall, from, { factor, way }), 0, `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}), factor ${factor}, in ${hall.name}`);
      looked++;
    }
  }
  assert.ok(looked > 1500, `${looked}`);
  assert.ok(tightest > 0.3, `${tightest.toFixed(2)} s to spare at the worst place on Hell`);
  t.diagnostic(`${looked} places in ${everyHall().length} halls of the Hotel and the Cellars; at the worst one ${tightest.toFixed(2)} s to spare on Hell`);
});

test('Runner: whoever stays on its way is taken once; beside it, before a door, past where it rests or in a wardrobe nobody is', () => {
  for (const hall of [...halls(1).slice(0, 50), ...halls(2).slice(0, 30)]) {
    const carpet = runnerStrip(hall);
    for (const along of [-0.2, 0.4, 3, carpet.length / 2, carpet.last + STAIR_RUNNER.tuck - 0.05]) for (const x of [0, -0.7, 1.15]) {
      const at = { x, z: carpet.far + along };
      assert.equal(onTheRunner(hall, at), 1, `standing at ${x}, ${along.toFixed(1)} m from the far end of ${hall.name}`);
      assert.equal(onTheRunner(hall, at, { hiding: true }), 0, 'a wardrobe is safe');
    }
    for (const at of [{ x: 1.25, z: carpet.far + 3 }, { x: -1.3, z: carpet.far + 0.2 }, { x: 0, z: carpet.far - 0.3 }, { x: 0, z: carpet.far + carpet.last + STAIR_RUNNER.tuck + 0.05 }, { x: 0, z: carpet.near + 0.3 }]) {
      assert.equal(onTheRunner(hall, at), 0, `(${at.x}, ${(at.z - carpet.far).toFixed(1)}) in ${hall.name}`);
    }
  }
});

test('Runner: it wakes only for somebody on it near its far end, not while something else is about, and only in the game that leads', () => {
  const hall = { originZ: 0, endZ: -22 };
  const carpet = runnerStrip(hall);
  const wakes = (guests, more = {}) => { const state = createRunner(hall); return stepRunner(state, FRAME, { guests, ...more }).includes('stirs') && state.mode === 'stirs'; };
  assert.equal(wakes([{ x: 0, z: carpet.far + 5.5 }]), true);
  assert.equal(wakes([{ x: 1.1, z: carpet.far + 0.1 }]), true, 'one foot on its edge');
  assert.equal(wakes([{ x: 0, z: carpet.far + 6.5 }]), false, 'still too near the door you came in by');
  assert.equal(wakes([{ x: 1.3, z: carpet.far + 2 }]), false, 'beside it');
  assert.equal(wakes([{ x: 0, z: carpet.far - 0.4 }]), false, 'before the far door');
  assert.equal(wakes([{ x: 0, z: carpet.far + 2, hiding: true }]), false);
  assert.equal(wakes([{ x: NaN, z: carpet.far + 2 }, null]), false);
  assert.equal(wakes([{ x: 0, z: carpet.far + 2 }], { danger: true }), false, 'not while something else is about');
  assert.equal(wakes([]), false, 'whoever does not lead hears it from the leader');
  // Whoever walks the whole hall beside it never wakes it.
  const state = createRunner(hall);
  for (let z = -1; z > -21.5; z -= 0.1) stepRunner(state, FRAME, { guests: [{ x: -1.4, z }] });
  assert.equal(state.mode, 'lies');
});

test('Runner: the warning on every difficulty, and however long a picture takes, it takes whoever stays at the same moment', () => {
  assert.deepEqual([1.25, 1, 0.9, 0.8, 0.7, 0.7 * 0.67].map((factor) => Math.round(runnerWarning(factor) * 100) / 100), [2.5, 2, 1.8, 1.6, 1.4, 1.4]);
  for (const odd of [undefined, NaN, 'much', 0]) assert.equal(runnerWarning(odd), STAIR_RUNNER.warning, 'no number is an ordinary warning');
  const hall = { originZ: 0, endZ: -24 };
  const carpet = runnerStrip(hall);
  const along = 5;
  const due = STAIR_RUNNER.warning + STAIR_RUNNER.curls + (along - STAIR_RUNNER.tuck - STAIR_RUNNER.creep * STAIR_RUNNER.curls) / STAIR_RUNNER.chase;
  for (const fps of [4, 15, 60, 144]) {
    const state = stirring(hall);
    const me = { x: 0, z: carpet.far + along };
    const events = [];
    let takenAt = null;
    for (let i = 1; state.mode !== 'rests'; i++) { events.push(...stepRunner(state, 1 / fps)); if (runnerCatches(state, me)) { assert.equal(takenAt, null, 'once'); takenAt = i / fps; } }
    assert.deepEqual(events, ['rolls', 'rests'], `${fps} pictures a second`);
    assert.ok(takenAt !== null && takenAt >= due - 1e-6 && takenAt <= due + 1 / fps + 1e-6, `${takenAt} instead of ${due.toFixed(2)} at ${fps} pictures a second`);
  }
});

test('Runner: a slow half turn, then it runs a little slower than a walk, and rests with its tongue out before the door you came in by', () => {
  assert.ok(Math.abs(2 * Math.PI * STAIR_RUNNER.radius - STAIR_RUNNER.turn) < 0.001, 'one turn of the roll');
  assert.ok(Math.abs(STAIR_RUNNER.creep - STAIR_RUNNER.turn / STAIR_RUNNER.clips.creep) < 1e-9 && Math.abs(STAIR_RUNNER.chase - (2 * STAIR_RUNNER.turn) / STAIR_RUNNER.clips.chase) < 1e-9, 'the clips keep pace with the floor');
  assert.ok(STAIR_RUNNER.chase < WALK, 'whoever walks away along it is not caught up either');
  const state = stirring({ originZ: 0, endZ: -22 });
  assert.equal(runnerDanger(state), true, 'from the first stir it is a danger');
  const seen = [];
  for (let i = 0; i < 60 * 12; i++) { stepRunner(state, FRAME); const { clip, speed } = runnerAt(state); if (seen.at(-1)?.clip !== clip) seen.push({ clip, speed, at: Math.round(state.time * 10) / 10 }); }
  assert.deepEqual([runnerDanger(state), runnerHolds(state), runnerDanger(createRunner({ originZ: 0, endZ: -22 }))], [false, false, false], 'resting with nobody inside, or lying flat, it asks nothing');
  assert.deepEqual(seen.map(({ clip }) => clip), [null, 'creep', 'chase', null]);
  assert.deepEqual(seen.slice(1, 3).map(({ speed, at }) => [speed, at]), [[STAIR_RUNNER.creep, STAIR_RUNNER.warning], [STAIR_RUNNER.chase, STAIR_RUNNER.warning + STAIR_RUNNER.curls]]);
  assert.equal(state.mode, 'rests');
  assert.ok(Math.abs(runnerAt(state).z - (state.near - STAIR_RUNNER.tongue)) < 1e-9, 'its tongue reaches the near end of the carpet');
  assert.ok(Math.abs(restsAt(state) - seen[3].at) < 0.1);
  assert.ok(roomBehind(state) >= STAIR_RUNNER.behind, 'room to unroll');
  assert.ok(rolledAt(state, 0) === 0 && rolledAt(state, STAIR_RUNNER.warning) === 0 && rolledAt(state, 1e6) === state.last);
});

// ---------------------------------------------------------------- inside
test('Runner: inside, you are carried while it rolls; once it lies still it squeezes once a second, eight rocks free you, and after six seconds it lets go', () => {
  const inside = createCaptive();
  assert.deepEqual(stepCaptive(inside, 3, false), [], 'carried, not squeezed');
  assert.equal(rockCaptive(inside, -1, false), null, 'no grip while it rolls');
  assert.deepEqual(stepCaptive(inside, 0.99, true), []);
  assert.deepEqual(stepCaptive(inside, 0.02, true), ['squeezes']);
  assert.equal(rockCaptive(inside, -1, true), 'rocks');
  assert.equal(rockCaptive(inside, -1, true), null, 'the same way twice is no rock');
  assert.equal(rockCaptive(inside, 0, true), null);
  for (let i = 2; i < STAIR_RUNNER.rocks; i++) assert.equal(rockCaptive(inside, i % 2 ? -1 : 1, true), 'rocks');
  assert.equal(rockCaptive(inside, STAIR_RUNNER.rocks % 2 ? -1 : 1, true), 'out');
  assert.deepEqual([inside.mode, inside.why], ['out', 'rocked']);
  assert.deepEqual(stepCaptive(inside, 1, true), [], 'out is out');
  for (const dt of [1 / 60, 0.25, 1, 2.5, 7]) {
    const stays = createCaptive();
    const events = [];
    for (let time = 0; stays.mode === 'inside' && time < 30; time += dt) events.push(...stepCaptive(stays, dt, true));
    assert.deepEqual(events, [...Array(STAIR_RUNNER.holds - 1).fill('squeezes'), 'out'], `steps of ${dt} s`);
    assert.equal(stays.why, 'let go');
  }
  const friend = createCaptive();
  assert.equal(unrollCaptive(friend), 'out');
  assert.deepEqual([friend.why, unrollCaptive(friend)], ['unrolled', null]);
});

test('Runner: nobody pays more than its bite and five squeezes, and nothing pulses faster than once a second', () => {
  assert.ok(STAIR_RUNNER.bite + STAIR_RUNNER.squeeze * (STAIR_RUNNER.holds - 1) <= 40);
  const inside = createCaptive();
  let last = -Infinity;
  for (let time = 0; inside.mode === 'inside'; time += FRAME) {
    if (stepCaptive(inside, FRAME, true).includes('squeezes')) { assert.ok(time - last >= 1 - 2 * FRAME, `${(time - last).toFixed(2)} s apart`); last = time; }
  }
  assert.equal(inside.squeezes, STAIR_RUNNER.holds - 1);
});

test('Runner: a friend who keeps still beside the resting roll for 1.2 s unrolls it, and everybody inside is out', () => {
  const going = { distance: 1.8, resting: true, someoneInside: true };
  const help = {};
  const steps = [];
  for (let time = 0; time < 2; time += 0.1) { steps.push(stepUnroll(help, 0.1, going)); if (steps.at(-1) === 'done') break; }
  assert.equal(steps.at(-1), 'done');
  assert.ok(Math.abs(help.time - STAIR_RUNNER.unrolls) < 0.11);
  for (const [why, now] of [['moves', { moving: true }], ['too far', { distance: 3.2 }], ['still rolling', { resting: false }], ['nobody inside', { someoneInside: false }]]) assert.equal(stepUnroll({}, 0.1, { ...going, ...now }), 'stopped', why);
  const state = stirring({ originZ: 0, endZ: -20 });
  stepRunner(state, 2.5);
  assert.ok(holdGuest(state, 'ann') && holdGuest(state, 'bob') && !holdGuest(state, 'bob') && !holdGuest(state, 42));
  assert.equal(unrollRunner(state), null, 'not while it rolls');
  while (state.mode !== 'rests') stepRunner(state, FRAME);
  assert.equal(freeGuest(state, 'bob'), null, 'Ann is still inside');
  assert.equal(freeGuest(state, 'nobody'), null);
  assert.equal(unrollRunner(state), 'unrolls');
  assert.deepEqual([state.mode, state.held], ['flat', []]);
  assert.equal(unrollRunner(state), null);
  const alone = stirring({ originZ: 0, endZ: -20 });
  stepRunner(alone, 3);
  holdGuest(alone, 'cy');
  while (alone.mode !== 'rests') stepRunner(alone, FRAME);
  assert.equal(freeGuest(alone, 'cy'), 'unrolls', 'the last one out: it lets go and lies flat');
  const empty = stirring({ originZ: 0, endZ: -20 });
  while (empty.mode !== 'rests') stepRunner(empty, FRAME);
  assert.equal(empty.mode, 'rests', 'with nobody inside it stays rolled up');
  const sign = stirring({ originZ: 0, endZ: -20 });
  stepRunner(sign, 2.2);
  assert.equal(unrollRunner(sign, true), 'unrolls', 'a Do Not Disturb sign sends it away wherever it is');
  assert.ok(roomBehind(sign) < STAIR_RUNNER.behind, 'there, close to the far wall, it only lies down');
});

test('Runner: in every hall there is room to come out beside the roll where it rests, on the floor you can walk to', () => {
  for (const hall of everyHall()) {
    const state = stirring(hall);
    stepRunner(state, restsAt(state) + 0.1);
    assert.equal(state.mode, 'rests');
    const roll = runnerAt(state);
    for (const side of [-1, 1]) {
      const out = freedAt(state, hall, side);
      assert.ok(Math.hypot(out.x, out.z - roll.z) < 3.4, `${out.x}, ${out.z} in ${hall.name}`);
      assert.ok(!hall.colliders.some((box) => out.x > box.minX - 0.44 && out.x < box.maxX + 0.44 && out.z > box.minZ - 0.44 && out.z < box.maxZ + 0.44), `in something in ${hall.name}`);
      assert.ok(Math.abs(out.x) >= STAIR_RUNNER.off, 'off the carpet');
      const end = findPath(hall.grid, { x: hall.entranceX, z: -1.2 }, out).at(-1);
      assert.ok(end && Math.hypot(end.x - out.x, end.z - out.z) < 0.5, `cannot be walked to in ${hall.name}`);
    }
  }
});

// ---------------------------------------------------------------- the party
test('Runner: a party sees the same roll; whoever hears of it late gets a whole warning; nonsense changes nothing; it never comes back', () => {
  const hall = { originZ: 0, endZ: -24 };
  const [leader, other] = [createRunner(hall), createRunner(hall)];
  stepRunner(leader, FRAME, { guests: [{ x: 0.3, z: leader.far + 4 }] });
  assert.equal(leader.mode, 'stirs');
  assert.ok(mergeRunner(other, runnerState(leader), true));
  assert.deepEqual(stepRunner(other, FRAME), ['stirs']);
  stepRunner(leader, FRAME);
  for (let i = 0; i < 300; i++) { stepRunner(leader, FRAME); stepRunner(other, FRAME); assert.equal(runnerAt(other).z, runnerAt(leader).z, 'the same time shows the same roll'); }
  assert.ok(mergeRunner(other, { ...runnerState(leader), mode: 'lies' }, true));
  assert.equal(other.mode, leader.mode, 'it never goes back');
  // Somebody who comes in while it rolls sees it where it is, but it does not take them before they have known of it for a whole warning.
  const late = createRunner(hall);
  const rolling = stirring(hall);
  stepRunner(rolling, 3.1);
  assert.ok(mergeRunner(late, runnerState(rolling), true));
  assert.deepEqual(stepRunner(late, FRAME), ['stirs', 'rolls']);
  const me = { x: 0, z: late.far + rolledAt(late, late.time) + 0.6 };
  for (let time = 0; late.mode === 'rolls' && late.known < late.warning - FRAME; time += FRAME) { stepRunner(late, FRAME); assert.equal(runnerCatches(late, me), false, `taken ${time.toFixed(2)} s after coming in`); }
  // Whoever only turns up when it is over is told nothing, and sees it lying still.
  const after = createRunner(hall);
  const over = stirring(hall);
  stepRunner(over, 30);
  assert.ok(mergeRunner(after, runnerState(over), true));
  assert.deepEqual([stepRunner(after, FRAME), after.mode], [[], 'rests']);
  // A word that is not the leader's does not move it.
  const quiet = createRunner(hall);
  assert.ok(mergeRunner(quiet, runnerState(leader)));
  assert.equal(quiet.mode, 'lies');
  const before = JSON.stringify(leader);
  for (const bad of [null, 5, 'rolls', {}, { mode: 'flying', time: 1 }, { mode: 'rolls', time: -1 }, { mode: 'rolls', time: NaN }, { mode: 'rolls', time: '3' }, { mode: 'rolls', time: 1e6 }, { mode: 'rolls', time: 1, held: 'all' }]) {
    assert.equal(mergeRunner(leader, bad, true), false, JSON.stringify(bad));
    assert.equal(readRunner(bad), null);
  }
  assert.equal(JSON.stringify(leader), before);
  assert.deepEqual(readRunner({ mode: 'rests', time: 9, held: ['ann', 42, '', 'ann', 'x'.repeat(41)] }).held, ['ann']);
  const done = createRunner(hall);
  springRunner(done); stepRunner(done, 30); holdGuest(done, 'ann'); freeGuest(done, 'ann');
  for (const mode of ['lies', 'stirs', 'rolls', 'rests']) { mergeRunner(done, { mode, time: 0 }, true); assert.equal(done.mode, 'flat', `a ${mode} afterwards`); }
});

test('Runner: in a party everybody is warned in full however late the word comes, whoever steps off is never taken, and whoever stays is taken once', () => {
  const hall = { originZ: 0, endZ: -22 };
  for (let k = 0; k < 24; k++) {
    const delay = 0.02 + (k % 8) * 0.07;
    for (const heeds of [true, false]) {
      const [leader, other] = [createRunner({ ...hall, factor: HELL }), createRunner({ ...hall, factor: HELL })];
      const waker = { x: 0, z: leader.far + 4.5 };
      const me = { x: k % 2 ? 0.6 : -0.2, z: other.far + 0.2 }; // in front of the far door, on the carpet
      const mail = [];
      let [react, taken] = [Infinity, 0];
      for (let time = 0; time < 12; time += FRAME) {
        if (stepRunner(leader, FRAME, { guests: [waker] }).includes('stirs')) mail.push({ at: time + delay, state: JSON.parse(JSON.stringify(runnerState(leader))) });
        while (mail[0]?.at <= time) assert.ok(mergeRunner(other, mail.shift().state, true));
        if (stepRunner(other, FRAME * (k % 3 ? 1 : 0.97)).includes('stirs')) react = time + REACTION;
        if (heeds && time >= react) walkPath(me, [{ x: me.x < 0 ? -1.4 : 1.4, z: me.z }], WALK * FRAME);
        if (runnerCatches(other, me)) taken += 1;
      }
      assert.equal(taken, heeds ? 0 : 1, `word ${delay.toFixed(2)} s late, ${heeds ? 'stepping off' : 'standing'}`);
      assert.equal(other.mode, 'rests');
      assert.equal(runnerAt(other).z, runnerAt(leader).z, 'at rest in the same place');
    }
  }
});

test('Runner: what players read is plain and complete', () => {
  for (const [key, words] of Object.entries(RUNNER_WORDS)) {
    const text = typeof words === 'function' ? words(key === 'rock' ? 3 : 'Ann') : words;
    assert.ok(typeof text === 'string' && text.length > 5 && text.length < 140 && !/undefined|NaN/.test(text), key);
  }
  assert.equal(RUNNER_WORDS.rock(1), 'Once more!');
});
