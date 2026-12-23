import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import {
  CLATTER, GAZELIER, GIRANDOLE, ROSACE, aimsIn, archesOf, awayFrom, beamsHit, clatterAt, coverOf, createClatter, createGazelier, createGirandole, createRosace, framesOf, gazelierAt, gazelierBurns, gazelierSpot,
  hasRails, mergeMirrors, mirrorHits, mirrorSpots, mirrorState, mirrorStep, offTheRails, railsOf, railsThrough, readMirrors, readSeconds, rosaceWarning, stepClatter, stepGazelier, stepRosace, trainPlace, turnMirror, underCover,
} from '../src/entities/coverRules.js';
import { measureRoute, placeAlong } from '../src/entities/chase.js';
import { createWalkGrid, findPath, lineClear, walkPath } from '../src/entities/pathing.js';
import { belowThings, planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../src/world/floors.js';
import { footOf } from '../src/world/furnishings.js';

const [WALK, SPRINT, REACTION, FRAME] = [6.25, 8.8, 0.6, 1 / 60];
const HELL = 0.7;
const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];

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
      const walls = ['arches', 'screens'].includes(variation) ? hall.colliders.filter(({ minX, maxX, minZ, maxZ }) => maxX - minX > 2.5 && maxZ - minZ > 0.45 && maxZ - minZ < 0.8) : [];
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, 0.4);
      halls.push({ name: `${variation} ${roomNum}, seed ${seed}`, seed, roomNum, roomType, variation, width, length, originZ: 0, endZ: -length, entranceX, exitX, colliders, walls, wardrobes: hall.wardrobes, grid, spots: spotsOf(grid, { x: entranceX, z: -1.2 }) });
    }
  }
  return halls;
}
const cache = new Map();
const halls = (floor) => { if (!cache.has(floor)) cache.set(floor, hallsOf(floor, 3)); return cache.get(floor); };

const lengthOf = (from, path) => path.reduce((sum, point, i) => sum + Math.hypot(point.x - (path[i - 1] ?? from).x, point.z - (path[i - 1] ?? from).z), 0);
/** The shortest way to one of several places, or null. */
function shortest(grid, from, places) {
  let best = null;
  for (const place of places) {
    const path = findPath(grid, from, place);
    const end = path.at(-1);
    if (!end || Math.hypot(end.x - place.x, end.z - place.z) > (place.slack ?? 0.5)) continue;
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
const reachable = (grid, from, to) => { const end = findPath(grid, from, to).at(-1); return Boolean(end) && Math.hypot(end.x - to.x, end.z - to.z) < 0.5; };
/** The nearest places that fit, tried by the straight distance first. */
const nearestSpots = (spots, from, fits, count = 6) => spots.filter(fits).sort((a, b) => Math.hypot(a.x - from.x, a.z - from.z) - Math.hypot(b.x - from.x, b.z - from.z)).slice(0, count);

// ---------------------------------------------------------------- the Rosace
/** Somebody stands at a place when the plaster cracks, and goes for the nearest cover, or does nothing. Returns whether the ceiling came down on them. */
function underTheRosace(hall, from, { speed = WALK, factor = 1, moves = true, hiding = false } = {}) {
  const cover = coverOf(hall, hall.walls);
  const goals = [{ x: hall.entranceX, z: -0.8 }, ...framesOf(hall).slice(1).map(({ x }) => ({ x, z: hall.endZ + 1 })), ...cover.arches.map(({ x, z }) => ({ x, z })), ...hall.wardrobes.map(({ x, z }) => ({ x: x - Math.sign(x) * 1.35, z, slack: 0.8, wardrobe: true }))];
  const way = moves ? shortest(hall.grid, from, goals) : null;
  const me = { ...from, hiding };
  const state = createRosace({ startZ: hall.originZ + 1.5, endZ: hall.endZ - 4, length: hall.length, factor }); // the least favourable: it starts right behind the door
  for (let time = 0; state.mode !== 'gone'; time += FRAME) {
    if (way && time >= REACTION && walkPath(me, way.path, speed * FRAME) && way.place.wardrobe) me.hiding = true;
    if (stepRosace(state, FRAME, { z: me.z, cover: underCover(me, cover) }).includes('hits')) return true;
  }
  return false;
}

test('Rosace: whoever walks to the nearest cover is safe on Normal, and whoever sprints is safe on Hell', () => {
  let looked = 0;
  for (const floor of [1, 3]) for (const hall of halls(floor)) {
    for (const share of [0.2, 0.35, 0.5, 0.65, 0.8]) {
      const [from] = nearestSpots(hall.spots, { x: 0, z: -hall.length * share }, () => true, 1);
      assert.equal(underTheRosace(hall, from), false, `a walk from ${share} in ${hall.name}`);
      assert.equal(underTheRosace(hall, from, { speed: SPRINT, factor: HELL }), false, `a sprint from ${share} in ${hall.name}`);
      looked++;
    }
  }
  assert.ok(looked > 500, `${looked}`);
});

test('Rosace: a door frame alone is near enough from the middle of the longest hall', () => {
  const long = { roomType: 'standard', originZ: 0, endZ: -29.25, length: 29.25, width: 10.5, entranceX: 0, exitX: 0, walls: [], wardrobes: [], grid: createWalkGrid({ origin: { x: 0, z: 0 }, width: 10.5, length: 29.25, colliders: [] }, 0.4) };
  assert.equal(underTheRosace(long, { x: 0, z: -14.6 }), false);
  assert.equal(underTheRosace(long, { x: 0, z: -14.6 }, { speed: SPRINT, factor: HELL }), false);
});

test('Rosace: in the big rooms as well there is cover near enough from everywhere', () => {
  for (const name of ['dining', 'theatre', 'ballroom', 'winehall', 'cavern']) {
    const { size, colliders, wardrobes } = JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${name}-layout.json`, import.meta.url), 'utf8'));
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...size, colliders }, 0.4);
    const goals = [{ x: 0, z: -0.9 }, { x: 0, z: -size.length + 1 }, ...wardrobes.map(({ x, z, rotY }) => ({ x: x + Math.sin(rotY) * 1.35, z: z + Math.cos(rotY) * 1.35, slack: 0.9 }))];
    for (const from of some(spotsOf(grid, { x: 0, z: -1.2 }), 61)) {
      const { long } = shortest(grid, from, goals);
      const flies = Math.max(0, 1.5 - ROSACE.reach - from.z) / ROSACE.speed; // it starts behind the door and has to get here first
      for (const [speed, factor] of [[WALK, 1], [SPRINT, HELL]]) assert.ok(REACTION + long / speed <= rosaceWarning(factor, size.length) + flies, `${long.toFixed(1)} m from (${from.x.toFixed(0)}, ${from.z.toFixed(0)}) in ${name}`);
    }
  }
});

test('Rosace: whoever does nothing in the open is hit once,whoever stands in a frame, an arch or a wardrobe is not', () => {
  for (const hall of halls(1).slice(0, 60)) {
    const [middle] = nearestSpots(hall.spots, { x: 0, z: -hall.length / 2 }, (spot) => !underCover(spot, coverOf(hall, hall.walls)), 1);
    assert.equal(underTheRosace(hall, middle, { moves: false }), true, hall.name);
    assert.equal(underTheRosace(hall, middle, { moves: false, hiding: true }), false);
    for (const door of framesOf(hall)) assert.equal(underTheRosace(hall, { x: door.x, z: door.z === 0 ? -0.6 : door.z + 0.9 }, { moves: false }), false, `a frame in ${hall.name}`);
  }
  // beside the door is not in the door
  const cover = coverOf({ roomType: 'standard', originZ: 0, endZ: -20 });
  assert.equal(underCover({ x: 1.6, z: -19 }, cover), null);
  assert.equal(underCover({ x: 0, z: -17.9 }, cover), null);
  assert.equal(underCover({ x: 0.7, z: -19.1 }, cover), 'frame');
  assert.equal(underCover({ x: 0.3, z: 0.8 }, cover), 'frame', 'on the other side of the wall as well');
});

test('Rosace: both doors of the Miscount hold the ceiling, arches do, screens do not', () => {
  assert.deepEqual(framesOf({ roomType: 'dupe', originZ: 0, endZ: -20, exitX: 2.4 }).map(({ x }) => x), [0, -2.4, 2.4]);
  const arches = halls(1).filter(({ variation }) => variation === 'arches');
  const screens = halls(1).filter(({ variation }) => variation === 'screens');
  assert.ok(arches.length > 5 && screens.length > 5);
  arches.forEach((hall) => {
    const found = archesOf(hall.walls);
    assert.equal(found.length, 2, hall.name);
    found.forEach(({ x, z }) => assert.equal(underCover({ x, z }, coverOf(hall, hall.walls)), 'arch'));
  });
  screens.forEach((hall) => assert.deepEqual(archesOf(hall.walls), []));
  const rooms = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/bedrooms-layout.json', import.meta.url), 'utf8'));
  assert.equal(archesOf(rooms.colliders.filter(({ minX, maxX, minZ, maxZ }) => maxX - minX > 2.5 && maxZ - minZ > 0.45 && maxZ - minZ < 0.8)).length, 2, 'the doorways between the connecting rooms');
});

test('Rosace: more room gives more time, no difficulty takes too much of it, and a slow screen changes nothing', () => {
  assert.equal(rosaceWarning(1, 20), 3);
  assert.equal(rosaceWarning(0.47, 20), 3 * ROSACE.least);
  assert.ok(rosaceWarning(1, 38) > 3.8);
  for (const odd of [undefined, NaN, 'much']) assert.deepEqual([rosaceWarning(odd, 20), createClatter(railsOf({ originZ: 0, endZ: -20 }), { factor: odd }).hum], [3, CLATTER.hum], 'no number is an ordinary warning');
  for (const fps of [5, 15, 60, 144]) {
    const state = createRosace({ startZ: 10, endZ: -24 });
    const events = [];
    let hitAt = 0;
    for (let i = 1; state.mode !== 'gone'; i++) { const now = stepRosace(state, 1 / fps, { z: -10, cover: null }); events.push(...now); if (now.includes('hits')) hitAt = i / fps; }
    assert.deepEqual(events, ['comes', 'hits', 'gone'], `${fps} pictures a second`);
    assert.ok(Math.abs(hitAt - 3 - 18.8 / ROSACE.speed) <= 1 / fps + 1e-6);
  }
});

// ---------------------------------------------------------------- Clatter
const railway = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/railway-layout.json', import.meta.url), 'utf8'));

test('Clatter: beside the rails there is a safe place in every cellar hall, and it is reached at a walk even on Hell', () => {
  let looked = 0;
  for (const hall of halls(2).filter(hasRails)) {
    const line = railsOf(hall);
    assert.ok(lineClear(hall.colliders, line.marks[0], line.marks[1], 0.3), `something stands on the rails in ${hall.name}`);
    const { spots } = hall;
    for (let along = 1; along < line.total - 0.9; along += 2.5) {
      const from = placeAlong(line, along);
      const way = shortest(hall.grid, from, nearestSpots(spots, from, (spot) => awayFrom(line, spot) >= CLATTER.safe + 0.1));
      assert.ok(way, `nowhere to go at ${along} in ${hall.name}`);
      const me = { ...from, hiding: false };
      const state = createClatter(line, { factor: HELL });
      const events = [];
      for (let time = 0; !events.includes('gone'); time += FRAME) {
        if (time >= REACTION) walkPath(me, way.path, WALK * FRAME);
        events.push(...stepClatter(state, FRAME, me));
      }
      assert.deepEqual(events, ['hums', 'comes', 'gone'], `from ${along} in ${hall.name}`);
      looked++;
    }
  }
  assert.ok(looked > 700, `${looked}`);
});

test('Clatter: whoever stays on the track is hit once, 1.8 m beside it nobody is', () => {
  const line = railsOf({ roomType: 'standard', originZ: 0, endZ: -26 });
  for (const fps of [4, 15, 60, 144]) {
    for (const [x, hits] of [[0, 1], [1.6, 1], [1.8, 0], [-1.8, 0]]) for (const z of [-0.8, -13, -25]) {
      const state = createClatter(line);
      const events = [];
      while (!events.includes('gone')) events.push(...stepClatter(state, 1 / fps, { x, z }));
      assert.equal(events.filter((event) => event === 'hits').length, hits, `${x} m beside it at ${z}, ${fps} pictures a second`);
    }
  }
  const state = createClatter(line);
  for (let i = 0; i < 400; i++) assert.ok(!stepClatter(state, FRAME, { x: 0, z: -13, hiding: true }).includes('hits'), 'a wardrobe is safe');
  assert.ok(offTheRails({ x: 1.8, z: -4 }, line) && !offTheRails({ x: 1.6, z: -4 }, line));
});

test('Clatter: however long a picture takes, no train goes by unheard, and none jumps over anybody', () => {
  const line = measureRoute(railway.route);
  for (const dt of [0.1, 0.4, 1, 5]) {
    const state = createClatter(line, { timetable: true });
    const events = [];
    for (let time = 0; time < 140 - 1e-6; time += dt) events.push(...stepClatter(state, dt, line.marks[2]));
    for (const name of ['hums', 'comes', 'hits', 'passed']) assert.ok(events.filter((event) => event === name).length >= 9, `${name} in steps of ${dt} s`);
    assert.deepEqual(events.slice(0, 4), ['hums', 'comes', 'hits', 'passed']);
  }
});

test('Clatter: the rails do not tell which door is the right one, until it stands open', () => {
  const [left, right] = [-2.4, 2.4].map((exitX) => ({ roomType: 'dupe', originZ: 0, endZ: -20, entranceX: 0, exitX }));
  assert.deepEqual(railsOf(left), railsOf(right));
  assert.equal(railsOf(right, true).marks.at(-1).x, 2.4);
  const next = { roomType: 'standard', originZ: -20, endZ: -40, entranceX: 2.4, exitX: 0 };
  assert.deepEqual(railsThrough([right, next]).marks.map(({ x, z }) => [x, z]), [[0, 0], [2.4, -20], [0, -40]]);
  assert.equal(hasRails({ roomType: 'standard', variation: 'salon' }), false);
  assert.equal(hasRails({ roomType: 'winehall' }), false);
});

test('Old Railway: from bend to bend everybody gets through at a walk, whoever ignores the hum does not', () => {
  const line = measureRoute(railway.route);
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...railway.size, colliders: railway.colliders }, 0.4);
  const spots = spotsOf(grid, { x: 0, z: -1.6 });
  /** `heeds`: steps aside when the rails hum, and goes on when the train has passed. */
  const cross = ({ heeds, starts = 0, factor = 1, stands = false }) => {
    const state = createClatter(line, { factor, timetable: true });
    state.time = starts;
    const me = { x: 0, z: -1.6 };
    let path = null; let hits = 0; let along = 0;
    let react = heeds && clatterAt(state, starts).mode === 'runs' ? REACTION : null; // whoever comes in just then sees its lamp
    for (let time = 0; time < 90; time += FRAME) {
      const events = stepClatter(state, FRAME, { ...me, since: time });
      if (events.includes('hits')) hits += 1;
      if (heeds && events.includes('hums')) react = time + REACTION;
      if (heeds && events.includes('passed')) { path = null; react = null; }
      if (react !== null && time >= react && !path) path = shortest(grid, me, nearestSpots(spots, me, (spot) => awayFrom(line, spot) >= CLATTER.safe + 0.1 && lineClear(railway.colliders, me, spot, 0.3))).path;
      if (path) { walkPath(me, path, WALK * FRAME); continue; }
      if (stands) continue;
      const goal = placeAlong(line, along);
      if (walkPath(me, [goal], WALK * FRAME)) along += 0.3;
      if (along >= line.total) return { hits, time };
    }
    return { hits, time: 90 };
  };
  for (const factor of [1, HELL]) for (let starts = 0; starts < 14; starts += 0.7) {
    const { hits, time } = cross({ heeds: true, starts, factor });
    assert.equal(hits, 0, `starting ${starts.toFixed(1)} s into the timetable, factor ${factor}`);
    assert.ok(time < 40, `${time.toFixed(0)} s`);
    assert.ok(cross({ heeds: false, starts, factor }).hits >= 1, `walks on at ${starts.toFixed(1)}`);
  }
  assert.ok(cross({ stands: true }).hits >= 6, 'every train hits whoever stands on the track');
});

test('Old Railway: a train every fourteen seconds, with its hum before it, the same for the whole party', () => {
  const line = measureRoute(railway.route);
  const state = createClatter(line, { timetable: true });
  const at = [];
  for (let i = 0; i < 60 * 60; i++) stepClatter(state, FRAME, { x: 99, z: 0 }).forEach((event) => at.push([event, Math.round(state.time * 10) / 10]));
  const times = (name) => at.filter(([event]) => event === name).map(([, time]) => time);
  assert.ok(times('hums')[0] > 6, 'time to look round first');
  times('comes').forEach((time, i, all) => { assert.ok(Math.abs(time - times('hums')[i] - 2.5) < 0.15); if (i) assert.ok(Math.abs(time - all[i - 1] - 14) < 0.15); });
  const late = createClatter(line, { timetable: true });
  late.time = readSeconds(state.time);
  assert.deepEqual(clatterAt(late, late.time), clatterAt(state, state.time));
  const start = trainPlace(state, { gone: 0 });
  assert.ok(Math.hypot(start.x - railway.route.at(-1).x, start.z - railway.route.at(-1).z) < 1e-9, 'it comes from the far end, with its lamp toward you');
  assert.deepEqual([5, -1, NaN, '5', Infinity, null].map(readSeconds), [5, null, null, null, null, null]);
});

// ---------------------------------------------------------------- the Girandole
const HAND = 3; // metres from which a mirror can be turned: the game reaches 3.25, counted from the eyes
const mirrorHalls = () => [1, 2].flatMap((floor) => halls(floor));
const start = (hall, more = {}) => createGirandole({ ...hall, mirrors: mirrorSpots(hall, hall.colliders), ...more });

test('Girandole: the mirrors stand free in every hall, one near each end, and can be walked up to and round', () => {
  for (const hall of mirrorHalls()) {
    const mirrors = mirrorSpots(hall, hall.colliders);
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width: hall.width, length: hall.length, colliders: [...hall.colliders, ...mirrors.map(({ x, z }) => ({ minX: x - 0.45, maxX: x + 0.45, minZ: z - 0.3, maxZ: z + 0.3 }))] }, 0.4);
    const spots = spotsOf(grid, { x: hall.entranceX, z: -1.2 });
    for (const { x, z } of mirrors) {
      assert.ok(!hall.colliders.some((box) => x > box.minX - 0.6 && x < box.maxX + 0.6 && z > box.minZ - 0.5 && z < box.maxZ + 0.5), `a mirror stands in something in ${hall.name}`);
      const beside = nearestSpots(spots, { x, z }, () => true);
      assert.ok(shortest(grid, { x: hall.entranceX, z: -1.2 }, beside), `a mirror cannot be reached in ${hall.name}`);
    }
    framesOf(hall).slice(1).forEach(({ x }) => assert.ok(reachable(grid, { x: hall.entranceX, z: -1.2 }, { x, z: hall.endZ + 1 }), `a mirror bars the way in ${hall.name}`));
    assert.ok(mirrors[0].z - mirrors[1].z >= 6.5, `${(mirrors[0].z - mirrors[1].z).toFixed(1)} m apart in ${hall.name}`);
  }
});

test('Girandole: standing still costs 55 the first time it comes, wherever you stand in the open', () => {
  for (const hall of mirrorHalls().filter((_, i) => i % 5 === 0)) {
    for (const spot of some(hall.spots, 23)) {
      const state = start(hall);
      let hits = 0;
      const events = [];
      while (!events.includes('arrives')) { events.push(...mirrorStep(state, FRAME, { players: [spot], walls: hall.walls })); if (mirrorHits(state, spot)) hits += 1; }
      const [a, b] = state.mirrors;
      if (lineClear(hall.walls, a, spot) && lineClear(hall.walls, spot, b)) assert.equal(hits, 1, `(${spot.x.toFixed(1)}, ${spot.z.toFixed(1)}) in ${hall.name}`);
      else assert.ok(hits <= 1);
    }
  }
  assert.equal(GIRANDOLE.damage, 55);
});

test('Girandole: whoever steps off the candle light is not touched, at a walk and on Hell', () => {
  for (const hall of mirrorHalls().filter((_, i) => i % 7 === 0)) {
    const { spots } = hall;
    for (const from of some(hall.spots, 67)) for (const first of [0, 1]) {
      const state = Object.assign(start(hall, { factor: HELL }), { at: first });
      const me = { ...from };
      let path = null; let react = Infinity; let time = 0;
      while (state.mode !== 'gone' && time < 2.5 + 3) {
        const events = mirrorStep(state, FRAME, { players: [me], walls: hall.walls });
        assert.ok(!mirrorHits(state, me), `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}), mirror ${first}, in ${hall.name}`);
        if (events.includes('aims')) { react = time + REACTION; path = null; }
        if (events.includes('arrives')) break;
        if (time >= react && !path) path = shortest(hall.grid, me, nearestSpots(spots, me, (spot) => awayFrom(state.path, spot) >= GIRANDOLE.reach + 0.1))?.path ?? [];
        if (path) walkPath(me, path, WALK * FRAME);
        time += FRAME;
      }
    }
  }
});

test('Girandole: among screens and in narrow halls its candle light shows longer, and still before it can come out', () => {
  assert.equal(aimsIn('corridor'), GIRANDOLE.aims);
  assert.equal(aimsIn(undefined), GIRANDOLE.aims);
  for (const kind of ['screens', 'narrow']) assert.ok(aimsIn(kind) > GIRANDOLE.aims, kind);
  const hall = mirrorHalls().find(({ variation }) => variation === 'screens');
  assert.equal(start(hall).aims, aimsIn('screens'), 'the hall tells it');
  for (const factor of [HELL, HELL * 0.67]) assert.ok(createGirandole({ ...hall, mirrors: mirrorSpots(hall, hall.colliders), factor }).waits > aimsIn('screens'), 'it waits longer than it shows the way');
});

/**
 * Somebody who wants to turn both mirrors, and steps off the light whenever it shows. They go for the empty mirror if they can be there
 * before it is, and otherwise for the one it is in, to turn that behind its back.
 */
function turnBoth(hall, first) {
  const state = Object.assign(start(hall), { at: first });
  const { spots } = hall;
  const me = { x: hall.entranceX, z: -1.2 };
  let hits = 0; let time = 0; let path = []; let think = 0; let aimed = Infinity; let out = Infinity; let goal = null;
  const beside = state.mirrors.map((mirror) => nearestSpots(spots, mirror, (spot) => { const away = Math.hypot(spot.x - mirror.x, spot.z - mirror.z); return away > 1.6 && away < HAND - 0.2; }, 99));
  while (state.mode !== 'gone' && time < 40) {
    const events = mirrorStep(state, FRAME, { players: [me], walls: hall.walls });
    if (mirrorHits(state, me)) hits += 1;
    if (events.includes('aims')) aimed = time;
    if (events.includes('comes')) out = time;
    if (events.includes('arrives')) { aimed = Infinity; out = Infinity; goal = null; }
    if (time >= think) {
      think = time + 0.15;
      if (goal === null || state.turned[goal]) {
        const empty = 1 - state.at;
        const far = Math.hypot(me.x - state.mirrors[empty].x, me.z - state.mirrors[empty].z);
        goal = !state.turned[empty] && far / WALK + REACTION < state.waits - state.time ? empty : state.at;
        if (state.turned[goal]) goal = empty;
      }
      if (state.path && time >= aimed + REACTION) { // off the light by the shortest way, and then beside it to the mirror
        const safe = (spot) => awayFrom(state.path, spot) >= GIRANDOLE.reach + 0.1;
        if (!safe(me)) path = shortest(hall.grid, me, nearestSpots(spots, me, safe, 5))?.path ?? [];
        else {
          const darkWay = (spot) => { for (let share = 0; share <= 1; share += 0.05) if (!safe({ x: me.x + (spot.x - me.x) * share, z: me.z + (spot.z - me.z) * share })) return false; return lineClear(hall.colliders, me, spot, 0.38); };
          const [handy] = nearestSpots(beside[goal], me, (spot) => safe(spot) && darkWay(spot), 1);
          path = handy ? [handy] : [];
        }
      } else path = shortest(hall.grid, me, nearestSpots(beside[goal], me, () => true))?.path ?? [];
    }
    walkPath(me, path, WALK * FRAME);
    state.mirrors.forEach((mirror, i) => {
      const empty = state.at !== i || (state.mode === 'flies' && time >= out + REACTION);
      if (empty && !state.turned[i] && Math.hypot(me.x - mirror.x, me.z - mirror.z) < HAND) turnMirror(state, i);
    });
    time += FRAME;
  }
  return { state, hits, time };
}

test('Girandole: turning both mirrors ends it before its candles are out, unhurt, wherever it starts', () => {
  let candles = 0; let runs = 0;
  for (const hall of mirrorHalls().filter((_, i) => i % 5 === 0)) for (const first of [0, 1]) {
    const { state, hits, time } = turnBoth(hall, first);
    assert.equal(hits, 0, `${hits} hits from mirror ${first} in ${hall.name}`);
    assert.equal(state.why, 'turned', `from mirror ${first} in ${hall.name}`);
    assert.ok(time < 18, `${time.toFixed(1)} s in ${hall.name}`);
    candles += state.candles; runs++;
  }
  assert.ok(runs > 40 && candles / runs > 1, `${(candles / runs).toFixed(1)} candles left on average`);
});

const plain = { originZ: 0, endZ: -24, mirrors: [{ x: 1.7, z: -4 }, { x: -1.7, z: -20 }] };
const run = (state, seconds, options, fps = 60) => { const events = []; for (let i = 0; i < seconds * fps; i++) events.push(...mirrorStep(state, 1 / fps, options)); return events; };

test('Girandole: the mirror it waits in is hot; with one mirror it comes out 12 m and goes back; with none it is gone', () => {
  const state = Object.assign(createGirandole(plain), { at: 0 });
  assert.equal(turnMirror(state, 0), 'hot');
  assert.equal(turnMirror(state, 1), 'turned');
  assert.equal(turnMirror(state, 1), null);
  assert.equal(turnMirror(state, 7), null);
  let farthest = 0;
  const events = [];
  while (!events.includes('arrives')) { events.push(...mirrorStep(state, FRAME)); farthest = Math.max(farthest, state.along); }
  assert.deepEqual(events, ['aims', 'comes', 'returns', 'arrives']);
  assert.ok(farthest <= GIRANDOLE.out && farthest > GIRANDOLE.out - 0.3, `${farthest}`);
  assert.equal(state.at, 0);
  assert.equal(turnMirror(state, 0), 'hot', 'it is inside again');
  run(state, 2.6);
  assert.equal(state.mode, 'flies');
  assert.equal(turnMirror(state, 0), 'gone');
  assert.equal(state.why, 'turned');
  assert.deepEqual(run(state, 5), []);
});

test('Girandole: a mirror turned under its nose sends it back by the same way, and it touches nobody twice', () => {
  const state = Object.assign(createGirandole(plain), { at: 0 });
  const me = { x: 3, z: -12 };
  run(state, 2.5, { players: [me] });
  assert.equal(state.mode, 'flies');
  assert.equal(turnMirror(state, 1), 'turned');
  let hits = 0; const events = [];
  while (!events.includes('arrives')) { events.push(...mirrorStep(state, FRAME, { players: [me] })); if (mirrorHits(state, me)) hits += 1; }
  assert.deepEqual(events, ['returns', 'arrives']);
  assert.equal(state.at, 0);
  assert.equal(hits, 1);
});

test('Girandole: with both mirrors open it comes four times and burns out, and a wardrobe is safe all the while', () => {
  for (const fps of [10, 30, 60, 144]) {
    const state = createGirandole({ ...plain, seed: 5, roomNum: 20 });
    const me = { x: 0, z: -12, hiding: true };
    const events = [];
    let hits = 0;
    for (let i = 0; i < 30 * fps && state.mode !== 'gone'; i++) { events.push(...mirrorStep(state, 1 / fps, { players: [me] })); if (mirrorHits(state, me)) hits += 1; }
    assert.equal(events.filter((event) => event === 'comes').length, GIRANDOLE.candles, `${fps} pictures a second`);
    assert.equal(events.at(-1), 'gone');
    assert.equal(state.why, 'burnt');
    assert.equal(hits, 0);
  }
});

test('Girandole: it goes for the nearest in the hall, not for those in wardrobes, behind walls or in another room', () => {
  const at0 = () => Object.assign(createGirandole(plain), { at: 0 });
  const aimOf = (players, walls) => { const state = at0(); while (!mirrorStep(state, FRAME, { players, walls }).includes('aims')); return state.aim; };
  assert.deepEqual(aimOf([{ x: 3, z: -15 }, { x: -3, z: -9 }]), { x: -3, z: -9 });
  assert.equal(aimOf([{ x: 3, z: -9, hiding: true }]), null);
  assert.equal(aimOf([{ x: 3, z: 4 }, { x: 0, z: -30 }]), null);
  assert.equal(aimOf([{ x: 4, z: -12 }], [{ minX: 2.7, maxX: 6, minZ: -10.3, maxZ: -9.7 }]), null);
});

test('Girandole: a party agrees on the mirrors and on its way, and nonsense from the network changes nothing', () => {
  const [leader, other] = [0, 1].map(() => createGirandole({ ...plain, seed: 12, roomNum: 30 }));
  assert.equal(leader.at, other.at, 'the seed says where it starts');
  run(leader, 2.0, { players: [{ x: 3, z: -10 }] }); run(other, 1.9);
  assert.ok(mergeMirrors(other, mirrorState(leader), true));
  assert.deepEqual(other.path, leader.path);
  const free = 1 - other.at;
  turnMirror(other, free);
  assert.ok(mergeMirrors(leader, mirrorState(other)));
  assert.deepEqual(leader.turned, other.turned);
  assert.ok(leader.time !== other.time || leader.mode === other.mode, 'only the leader sets the time');
  const before = JSON.stringify(leader);
  for (const bad of [null, 5, {}, { ...mirrorState(leader), at: 2 }, { ...mirrorState(leader), candles: 99 }, { ...mirrorState(leader), time: NaN }, { ...mirrorState(leader), turned: 'all' }, { ...mirrorState(leader), mode: 'flying' }, { ...mirrorState(leader), along: -5 }]) assert.equal(mergeMirrors(leader, bad, true), false);
  assert.equal(JSON.stringify(leader), before);
  assert.equal(readMirrors({ ...mirrorState(leader), aim: { x: 1e9, z: 0 } }).aim, null);
  mergeMirrors(leader, { ...mirrorState(leader), turned: [true, true] });
  assert.equal(leader.mode, 'gone');
  mergeMirrors(leader, { ...mirrorState(other), turned: [false, false] }, true);
  assert.equal(leader.mode, 'gone', 'it does not come back');
});

test('Girandole: in a party everybody is told each time it aims and comes, and is hit as often, however late the word arrives', () => {
  for (let k = 0; k < 30; k++) {
    const [leader, other] = [0, 1].map(() => createGirandole({ ...plain, seed: k, roomNum: 30 }));
    const me = { x: 3, z: -12 };
    const mail = []; const told = [];
    let [hits, theirs] = [0, 0];
    for (let time = 0; time < 30; time += FRAME) {
      const events = mirrorStep(leader, FRAME, { players: [me] });
      if (mirrorHits(leader, me)) hits += 1;
      if (events.includes('aims') || events.includes('comes')) mail.push({ at: time + 0.02 + (k % 8) * 0.03, state: JSON.parse(JSON.stringify(mirrorState(leader))) });
      while (mail[0]?.at <= time) assert.ok(mergeMirrors(other, mail.shift().state, true));
      told.push(...mirrorStep(other, FRAME * (k % 2 ? 0.98 : 1)));
      if (mirrorHits(other, me)) theirs += 1;
    }
    assert.deepEqual([told.filter((event) => event === 'aims').length, told.filter((event) => event === 'comes').length], [4, 4], `run ${k}: without the light on the floor it would not be fair`);
    assert.deepEqual([hits, theirs], [4, 4], `run ${k}`);
    assert.deepEqual([told.at(-1), told.filter((event) => event === 'gone').length], ['gone', 1]);
  }
  const [mine, yours] = [0, 1].map(() => Object.assign(createGirandole(plain), { at: 0 }));
  turnMirror(mine, 1);
  mergeMirrors(yours, mirrorState(mine));
  run(mine, 2.6); run(yours, 2.6);
  assert.equal(turnMirror(yours, 0), 'gone');
  mergeMirrors(mine, mirrorState(yours));
  assert.deepEqual([mirrorStep(mine, FRAME), mirrorStep(mine, FRAME), mine.why], [['gone'], [], 'turned'], 'a friend has turned the last mirror');
});

// ---------------------------------------------------------------- the Gazelier
/** Whether a beam will lie on a straight line from `from` to `to` metres (from the middle, at angle `phi`) while somebody walks along it. What a careful player judges by eye. */
const staysDark = (state, phi, from, to, speed) => {
  const later = { ...state };
  const seconds = Math.abs(to - from) / speed;
  for (let time = 0; time <= seconds; time += 0.02) {
    const away = from + ((to - from) * time) / seconds;
    if (beamsHit(gazelierAt(later).angle, Math.sin(phi) * away, Math.cos(phi) * away)) return false;
    later.age += 0.02;
  }
  return true;
};

/** Walks up to the light, in to the dark right under it when a beam has just gone by, and out on the other side the same way. */
function passTheGazelier({ start, way, age = 0, speed = WALK, heeds = true, fps = 60, damage = GAZELIER.damage }) {
  const state = { age, start, way };
  const spot = { x: 0, z: -12 };
  const me = { x: 0, z: -4 };
  let burnt = 0; let time = 0; let pause = 0; let seen = false;
  while (me.z > -20 && time < 30) {
    stepGazelier(state, 1 / fps);
    time += 1 / fps;
    if (gazelierBurns(state, me, spot)) burnt += damage / fps;
    const inside = me.z - spot.z;
    const waits = heeds && ((inside > 5.8 && inside < 6) || (inside > -0.1 && inside < 0.1));
    if (waits) {
      // A beam has just gone by. That takes a moment to notice, and by then it has moved on.
      const { angle } = gazelierAt(state);
      const phi = inside > 3 ? 0 : Math.PI;
      const beam = beamsHit(angle, Math.sin(phi) * 3, Math.cos(phi) * 3);
      if (beam) { seen = true; pause = 0; continue; }
      if (seen) { seen = false; pause = REACTION; }
      if (pause > 0) { pause -= 1 / fps; continue; }
      if (!staysDark(state, phi, inside > 3 ? 5.9 : 0.1, inside > 3 ? 0.9 : 5.6, speed)) continue;
      me.z -= 0.2; // off
      continue;
    }
    me.z -= speed / fps;
  }
  return { burnt, time };
}

test('Gazelier: a walker gets past unhurt from sixty angles, both ways round and at any moment of its turning', () => {
  let longest = 0;
  for (let i = 0; i < 60; i++) for (const way of [-1, 1]) for (const age of [0, 1.7, 3.4, 5.1, 6.8, 9, 12.5]) {
    const { burnt, time } = passTheGazelier({ start: (i / 60) * Math.PI * 2, way, age });
    assert.equal(burnt, 0, `angle ${i}, way ${way}, after ${age} s: ${burnt.toFixed(1)}`);
    longest = Math.max(longest, time);
  }
  assert.ok(longest < 14, `${longest.toFixed(1)} s to get past`);
});

test('Gazelier: standing still in its light costs, the longer the more', () => {
  for (let i = 0; i < 12; i++) for (const [x, z] of [[2, 0], [0, 4], [-3.5, 3.5]]) {
    const state = { age: 0, start: i / 7, way: i % 2 ? 1 : -1 };
    let burnt = 0;
    for (let k = 0; k < 60 * 15; k++) { stepGazelier(state, FRAME); if (gazelierBurns(state, { x, z: z - 12 }, { x: 0, z: -12 })) burnt += GAZELIER.damage * FRAME; }
    assert.ok(burnt >= 38, `${burnt.toFixed(0)} in fifteen seconds at ${x}, ${z}`);
  }
});

test('Gazelier: who marches straight through without looking is burnt more often than not', () => {
  const runs = Array.from({ length: 120 }, (_, i) => passTheGazelier({ start: (i / 120) * (Math.PI / 2), way: i % 2 ? 1 : -1, age: (i * 1.31) % 13, heeds: false }).burnt);
  assert.ok(runs.filter((burnt) => burnt > 0).length > 60, `${runs.filter((burnt) => burnt > 0).length} of 120`);
});

test('Gazelier: four beams, dark right under it and beyond its reach, harmless for the first second', () => {
  for (let i = 0; i < 4; i++) assert.ok(beamsHit(0, Math.sin(i * Math.PI / 2) * 3, Math.cos(i * Math.PI / 2) * 3));
  assert.ok(!beamsHit(0, 2, 2));
  assert.ok(!beamsHit(0, 0, 0.6) && !beamsHit(0, 0, 5.7) && beamsHit(0, 0, 5.3));
  assert.ok(beamsHit(-7.3, Math.sin(-7.3) * 2, Math.cos(-7.3) * 2), 'any angle will do');
  const state = { age: 0.5, start: 0, way: 1 };
  assert.equal(gazelierBurns(state, { x: 0, z: 3 }, { x: 0, z: 0 }), false);
  state.age = 1.01;
  assert.equal(gazelierBurns(state, { x: 0, z: 3 }, { x: 0, z: 0 }), true);
  assert.equal(gazelierBurns(state, { x: 0, z: 3, hiding: true }, { x: 0, z: 0 }), false);
  assert.equal(gazelierBurns(state, { x: 0, z: 3 }, { x: 0, z: 0 }, [{ minX: -3, maxX: 3, minZ: 1, maxZ: 1.6 }]), false, 'not through a wall');
});

test('Gazelier: it hisses before it turns the other way, and the same age shows the same beams on every screen', () => {
  const state = createGazelier({ seed: 77, roomNum: 9 });
  assert.deepEqual(state, createGazelier({ seed: 77, roomNum: 9 }));
  const events = [];
  for (let i = 0; i < 60 * 16; i++) stepGazelier(state, FRAME).forEach((event) => events.push([event, Math.round(state.age * 10) / 10]));
  assert.deepEqual(events.map(([event]) => event), ['lights', 'hisses', 'turns', 'hisses', 'turns']);
  assert.ok(Math.abs(events[2][1] - events[1][1] - GAZELIER.hiss) < 0.15);
  const turning = (age) => gazelierAt({ ...state, age }).turning;
  assert.equal(turning(3), -turning(9));
  assert.equal(turning(7.2), 0);
  assert.deepEqual(gazelierAt({ ...state, age: readSeconds(state.age) }), gazelierAt(state));
  for (let age = 0; age < 30; age += 0.01) assert.ok(Math.abs(gazelierAt({ ...state, age: age + 0.01 }).angle - gazelierAt({ ...state, age }).angle) <= 0.0051, `it leaps at ${age.toFixed(2)}`);
});

test('Gazelier: it hangs over free floor in every hall, and nobody comes in into its light', () => {
  for (const hall of [1, 2, 3].flatMap((floor) => halls(floor))) {
    const { x, z } = gazelierSpot(hall, hall.colliders);
    assert.ok(z <= -GAZELIER.reach - 1 && z >= hall.endZ + 2.9, `${z.toFixed(1)} in ${hall.name}`);
    assert.ok(reachable(hall.grid, { x: hall.entranceX, z: -1.2 }, { x, z }), `the dark under it cannot be reached in ${hall.name}`);
    assert.ok(!hall.colliders.some((box) => Math.hypot(Math.max(box.minX, Math.min(box.maxX, x)) - x, Math.max(box.minZ, Math.min(box.maxZ, z)) - z) < GAZELIER.under), hall.name);
  }
});
