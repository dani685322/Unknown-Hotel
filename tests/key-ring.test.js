import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { RING, RING_WORDS, boltProblem, createRing, isAwake, isShut, knock, measureHall, mergeRing, readRing, ringAt, ringPose, ringSpeed, ringState, stepRing, throwBolt, timetable, wakeRing } from '../src/entities/keyRing.js';
import { CHASE_STAMINA, distanceAlong, placeAlong } from '../src/entities/chase.js';
import { createWalkGrid, findPath, lineClear, walkPath } from '../src/entities/pathing.js';

const layout = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/seek-layout.json', import.meta.url), 'utf8'));
const hall = measureHall(layout);
const { total } = hall.route;
const { width, length } = layout.size;
const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: layout.colliders }, 0.4);
const EXIT = { x: 0, z: -length + 1.5 };
/** Where you stand to take the master key off the board. */
const BOARD = { x: hall.board.x + Math.sin(hall.board.rotY) * 1.06, z: hall.board.z + Math.cos(hall.board.rotY) * 1.06 };
const ENTRANCE = { x: 0, z: -1.5 };
const LAST_STEPS = 1.5; // the way ends this far before the wall in which the last door is

/**
 * Somebody on foot, on the shortest way there is through the furniture. They walk 6.25 m/s, sprint 8.8 while they have breath,
 * need `react` seconds before they do anything, and stop as long at every door they bolt.
 */
function guest({ id = 'me', from = BOARD, bolts = [], sprints = true, react = 0.6, breath = 100, stands = false, waitsFor = null }) {
  const at = { ...from };
  return { id, at, bolts: [...bolts], steps: LAST_STEPS, sprints, react, breath, stands, waitsFor, wait: react, delay: 0, spent: false, path: findPath(grid, from, EXIT), along: distanceAlong(hall.route, from), out: false, through: false, refused: [] };
}
function move(one, dt, ring, all) {
  if (one.out || one.through) return;
  const rests = (rate) => { one.delay -= dt; if (one.delay <= 0) one.breath = Math.min(100, one.breath + rate * dt); if (one.breath >= 30) one.spent = false; };
  if (one.stands) return;
  if (one.wait > 0) { one.wait -= dt; rests(24); return; }
  const next = one.bolts[0];
  if (next !== undefined && one.along >= hall.doors[next].along + 0.8) {
    if (one.ready !== next) { one.ready = next; one.wait = one.react; return; } // turns round and reaches for the bolt
    const problem = boltProblem(hall, ring, next, one, all);
    if (problem === 'friend') { one.refused.push(problem); return; } // waits for them
    if (!problem) throwBolt(hall, ring, next, one, all); else one.refused.push(problem);
    one.bolts.shift();
  }
  const sprinting = one.sprints && !one.spent && one.breath > 0;
  if (sprinting) { one.breath -= 20 * CHASE_STAMINA * dt; one.delay = 0.8; if (one.breath <= 0) one.spent = true; } else rests(13);
  const metres = (sprinting ? 8.8 : one.spent ? 5 : 6.25) * dt;
  if (walkPath(one.at, one.path, metres)) one.steps -= metres;
  one.through = one.steps <= 0;
  one.along = distanceAlong(hall.route, one.at, one.along);
}
/** Plays a whole chase. Returns who got away, who was caught where, and how close it came. */
function chase(guests, { fps = 60, seconds = 60 } = {}) {
  const ring = createRing();
  wakeRing(ring);
  const events = []; const caught = {}; let closest = Infinity;
  for (let i = 0; i < seconds * fps && isAwake(ring); i++) {
    for (const one of guests) move(one, 1 / fps, ring, guests);
    for (const event of stepRing(hall, ring, 1 / fps, guests)) {
      events.push({ ...event, time: ring.time });
      if (event.type === 'catches') { const one = guests.find(({ id }) => id === event.id); one.out = true; caught[one.id] = Math.round(one.along); }
    }
    const now = ringAt(hall, ring);
    if (now.mode === 'rolls') for (const one of guests) if (!one.out && !one.through) closest = Math.min(closest, one.along - now.along);
  }
  return { ring, events, caught, closest, away: guests.filter(({ through }) => through).map(({ id }) => id) };
}
const alone = (how, options) => { const run = chase([guest(how)], options); return { ...run, away: run.away.length === 1 }; };

test('the hall: the board is in reach before the first bend, and three doors stand on the way, well apart', () => {
  assert.ok(lineClear(layout.colliders, BOARD, { x: BOARD.x + 0.01, z: BOARD.z }, 0.4), 'there is room to stand at the board');
  const board = distanceAlong(hall.route, BOARD);
  assert.ok(board > 6 && board < 10.5, `${board.toFixed(1)} m into the hall`);
  assert.equal(hall.doors.length, 3);
  hall.doors.forEach((door, i) => {
    const on = placeAlong(hall.route, door.along);
    assert.ok(Math.hypot(on.x - door.x, on.z - door.z) < 1, `door ${i} stands on the way`);
    assert.ok(door.along > (hall.doors[i - 1]?.along ?? board) + 8);
    assert.equal(door.hold, RING.holds[i]);
  });
  assert.deepEqual(measureHall({ route: layout.route, crossdoors: [...hall.doors].reverse() }).doors.map(({ along }) => along), hall.doors.map(({ along }) => along), 'the room may list its own doors, in any order');
});

test('a shut door closes the hall from wall to wall, and an open one lets you through', () => {
  const getsOut = (more) => {
    const end = findPath(createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: [...layout.colliders, ...more] }, 0.4), ENTRANCE, EXIT).at(-1);
    return Math.hypot(end.x - EXIT.x, end.z - EXIT.z) < 3;
  };
  assert.ok(getsOut([]), 'with every door open there is a way');
  assert.equal(layout.crossdoors.length, 3);
  for (const door of layout.crossdoors) assert.ok(!getsOut(door.colliders), `the shut door at ${door.x} | ${door.z} leaves no gap beside its arch`);
});

test('it is fast on the straight and slower in bends', () => {
  const speeds = Array.from({ length: Math.floor(total) }, (_, along) => ringSpeed(hall.route, along));
  assert.ok(speeds.every((speed) => speed >= RING.bend && speed <= RING.straight));
  assert.ok(speeds.filter((speed) => speed === RING.straight).length > 15 && speeds.filter((speed) => speed < RING.bend + 1).length > 15);
  assert.ok(RING.bend > 8.8, 'nobody outruns it for long');
});

test('for 3.2 seconds the keys gather, and nobody is touched, wherever they stand', () => {
  const ring = createRing();
  assert.deepEqual([ringAt(hall, ring).mode, stepRing(hall, ring, 5), ring.time], ['sleeps', [], null], 'it sleeps until the key is taken');
  assert.equal(wakeRing(ring), true);
  assert.equal(wakeRing(ring), false);
  const inFront = [{ id: 'close', along: 0.2 }, { id: 'far', along: 40 }];
  let time = 0; let keys = 0;
  while (time < RING.gathers - 0.02) {
    assert.deepEqual(stepRing(hall, ring, 1 / 60, inFront), []);
    assert.ok(ringPose(hall, ring).keys >= keys);
    keys = ringPose(hall, ring).keys;
    time += 1 / 60;
  }
  assert.ok(keys >= RING.keys - 1);
  const next = [...stepRing(hall, ring, 0.05, inFront), ...stepRing(hall, ring, 0.05, inFront)];
  assert.deepEqual(next, [{ type: 'rolls' }, { type: 'catches', id: 'close' }]);
});

test('it runs into the wall at every bend and lies there three seconds', () => {
  assert.equal(hall.walls.length, 6);
  const ring = createRing(); wakeRing(ring);
  const crashes = timetable(hall, ring).filter(({ type }) => type === 'crashes');
  assert.deepEqual(crashes.map(({ wall }) => wall), [0, 1, 2, 3, 4, 5]);
  for (const { at, wall } of crashes) {
    const lies = ringAt(hall, ring, at + 1.5);
    assert.deepEqual([lies.mode, lies.wall, lies.along], ['dazed', wall, hall.walls[wall].along]);
    assert.equal(ringAt(hall, ring, at + RING.dazed + 0.05).mode, 'rolls', 'and then rolls on');
    assert.equal(ringAt(hall, ring, at + RING.dazed - 0.01).mode, 'dazed');
  }
  ring.time = crashes[2].at + 1;
  const pose = ringPose(hall, ring);
  const on = placeAlong(hall.route, hall.walls[2].along);
  assert.ok(Math.hypot(pose.x - hall.walls[2].into.x, pose.z - hall.walls[2].into.z) < 0.01, 'it lies against the wall');
  assert.ok(Math.hypot(pose.x - on.x, pose.z - on.z) > 0.5, 'away from its way');
});

test('its pauses make running enough, and walking too; standing still is still no good', () => {
  for (const how of [{ react: 0 }, { react: 0.6 }, { sprints: false }, { react: 0.9, sprints: false }]) {
    const run = alone(how);
    assert.ok(run.away, `${JSON.stringify(how)}: caught at ${run.caught.me} m of ${total.toFixed(0)}`);
  }
  assert.equal(alone({ stands: true }).away, false);
});

test('whoever sprints and bolts any two doors gets away, and the first door is worth the most', () => {
  for (const bolts of [[0, 1], [0, 2], [1, 2], [0, 1, 2]]) for (const react of [0.3, 0.6]) {
    const run = alone({ bolts, react });
    assert.ok(run.away, `doors ${bolts}, ${react} s: caught at ${run.caught.me} m`);
    assert.ok(run.closest > (bolts[0] === 0 ? 8 : 2), `doors ${bolts}, ${react} s: ${run.closest.toFixed(1)} m`);
  }
  for (const bolts of [[0], [0, 1], [0, 2], [0, 1, 2]]) assert.ok(alone({ bolts, react: 0.9 }).away, `slow hands, doors ${bolts}`);
  assert.ok(alone({ bolts: [0, 1], breath: 40 }).away, 'two doors also save somebody who came in out of breath');
});

test('three bolted doors allow a steady walk, so nobody needs quick fingers', () => {
  const run = alone({ bolts: [0, 1, 2], sprints: false });
  assert.ok(run.away && run.closest > 2, `caught at ${run.caught.me} m, closest ${run.closest.toFixed(1)} m`);
  assert.ok(alone({ bolts: [0, 1, 2], sprints: false, react: 0.8 }).away, 'and not even quick thinking');
});

test('doing nothing does not help: not at the board, not at the entrance, not behind a bolted door', () => {
  assert.equal(alone({ stands: true }).away, false);
  assert.equal(alone({ stands: true, from: ENTRANCE }).away, false);
  for (let i = 0; i < 3; i++) {
    const ring = createRing(); wakeRing(ring);
    const me = { id: 'me', along: hall.doors[i].along + 1 };
    assert.ok(throwBolt(hall, ring, i, me));
    let caught = null; let rattles = null;
    for (let time = 0; time < 30 && caught === null; time += 1 / 60) {
      for (const { type } of stepRing(hall, ring, 1 / 60, [me])) { if (type === 'rattles') rattles = ring.time; if (type === 'catches') caught = ring.time; }
    }
    assert.ok(Math.abs(caught - rattles - RING.holds[i]) < 0.2, `door ${i} is a pause of ${RING.holds[i]} s, not a hiding place`);
  }
});

test('a bolt holds once, and only for somebody who has got past the door in time', () => {
  const ring = createRing();
  const [door] = hall.doors;
  const past = { id: 'me', along: door.along + 1 };
  assert.equal(boltProblem(hall, ring, 0, past), 'asleep', 'no shutting the doors before the key is taken');
  wakeRing(ring);
  assert.equal(boltProblem(hall, ring, 0, { id: 'me', along: door.along - 1 }), 'far');
  assert.equal(boltProblem(hall, ring, 0, { id: 'me', along: door.along + 9 }), 'far');
  assert.equal(boltProblem(hall, ring, 7, past), 'asleep');
  assert.ok(!isShut(hall, ring, 0));
  assert.ok(throwBolt(hall, ring, 0, past));
  assert.ok(isShut(hall, ring, 0));
  assert.equal(throwBolt(hall, ring, 0, past), false);
  const opens = timetable(hall, ring).find(({ type }) => type === 'opens').at;
  while (ring.time < opens + 0.1) stepRing(hall, ring, 0.05);
  assert.ok(!isShut(hall, ring, 0));
  assert.equal(boltProblem(hall, ring, 0, past), 'used');
  const open = createRing(); wakeRing(open);
  stepRing(hall, open, 12); // past the first door, two walls and all
  assert.equal(boltProblem(hall, open, 0, past), 'late');
});

test('nobody bolts a door in front of a teammate, and both get away', () => {
  // The teammate is still at the entrance when the key is taken: quick, slow, or only walking.
  for (const [how, waits] of [[{ react: 0.6 }, false], [{ react: 1.2 }, true], [{ sprints: false }, true]]) {
    const friend = guest({ id: 'friend', from: ENTRANCE, ...how });
    const me = guest({ id: 'me', bolts: [0, 1] });
    const run = chase([me, friend]);
    assert.equal(me.refused.includes('friend'), waits, 'the bolt waits for the teammate, if it has to');
    assert.deepEqual(run.away.sort(), ['friend', 'me']);
    assert.equal(run.events.filter(({ type }) => type === 'shut').length, 1);
  }
  // Down, away, or already behind the ring: then nobody has to wait.
  const ring = createRing(); wakeRing(ring);
  const [door, second] = hall.doors;
  const past = { id: 'me', along: door.along + 1 };
  const behind = { id: 'friend', along: 4 };
  assert.equal(boltProblem(hall, ring, 0, past, [past, behind]), 'friend');
  assert.equal(boltProblem(hall, ring, 0, past, [past, { ...behind, out: true }]), null);
  stepRing(hall, ring, 4.4, [past, { ...behind, out: true }]);
  assert.equal(boltProblem(hall, ring, 1, { id: 'me', along: second.along + 1 }, [behind]), null, 'the ring has passed them already');
});

test('a teammate who is shut out all the same can knock', () => {
  const ring = createRing(); wakeRing(ring);
  const [door] = hall.doors;
  throwBolt(hall, ring, 0, { id: 'me', along: door.along + 1 });
  assert.equal(knock(hall, ring, 0, { id: 'me', along: door.along + 1 }), false, 'only from the wrong side');
  assert.equal(knock(hall, ring, 0, { id: 'friend', along: door.along - 1 }), true);
  assert.ok(!isShut(hall, ring, 0));
  stepRing(hall, ring, 0.5);
  assert.ok(throwBolt(hall, ring, 0, { id: 'friend', along: door.along + 1 }), 'and then it can be bolted again');
  assert.ok(isShut(hall, ring, 0));
});

test('it stays with the slowest: whoever is through is safe, and the hall shuts only when nobody runs any more', () => {
  const lazy = guest({ id: 'lazy', stands: true });
  const run = chase([guest({ id: 'me', bolts: [0, 1] }), lazy]);
  assert.deepEqual(run.away, ['me']);
  assert.ok('lazy' in run.caught);
  assert.equal(run.events.filter(({ type }) => type === 'catches').length, 1, 'and it catches nobody twice');
  assert.equal(run.ring.shut !== null, true);
  assert.equal(ringAt(hall, run.ring).mode, 'shut');
});

test('it plays the same on slow and fast computers', () => {
  for (const fps of [10, 30, 144]) {
    assert.ok(alone({ bolts: [0, 1] }, { fps }).away, `${fps} pictures a second`);
    assert.ok(alone({}, { fps }).away, `${fps} pictures a second`);
    assert.equal(alone({ stands: true }, { fps }).away, false);
  }
  const [slow, quick] = [createRing(), createRing()];
  for (const ring of [slow, quick]) { wakeRing(ring); throwBolt(hall, ring, 0, { id: 'me', along: hall.doors[0].along + 1 }); }
  for (let i = 0; i < 90; i++) stepRing(hall, slow, 0.1);
  for (let i = 0; i < 1296; i++) stepRing(hall, quick, 9 / 1296);
  assert.ok(Math.abs(ringAt(hall, slow).along - ringAt(hall, quick).along) < 0.01);
});

test('it never leaps: on every step it moves as fast as it may, also when it sets off from a door', () => {
  const ring = createRing(); wakeRing(ring);
  throwBolt(hall, ring, 1, { id: 'me', along: hall.doors[1].along + 1 });
  let last = 0;
  for (let time = 0; time < 45; time += 1 / 60) {
    stepRing(hall, ring, 1 / 60);
    const { along } = ringAt(hall, ring);
    assert.ok(along >= last && along - last <= RING.straight / 60 + 0.01, `${last} to ${along}`);
    last = along;
  }
  assert.equal(ringAt(hall, ring).mode, 'lies');
  assert.equal(last, total);
});

test('two players who have bolted different doors agree afterwards, and a late joiner too', () => {
  const [a, b, late] = [createRing(), createRing(), createRing()];
  wakeRing(a); mergeRing(b, ringState(a));
  assert.equal(b.time, 0, 'the first word of it wakes the ring for everybody');
  throwBolt(hall, a, 0, { id: 'a', along: hall.doors[0].along + 1 });
  stepRing(hall, a, 3); stepRing(hall, b, 2.8);
  throwBolt(hall, b, 1, { id: 'b', along: hall.doors[1].along + 1 });
  const [fromA, fromB] = [ringState(a), ringState(b)].map((state) => JSON.parse(JSON.stringify(state)));
  mergeRing(b, fromA, true); mergeRing(a, fromB); mergeRing(a, fromB); mergeRing(late, ringState(a), true);
  for (const time of [4, 8, 12, 20]) {
    assert.deepEqual(ringAt(hall, a, time), ringAt(hall, b, time));
    assert.deepEqual(ringAt(hall, a, time), ringAt(hall, late, time));
  }
});

test('when the leader sets the clock on, it has rolled over that piece of the way too', () => {
  for (let more = 0.1; more <= 3; more += 0.1) {
    const ring = createRing(); wakeRing(ring);
    const people = [{ id: 'me', along: 40 }];
    const caught = [];
    const pass = (seconds) => { for (let time = 0; time < seconds; time += 0.05) caught.push(...stepRing(hall, ring, 0.05, people).filter(({ type }) => type === 'catches')); };
    pass(4.6);
    mergeRing(ring, { ...ringState(ring), time: ring.time + more }, true);
    pass(14);
    assert.equal(caught.length, 1, `set on by ${more.toFixed(1)} s`);
  }
  // Whoever comes in late, behind it, is not caught for a way it has rolled before they were there.
  const [old, late] = [createRing(), createRing()];
  wakeRing(old);
  for (let time = 0; time < 6; time += 0.1) stepRing(hall, old, 0.1);
  mergeRing(late, ringState(old), true);
  assert.deepEqual(stepRing(hall, late, 0.05, [{ id: 'late', along: 1 }]).filter(({ type }) => type === 'catches'), []);
});

test('anybody can wake it for all, but nobody except the leader can say that the chase is nearly over', () => {
  const ring = createRing();
  mergeRing(ring, { time: 590, bolts: {}, knocks: {}, shut: 590 });
  assert.ok(isAwake(ring) && ring.time <= 1 && ringAt(hall, ring).mode === 'gathers');
  const old = createRing(); wakeRing(old); old.time = 2000;
  const late = createRing();
  assert.equal(mergeRing(late, ringState(old), true), true, 'a late joiner is told, also after half an hour');
  assert.equal(ringAt(hall, late).mode, 'lies');
});

test('nonsense from the network changes nothing', () => {
  const ring = createRing(); wakeRing(ring); stepRing(hall, ring, 1);
  const before = JSON.stringify(ring);
  for (const bad of [null, 7, 'x', {}, { time: -1 }, { time: Infinity }, { time: 1e9 }, { time: '3' }]) assert.equal(mergeRing(ring, bad, true), false);
  mergeRing(ring, { time: 1, bolts: { 0: 'now', 1: -3, 2: 500, 9: 1, __proto__: { 1: 1 } }, knocks: 5, shut: 99 }, true);
  assert.equal(JSON.stringify(ring), before);
  assert.deepEqual(readRing({ time: 4, bolts: { 0: 2, 5: 1 }, knocks: [], shut: null }), { time: 4, bolts: { 0: 2 }, knocks: {}, shut: null });
});

test('every line can be shown', () => {
  for (const [name, line] of Object.entries(RING_WORDS)) assert.ok(line.length > 3 && line.length < 110, name);
});
