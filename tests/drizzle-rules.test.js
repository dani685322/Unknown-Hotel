import assert from 'node:assert/strict';
import test from 'node:test';
import {
  DRIZZLE, DRIZZLE_WORDS, LIGHTS, canopyOf, createDrizzle, drizzleAt, drizzleDanger, drizzleSpot, drizzleState, dryPlaces, fadeOf, lampsAt, lightReaches,
  mergeDrizzle, rainsOf, readDrizzle, roundsFor, scatterDrizzle, shelterOf, shineOn, stepDrizzle,
} from '../src/entities/drizzleRules.js';
import { createWalkGrid, walkPath } from '../src/entities/pathing.js';
import { DIFFICULTY_TIERS } from '../src/data/balance.js';
import { RESIDENTS } from '../src/data/register.js';
import { baysOf, belowThings, planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../src/world/floors.js';
import { footOf } from '../src/world/furnishings.js';

const [WALK, REACTION, FRAME] = [6.25, 0.6, 1 / 60];
const JITTER = 0.25; // seconds to spare in every hall: a party's clocks lie a moment apart
const HELL = DIFFICULTY_TIERS.Hell.warning;
const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];
const CELL = 0.4;
/** How near the walls the game lets anybody stand: behind them the door they came in by, before them a shut door (hotelLayout.js). */
const [BEHIND, AHEAD] = [0.55, 0.9];

/** The halls of some runs as the game builds them, each at the origin: with furniture, the lamps under the ceiling, and the grid of where a player can stand. */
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
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, CELL);
      const room = { name: `${variation} ${roomNum}, seed ${seed}`, floor, seed, roomNum, roomType, variation, width, length, originZ: 0, endZ: -length, entranceX, exitX, colliders, walls, wardrobes: hall.wardrobes, hanging: hall.hanging, grid };
      room.spot = drizzleSpot(room, colliders, hall.hanging);
      room.places = dryPlaces(room, room.spot);
      room.spots = reachedFrom(grid, { x: entranceX, z: -1.2 });
      halls.push(room);
    }
  }
  return halls;
}
const cache = new Map();
const halls = (floor) => { if (!cache.has(floor)) cache.set(floor, hallsOf(floor, 3)); return cache.get(floor); };
const everyHall = () => [...halls(1), ...halls(2)];

const placeOf = ({ cols, minX, minZ }, cell) => ({ x: minX + (cell % cols) * CELL, z: minZ + Math.floor(cell / cols) * CELL });
/** Every cell that can be walked to from the door. */
function reachedFrom(grid, door) {
  const { cols, rows, open } = grid;
  const cells = [...open.keys()].filter((cell) => open[cell]);
  const away = (cell) => Math.hypot(placeOf(grid, cell).x - door.x, placeOf(grid, cell).z - door.z);
  const queue = [cells.reduce((best, cell) => (away(cell) < away(best) ? cell : best), cells[0])];
  const seen = new Set(queue);
  for (const cell of queue) {
    const col = cell % cols;
    for (const next of [cell - cols, cell + cols, col > 0 ? cell - 1 : -1, col < cols - 1 ? cell + 1 : -1]) if (next >= 0 && next < cols * rows && open[next] && !seen.has(next)) { seen.add(next); queue.push(next); }
  }
  return queue;
}

/** A small binary heap of [score, cell]. */
function heap() {
  const items = [];
  return {
    get size() { return items.length; },
    push(score, cell) {
      let i = items.push([score, cell]) - 1;
      while (i > 0) { const up = (i - 1) >> 1; if (items[up][0] <= items[i][0]) break; [items[up], items[i]] = [items[i], items[up]]; i = up; }
    },
    pop() {
      const top = items[0];
      const last = items.pop();
      if (items.length) {
        items[0] = last;
        for (let i = 0; ;) {
          let least = i;
          for (const child of [2 * i + 1, 2 * i + 2]) if (child < items.length && items[child][0] < items[least][0]) least = child;
          if (least === i) break;
          [items[least], items[i]] = [items[i], items[least]];
          i = least;
        }
      }
      return top;
    },
  };
}
/** Walks the grid from some cells outward, as a player walks: straight or across, never round a corner of the furniture. */
function spread(grid, sources, stopAt = null) {
  const { cols, rows, open } = grid;
  const cost = new Float64Array(open.length).fill(Infinity);
  const came = new Int32Array(open.length).fill(-1);
  const queue = heap();
  for (const [cell, score] of sources) if (score < cost[cell]) { cost[cell] = score; queue.push(score, cell); }
  while (queue.size) {
    const [score, cell] = queue.pop();
    if (score > cost[cell]) continue;
    if (stopAt?.(cell)) return { cost, came, found: cell };
    const col = cell % cols;
    const row = Math.floor(cell / cols);
    for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
      const [c, r] = [col + dc, row + dr];
      if ((!dr && !dc) || c < 0 || r < 0 || c >= cols || r >= rows) continue;
      const next = r * cols + c;
      if (!open[next] || (dr && dc && (!open[row * cols + c] || !open[r * cols + col]))) continue;
      const total = score + (dr && dc ? CELL * Math.SQRT2 : CELL);
      if (total < cost[next]) { cost[next] = total; came[next] = cell; queue.push(total, next); }
    }
  }
  return { cost, came, found: -1 };
}

/** Where somebody can stand and stay dry: 1 out in the hall, 2 before a wardrobe that they climb into. Worked out once for every hall. */
function dryCells(hall) {
  if (hall.dry) return hall.dry;
  const { grid } = hall;
  const fronts = hall.wardrobes.map(({ x, z }) => ({ x: x - Math.sign(x) * 1.35, z }));
  hall.dry = new Uint8Array(grid.open.length);
  for (let cell = 0; cell < grid.open.length; cell++) {
    if (!grid.open[cell]) continue;
    const at = placeOf(grid, cell);
    if (at.z > hall.originZ - BEHIND || at.z < hall.endZ + AHEAD) continue;
    if (shelterOf(at, hall.places)) hall.dry[cell] = 1;
    else if (fronts.some((front) => Math.hypot(front.x - at.x, front.z - at.z) <= 0.8)) hall.dry[cell] = 2; // E reaches the doors from here
  }
  return hall.dry;
}
/** Metres from every cell to the nearest dry place, the way a player walks. */
function fieldOf(hall) {
  const dry = dryCells(hall);
  hall.field ??= spread(hall.grid, [...dry.keys()].filter((cell) => dry[cell]).map((cell) => [cell, 0])).cost;
  return hall.field;
}
/** The nearest open cell to a place, and how far off it is. */
function cellNear({ grid }, at) {
  const { cols, rows, open, minX, minZ } = grid;
  const [col, row] = [Math.round((at.x - minX) / CELL), Math.round((at.z - minZ) / CELL)];
  let best = [-1, Infinity];
  for (let r = Math.max(0, row - 3); r <= Math.min(rows - 1, row + 3); r++) for (let c = Math.max(0, col - 3); c <= Math.min(cols - 1, col + 3); c++) {
    if (!open[r * cols + c]) continue;
    const place = placeOf(grid, r * cols + c);
    const away = Math.hypot(place.x - at.x, place.z - at.z);
    if (away < best[1]) best = [r * cols + c, away];
  }
  return best;
}
/** The way from a place to the nearest cell that `wanted` likes: the points to walk through, how long it is, and what is there. */
function wayTo(hall, from, wanted) {
  const [start, off] = cellNear(hall, from);
  if (start < 0) return null;
  const { came, cost, found } = spread(hall.grid, [[start, off]], wanted);
  if (found < 0) return null;
  const path = [];
  for (let cell = found; cell >= 0; cell = came[cell]) path.unshift(placeOf(hall.grid, cell));
  return { path, long: cost[found], end: found };
}
const toDry = (hall, from) => { const way = wayTo(hall, from, (cell) => dryCells(hall)[cell] > 0); return way && { ...way, hides: dryCells(hall)[way.end] === 2 }; };
const toExit = (hall, from) => wayTo(hall, from, (cell) => { const { x, z } = placeOf(hall.grid, cell); return z <= hall.endZ + DRIZZLE.ends - 0.2 && z >= hall.endZ + AHEAD && Math.abs(x - hall.exitX) < 0.8; });

/** The Hell warning, the shortest any difficulty leaves: from the first tremble of the cord until the rain begins. */
const warningOf = (factor) => createDrizzle({ factor }).shiver + DRIZZLE.opens;

/**
 * Somebody stands somewhere when the cord trembles. They take a moment to react, walk to the nearest dry place and stay there until the
 * rain stops; then they climb out and walk on to the far door, until the next tremble. Returns how often they got wet, and the least time they had to spare.
 */
function crossTheHall(hall, from, { factor = 1, heeds = true, speed = WALK, flame = true } = {}) {
  const state = createDrizzle({ seed: hall.seed, roomNum: hall.roomNum, factor });
  const me = { x: from.x, z: from.z, hiding: false };
  let [way, react, onward, soaks, douses, spare, dryFrom] = [null, Infinity, false, 0, 0, Infinity, null];
  for (let time = 0; time < 120; time += FRAME) {
    const shelter = shelterOf(me, hall.places);
    if (!shelter) dryFrom = null; else dryFrom ??= state.time;
    const events = stepDrizzle(state, FRAME, { shelter, flame: flame && !me.hiding });
    for (const event of events) {
      if (event === 'soaks') soaks += 1;
      if (event === 'douses') douses += 1;
      if (event === 'shivers') react = time + REACTION;
      if (event === 'rains' && heeds) spare = Math.min(spare, dryFrom === null ? -Infinity : rainsOf(state)[drizzleAt(state).round].from - dryFrom);
      if (event === 'closes' && heeds) { me.hiding = false; react = Infinity; onward = true; way = toExit(hall, me); }
      if (event === 'gone') return { soaks, douses, spare, state };
    }
    if (heeds && time >= react) { // what they were doing goes on until here
      react = Infinity;
      onward = false;
      way = shelterOf(me, hall.places) ? null : toDry(hall, me);
    }
    if (!way || !walkPath(me, way.path, speed * FRAME)) continue;
    if (way.hides) me.hiding = true;
    if (onward) return { soaks, douses, spare, state }; // at the far door, and through it
    way = null;
  }
  return { soaks, douses, spare, state };
}

// ---------------------------------------------------------------- where it hangs
test('Drizzle: it hangs in every hall of the hotel and the Cellars, over free floor that can be reached, away from the lamps and the doors', () => {
  const all = everyHall();
  assert.ok(all.length > 450, `${all.length}`);
  for (const hall of all) {
    const { spot, name } = hall;
    assert.ok(spot, `no place in ${name}`);
    assert.ok(spot.z <= hall.originZ - DRIZZLE.fromEnd && spot.z >= hall.endZ + DRIZZLE.fromEnd, `${spot.z} in ${name}`);
    assert.ok(Math.abs(spot.x) + DRIZZLE.model.open / 2 <= hall.width / 2 - 0.29, `the open umbrellas touch a wall in ${name}`);
    hall.hanging.forEach((lamp) => assert.ok(Math.abs(lamp.z - spot.z) >= DRIZZLE.apart || Math.abs(lamp.x - spot.x) >= DRIZZLE.model.open / 2 + DRIZZLE.apart, `a lamp in its cord in ${name}`));
    baysOf(hall.length).pilasters.forEach((beam) => assert.ok(Math.abs(beam - spot.z) >= DRIZZLE.beam, `it hangs from a beam in ${name}`));
    // Four guests side by side under it: every one of those places can be walked to from the door.
    const reached = new Set(hall.spots);
    for (const dx of [-0.9, -0.3, 0.3, 0.9]) {
      const [cell, off] = cellNear(hall, { x: spot.x + dx, z: spot.z });
      assert.ok(reached.has(cell) && off < 0.3 && shelterOf(placeOf(hall.grid, cell), hall.places) === 'umbrellas', `${dx} under it in ${name}`);
    }
  }
});

test('Drizzle: what is dry and what is not', () => {
  const places = dryPlaces({ originZ: 0, endZ: -26 }, { x: 0.5, z: -13 });
  assert.equal(shelterOf({ x: 1.6, z: -13.3 }, places), 'umbrellas');
  assert.equal(shelterOf({ x: -0.6, z: -12.6 }, places), 'umbrellas');
  assert.equal(shelterOf({ x: 1.8, z: -13 }, places), null, 'beside them, under the rims, it pours');
  assert.equal(shelterOf({ x: 0.5, z: -13.5 }, places), null);
  assert.equal(shelterOf({ x: 4.5, z: -1.2 }, places), 'end', 'the whole strip before the end wall, not only the doorway');
  assert.equal(shelterOf({ x: -3, z: -24.7 }, places), 'end', 'before a shut door');
  assert.equal(shelterOf({ x: 0, z: -2 }, places), null);
  assert.equal(shelterOf({ x: 0, z: -2, hiding: true }, places), 'wardrobe');
  assert.equal(shelterOf({ x: 0, z: 0.4 }, places), 'elsewhere', 'the hall behind you is dry');
  assert.equal(shelterOf({ x: 0, z: -30 }, places), 'elsewhere');
  assert.equal(shelterOf({ x: NaN, z: NaN }, places), 'elsewhere', 'nobody is soaked by a broken message');
  assert.equal(drizzleSpot({ originZ: 0, endZ: -8, width: 10 }), null, 'too short a room has no place for it');
  assert.ok(2 * DRIZZLE.under.half >= 4 * 0.6, 'four guests fit under it side by side');
});

// ---------------------------------------------------------------- fairness
test('Drizzle: from every place in every hall a dry place is near enough, at a walk and on Hell, with time to spare', (t) => {
  let cells = 0;
  let farthest = { metres: 0 };
  for (const hall of everyHall()) {
    const field = fieldOf(hall);
    for (const cell of hall.spots) {
      const metres = field[cell];
      assert.ok(Number.isFinite(metres), `no dry place can be reached from (${placeOf(hall.grid, cell).x.toFixed(1)}, ${placeOf(hall.grid, cell).z.toFixed(1)}) in ${hall.name}`);
      if (metres > farthest.metres) farthest = { metres, hall: hall.name };
      cells += 1;
    }
  }
  const needs = REACTION + (farthest.metres + 0.3) / WALK + JITTER; // and the step to the middle of the first cell
  t.diagnostic(`${cells} places in ${everyHall().length} halls; the farthest is ${farthest.metres.toFixed(2)} m from a dry place (${farthest.hall}): ${(needs - JITTER).toFixed(2)} s at a walk, Hell warns ${warningOf(HELL).toFixed(2)} s, Normal ${warningOf(1).toFixed(2)} s`);
  assert.ok(needs <= warningOf(HELL), `${farthest.metres.toFixed(1)} m in ${farthest.hall}: ${needs.toFixed(2)} s, but Hell warns ${warningOf(HELL).toFixed(2)} s`);
  assert.ok(cells > 400000, `${cells} places`);
});

test('Drizzle: whoever walks to the nearest dry place when the cord trembles is never wet and keeps their flame, through every rain, on Normal and Hell', (t) => {
  let looked = 0;
  let least = Infinity;
  for (const hall of everyHall()) {
    const field = fieldOf(hall);
    const worst = hall.spots.reduce((best, cell) => (field[cell] > field[best] ? cell : best), hall.spots[0]);
    const starts = [worst, ...hall.spots.filter((_, i) => i % Math.max(1, Math.floor(hall.spots.length / 4)) === 0)].map((cell) => placeOf(hall.grid, cell));
    for (const from of starts) for (const factor of [1, HELL]) {
      const { soaks, douses, spare } = crossTheHall(hall, from, { factor });
      assert.deepEqual([soaks, douses], [0, 0], `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}, factor ${factor}`);
      least = Math.min(least, spare);
      looked += 1;
    }
  }
  t.diagnostic(`${looked} walks through every rain; the closest call was ${least.toFixed(2)} s before the rain`);
  assert.ok(least >= JITTER, `only ${least.toFixed(2)} s to spare`);
  assert.ok(looked > 4000, `${looked}`);
});

test('Drizzle: whoever stays out in the rain is soaked once in every rain and loses the flame; under the umbrellas, at the ends and in a wardrobe nobody does', () => {
  for (const hall of everyHall().filter((_, i) => i % 6 === 0)) {
    const { spot, places } = hall;
    const open = hall.spots.map((cell) => placeOf(hall.grid, cell)).find((at) => !shelterOf(at, places) && Math.abs(at.z - spot.z) > 3);
    for (const factor of [DIFFICULTY_TIERS.Easy.warning, 1, HELL]) {
      const rounds = roundsFor(factor);
      const out = crossTheHall(hall, open, { factor, heeds: false });
      assert.deepEqual([out.soaks, out.douses], [rounds, rounds], `${hall.name}, factor ${factor}`);
      for (const dry of [{ x: spot.x - 0.8, z: spot.z }, { x: spot.x + 1.1, z: spot.z + 0.4 }, { x: hall.entranceX, z: -0.8 }, { x: -hall.width / 2 + 0.6, z: -1.2 }, { x: hall.exitX, z: hall.endZ + 1 }]) {
        assert.deepEqual(Object.values(crossTheHall(hall, dry, { factor, heeds: false })).slice(0, 2), [0, 0], `(${dry.x}, ${dry.z}) in ${hall.name}`);
      }
    }
  }
});

test('Drizzle: however long a picture takes, every part of it is told once, and nobody slips through a rain', () => {
  const told = (fps, { spot = null, hiding = false } = {}) => {
    const state = createDrizzle({ seed: 5, roomNum: 20 });
    const places = dryPlaces({ originZ: 0, endZ: -26 }, { x: 0, z: -13 });
    const me = spot ?? { x: 3, z: -8 };
    const events = [];
    for (let i = 0; i < 80 * fps && !events.includes('gone'); i++) events.push(...stepDrizzle(state, 1 / fps, { shelter: shelterOf({ ...me, hiding }, places), flame: true }));
    return events;
  };
  const round = ['shivers', 'opens', 'rains', 'douses', 'soaks', 'closes'];
  const expected = [...round, ...round, ...round, 'flies', 'gone'];
  for (const odd of [0, -1, NaN, Infinity, undefined]) assert.deepEqual(stepDrizzle(createDrizzle(), odd), [], `a step of ${odd}`);
  for (const fps of [0.5, 1, 4, 10, 30, 60, 144]) {
    assert.deepEqual(told(fps), expected, `${fps} pictures a second`);
    assert.deepEqual(told(fps, { spot: { x: 0.6, z: -13.2 } }), expected.filter((event) => !['douses', 'soaks'].includes(event)), `under them, ${fps} pictures a second`);
    assert.deepEqual(told(fps, { hiding: true }).filter((event) => event === 'soaks'), []);
  }
});

test('Drizzle: who has only just come in is not soaked at once, and who stays at the door is not soaked at all', () => {
  const places = dryPlaces({ originZ: 0, endZ: -26 }, { x: 0, z: -13 });
  const state = createDrizzle({ seed: 1, roomNum: 9 });
  const { from } = rainsOf(state)[0];
  while (state.time < from + 0.5) stepDrizzle(state, FRAME, { shelter: shelterOf({ x: 0, z: -0.8 }, places) });
  assert.equal(state.soakedIn, null);
  let since = 0;
  const events = [];
  while (since < DRIZZLE.mercy - 0.05) { events.push(...stepDrizzle(state, FRAME, { shelter: null, since })); since += FRAME; }
  assert.deepEqual(events, [], 'a moment to see what is going on');
  for (let i = 0; i < 30; i++) { events.push(...stepDrizzle(state, FRAME, { shelter: null, since })); since += FRAME; }
  assert.deepEqual(events, ['soaks']);
});

// ---------------------------------------------------------------- the difficulties
test('Drizzle: harder difficulties warn less, rain more often and leave less dry time between, but never less than the least warning', () => {
  const tiers = Object.values(DIFFICULTY_TIERS).map(({ label, warning }) => ({ label, ...createDrizzle({ factor: warning }), rounds: roundsFor(warning) }));
  assert.deepEqual(tiers.map(({ label, rounds }) => [label, rounds]), [['Easy', 2], ['Normal', 3], ['Hard', 3], ['Extreme', 4], ['Hell', 4]]);
  assert.deepEqual(tiers.map(({ shiver }) => Math.round(shiver * 100) / 100), [3.25, 2.6, 2.34, 2.08, 1.82]);
  for (const odd of [undefined, NaN, 'much', 0]) assert.equal(createDrizzle({ factor: odd }).shiver, DRIZZLE.shiver, 'no number is an ordinary warning');
  assert.equal(createDrizzle({ factor: 0.2 }).shiver, DRIZZLE.shiver * DRIZZLE.least);
  /** Seconds of dry floor between the end of one rain and the next tremble of the cord, over many halls. */
  const quiet = (factor) => Array.from({ length: 200 }, (_, room) => createDrizzle({ factor, seed: 3, roomNum: room })).flatMap(({ starts }) => starts.slice(1).map((start, i) => start - starts[i] - warningOf(factor) - DRIZZLE.rains - DRIZZLE.closes));
  const mean = (list) => list.reduce((sum, value) => sum + value, 0) / list.length;
  assert.ok(mean(quiet(HELL)) < mean(quiet(1)) - 1.5 && mean(quiet(1)) < mean(quiet(DIFFICULTY_TIERS.Easy.warning)) - 1.5);
  for (const factor of [1.25, 1, 0.9, 0.8, 0.7]) assert.ok(Math.min(...quiet(factor)) >= DRIZZLE.dry * DRIZZLE.least * (1 - DRIZZLE.spread) - 1e-3,`at least ${(DRIZZLE.dry * DRIZZLE.least * (1 - DRIZZLE.spread)).toFixed(1)} s dry between two rains`);
});

test('Drizzle: the seed gives the whole party the same rains, and another hall others', () => {
  const a = createDrizzle({ seed: 77, roomNum: 12, factor: 0.8 });
  assert.deepEqual(a, createDrizzle({ seed: 77, roomNum: 12, factor: 0.8 }));
  assert.notDeepEqual(a.starts, createDrizzle({ seed: 77, roomNum: 13, factor: 0.8 }).starts);
  assert.equal(a.starts[0], DRIZZLE.first, 'it always gives a moment to look round first');
  for (let time = 0; time < 70; time += 0.05) assert.deepEqual(drizzleAt({ ...a, time: readDrizzle(drizzleState({ ...a, time })).time }).mode, drizzleAt({ ...a, time: Math.round(time * 1000) / 1000 }).mode);
});

test('Drizzle: it warns from the first tremble until the rain stops, and the lamps sink and rise without ever flickering', () => {
  const state = createDrizzle({ seed: 2, roomNum: 30 });
  const [rain] = rainsOf(state);
  const at = (time) => ({ ...state, time });
  assert.equal(drizzleDanger(at(DRIZZLE.first - 0.01)), false);
  assert.equal(drizzleDanger(at(DRIZZLE.first + 0.01)), true);
  assert.equal(drizzleDanger(at(rain.to - 0.01)), true);
  assert.equal(drizzleDanger(at(rain.to + 0.01)), false, 'while they close, the rain is over');
  assert.equal(lampsAt(state, 1), 1);
  assert.ok(Math.abs(lampsAt(state, rain.from + 1) - 0.6) < 1e-9);
  let turns = 0; let way = 0; let last = lampsAt(state, 0);
  const window = [];
  for (let time = FRAME; time < 60; time += FRAME) {
    const now = lampsAt(state, time);
    assert.ok(Math.abs(now - last) <= 0.4 / 0.8 * 1.5 * FRAME + 1e-9, `it jumps at ${time.toFixed(2)}`);
    const wayNow = Math.sign(now - last);
    if (wayNow && wayNow !== way) { turns += 1; window.push(time); }
    if (wayNow) way = wayNow;
    last = now;
  }
  window.forEach((time, i) => assert.ok(window.filter((other) => other >= time && other < time + 1).length <= 3, `more than three changes in the second after ${time}`));
  assert.equal(turns, 2 * roundsFor(1));
});

// ---------------------------------------------------------------- a light held up at them
test('Drizzle: a light held up at them reaches them from below and from afar, a lighter less far than a torch, and never through a wall', () => {
  const canopy = canopyOf({ x: 0, z: -13 }, 4.8);
  const look = (from, to = canopy) => ({ x: to.x - from.x, y: to.y - from.y, z: to.z - from.z });
  const under = { x: 0.3, y: 1.7, z: -13.1 };
  for (const kind of ['lighter', 'flashlight']) assert.equal(lightReaches({ kind, eyes: under, look: look(under) }, canopy), true, `${kind} from right below`);
  const far = { x: 0, y: 1.7, z: -21 };
  assert.equal(lightReaches({ kind: 'flashlight', eyes: far, look: look(far) }, canopy), true);
  assert.equal(lightReaches({ kind: 'lighter', eyes: far, look: look(far) }, canopy), false, 'a small flame does not reach so far');
  assert.equal(lightReaches({ kind: 'flashlight', eyes: { x: 0, y: 1.7, z: -23 }, look: look({ x: 0, y: 1.7, z: -23 }) }, canopy), false, `${LIGHTS.flashlight} m at most`);
  assert.equal(lightReaches({ kind: 'flashlight', eyes: far, look: { x: 0, y: 0, z: -1 } }, canopy), false, 'pointing away');
  assert.equal(lightReaches({ kind: 'flashlight', eyes: far, look: look(far, { ...canopy, x: 2.5 }) }, canopy), false, 'beside them');
  assert.equal(lightReaches({ kind: 'flashlight', eyes: far, look: look(far, { ...canopy, x: 1 }) }, canopy), true, 'anywhere on the canopies');
  assert.equal(lightReaches({ kind: 'flashlight', eyes: far, look: look(far) }, canopy, [{ minX: -5, maxX: 5, minZ: -17.3, maxZ: -16.7 }]), false, 'not through a wall');
  for (const bad of [{ kind: 'key', eyes: far, look: look(far) }, { kind: 'flashlight', eyes: far, look: { x: 0, y: 0, z: 0 } }, { kind: 'flashlight', eyes: { x: NaN, y: 1, z: 0 }, look: look(far) }, { kind: '__proto__', eyes: far, look: look(far) }, {}]) assert.equal(lightReaches(bad, canopy), false);
});

test('Drizzle: held on them for half a second, a light sends them flying, the rain stops at once and nobody is soaked any more', () => {
  const places = dryPlaces({ originZ: 0, endZ: -26 }, { x: 0, z: -13 });
  for (const late of [0.5, 2, rainsOf(createDrizzle()).at(0).from + 1]) {
    const state = createDrizzle();
    const events = [];
    while (state.time < late) events.push(...stepDrizzle(state, FRAME, { shelter: null }));
    const before = events.filter((event) => event === 'soaks').length;
    for (let i = 0; i < 0.3 / FRAME; i++) { assert.equal(shineOn(state, FRAME, true), null); events.push(...stepDrizzle(state, FRAME, { shelter: null })); }
    shineOn(state, FRAME, false); // it slipped off them
    let scattered = null;
    for (let i = 0; i < 0.6 / FRAME; i++) {
      scattered = shineOn(state, FRAME, true);
      if (scattered) break;
      events.push(...stepDrizzle(state, FRAME, { shelter: shelterOf({ x: 0, z: -8 }, places) }));
    }
    assert.equal(scattered, 'scatters', `after ${late} s`);
    assert.ok(Math.abs(state.shone - DRIZZLE.light.holds) < FRAME, 'half a second, not the 0.3 s before it slipped off');
    const after = [];
    for (let i = 0; i < 90 / FRAME && !after.includes('gone'); i++) after.push(...stepDrizzle(state, FRAME, { shelter: null }));
    assert.deepEqual(after, ['flies', 'gone'], 'and nothing else');
    assert.equal(drizzleAt(state).why, 'light');
    assert.ok(events.filter((event) => event === 'soaks').length === before, 'no new soaking after the light');
    assert.equal(scatterDrizzle(state), null);
    assert.equal(shineOn(state, 5, true), null);
  }
});

test('Drizzle: the rain puts out a lighter before it can send them away, unless its holder stands where it is dry; a torch does not mind', () => {
  const places = dryPlaces({ originZ: 0, endZ: -26 }, { x: 0, z: -13 });
  const canopy = canopyOf({ x: 0, z: -13 }, 4.8);
  const tryIt = (kind, me) => {
    const state = createDrizzle();
    const eyes = { x: me.x, y: 1.7, z: me.z };
    let lit = true;
    while (drizzleAt(state).mode !== 'rains') stepDrizzle(state, FRAME, { shelter: shelterOf(me, places) });
    for (let i = 0; i < 2 / FRAME; i++) {
      const events = stepDrizzle(state, FRAME, { shelter: shelterOf(me, places), flame: lit && kind === 'lighter' });
      if (events.includes('douses')) lit = false; // the game puts it out
      if (shineOn(state, FRAME, lit && lightReaches({ kind, eyes, look: { x: canopy.x - eyes.x, y: canopy.y - eyes.y, z: canopy.z - eyes.z } }, canopy))) return 'scattered';
    }
    return lit ? 'still raining' : 'doused';
  };
  assert.equal(tryIt('lighter', { x: 0, z: -10.5 }), 'doused', 'out in the rain');
  assert.equal(tryIt('lighter', { x: 0.4, z: -13 }), 'scattered', 'from under them');
  assert.equal(tryIt('flashlight', { x: 0, z: -9 }), 'scattered', 'a torch, out in the rain');
});

// ---------------------------------------------------------------- the party
const plain = { originZ: 0, endZ: -26 };

test('Drizzle: a party agrees on its clock and on the light, and nonsense from the network changes nothing', () => {
  const [leader, other] = [0, 1].map(() => createDrizzle({ seed: 12, roomNum: 30 }));
  while (leader.time < 3) stepDrizzle(leader, FRAME);
  while (other.time < 2.7) stepDrizzle(other, FRAME);
  assert.ok(mergeDrizzle(other, drizzleState(leader), true));
  assert.ok(Math.abs(other.time - leader.time) < 0.001);
  assert.deepEqual(stepDrizzle(other, FRAME).slice(0, 1), [], 'it had already told the tremble');
  assert.ok(mergeDrizzle(leader, { time: 1, scattered: null }), 'a follower does not set the clock');
  assert.ok(Math.abs(leader.time - 3) < 0.02);
  const before = JSON.stringify(leader);
  for (const bad of [null, 5, 'rain', {}, { time: -1 }, { time: NaN }, { time: 1e9 }, { time: '3' }, { time: 5, scattered: 9 }, { time: 5, scattered: 'yes' }, { time: 5, scattered: -2 }]) assert.equal(mergeDrizzle(leader, bad, true), false, JSON.stringify(bad));
  assert.equal(JSON.stringify(leader), before);
  assert.equal(scatterDrizzle(other), 'scatters');
  const sent = other.time;
  mergeDrizzle(other, { time: sent - 0.5, scattered: null }, true);
  assert.equal(other.time, sent, 'once on their way, no clock calls them back');
  assert.ok(mergeDrizzle(leader, drizzleState(other)), 'whoever sends them flying tells everybody');
  assert.deepEqual(stepDrizzle(leader, FRAME), ['flies']);
  mergeDrizzle(leader, { time: 0.5, scattered: null }, true);
  for (let i = 0; i < 120; i++) stepDrizzle(leader, FRAME);
  assert.equal(drizzleAt(leader).mode, 'gone', 'it does not come back');
  mergeDrizzle(leader, { time: 1, scattered: null }, true);
  assert.equal(drizzleAt(leader).mode, 'gone');
});

test('Drizzle: in a party everybody is told every tremble and every rain once, and is soaked as often, however late the word arrives', () => {
  const places = dryPlaces(plain, { x: 0, z: -13 });
  const out = { x: 3, z: -8 };
  for (let k = 0; k < 30; k++) {
    const [leader, other] = [0, 1].map(() => createDrizzle({ seed: k, roomNum: 30, factor: k % 3 ? 1 : HELL }));
    const mail = [];
    const [mine, theirs] = [[], []];
    for (let time = 0; time < 90; time += FRAME) {
      const events = stepDrizzle(leader, FRAME, { shelter: shelterOf(out, places) });
      mine.push(...events);
      if (events.includes('shivers')) mail.push({ at: time + 0.02 + (k % 8) * 0.03, state: JSON.parse(JSON.stringify(drizzleState(leader))) });
      while (mail[0]?.at <= time) assert.ok(mergeDrizzle(other, mail.shift().state, true));
      theirs.push(...stepDrizzle(other, FRAME * (k % 2 ? 0.98 : 1.02), { shelter: shelterOf(out, places) }));
    }
    const count = (list, name) => list.filter((event) => event === name).length;
    const rounds = roundsFor(k % 3 ? 1 : HELL);
    for (const name of ['shivers', 'opens', 'rains', 'closes', 'soaks']) assert.deepEqual([count(mine, name), count(theirs, name)], [rounds, rounds], `${name} in run ${k}`);
    assert.deepEqual([theirs.at(-1), count(theirs, 'gone')], ['gone', 1], `run ${k}`);
  }
});

test('Drizzle: somebody who comes in late hears at once what it is doing, the warning included', () => {
  const leader = createDrizzle({ seed: 4, roomNum: 22 });
  while (drizzleAt(leader).mode !== 'rains' || drizzleAt(leader).round !== 1) stepDrizzle(leader, FRAME);
  const late = createDrizzle({ seed: 4, roomNum: 22 });
  mergeDrizzle(late, drizzleState(leader), true);
  assert.deepEqual(stepDrizzle(late, FRAME), ['shivers', 'opens', 'rains']);
  const between = createDrizzle({ seed: 4, roomNum: 22 });
  mergeDrizzle(between, { time: rainsOf(between)[0].to + 2, scattered: null }, true);
  assert.deepEqual(stepDrizzle(between, FRAME), [], 'a rain that is over is not told: they hang');
  mergeDrizzle(between, { time: rainsOf(between)[1].to + 0.3, scattered: null }, true);
  assert.deepEqual(stepDrizzle(between, FRAME), ['closes'], 'only that they close');
  const behind = createDrizzle({ seed: 4, roomNum: 22 });
  while (drizzleAt(behind).mode !== 'rains') stepDrizzle(behind, FRAME);
  mergeDrizzle(behind, { time: rainsOf(behind)[0].to + 1.5, scattered: null }, true);
  assert.deepEqual(stepDrizzle(behind, FRAME), ['closes'], 'a game that saw the rain begin sees it end, however far its clock jumps');
  const afterTheLight = createDrizzle({ seed: 4, roomNum: 22 });
  scatterDrizzle(leader);
  for (let i = 0; i < 90; i++) stepDrizzle(leader, FRAME);
  mergeDrizzle(afterTheLight, drizzleState(leader), true);
  assert.deepEqual(stepDrizzle(afterTheLight, FRAME), ['flies', 'gone'], 'it has gone before you came');
});

// ---------------------------------------------------------------- what it looks like and what it says
test('Drizzle: flying apart, the umbrellas have faded before they would reach a wall', () => {
  for (const hall of everyHall()) {
    const { from, to } = fadeOf(hall, hall.spot);
    assert.ok(from >= 0 && from < to && to <= DRIZZLE.flies, hall.name);
    const flown = 4 * (1 - (1 - to / DRIZZLE.flies) ** 2);
    const room = hall.width / 2 - Math.abs(hall.spot.x) - DRIZZLE.model.open / 2;
    assert.ok(flown <= room - 0.29 || to === DRIZZLE.flies, `${flown.toFixed(2)} m with ${room.toFixed(2)} m of room in ${hall.name}`);
  }
  assert.deepEqual(fadeOf({ width: 15 }, { x: 0 }), { from: 0.65, to: 1 }, 'in a wide hall at the very end');
  assert.ok(fadeOf({ width: 6.6 }, { x: 0 }).to < 0.3, 'in a service corridor almost at once');
});

test('Drizzle: its words are plain and our own', () => {
  const BORROWED = [
    /\bRush\b|\bRUSH\b/, /\bAmbush\b|\bAMBUSH\b/, /\bScreech\b|\bSCREECH\b/, /\bEyes\b|\bEYES\b/, /\bHIDE\b|\bHide\b/, /\btimothy\b/i, /\bdupe\b/i, /\bSeek\b|\bSEEK\b/, /\bFigure\b|\bFIGURE\b/,
    /Psst/, /Guiding/, /[Cc]rucifix|CRUCIFIX/, /[Vv]itamins/, /[Ff]lashlight/, /[Ee]levator/, /You died/, /Eliminated by/, /rebound/i, /\bentity\b|\bentities\b/i, /Shadow (arms|hands)/, /Electrical Room/, /Doors-style/i,
  ];
  const own = RESIDENTS.find(({ id }) => id === 'drizzle') ?? {
    id: 'drizzle', name: 'The Drizzle', from: 10, room: 'the hallways in the evening',
    about: 'Seven umbrellas that nobody came back for, hung up by their crooks to dry. That was years ago, and they are still wet.',
    survive: 'When they open, it rains in the hall. Stand right under them, by a door or in a wardrobe: an umbrella is still an umbrella. A light held up at them sends them flying.',
  };
  const texts = [...Object.values(DRIZZLE_WORDS), own.name, own.room, own.about, own.survive];
  for (const text of texts) for (const name of BORROWED) assert.ok(!name.test(text), `${name} in “${text}”`);
  assert.equal(own.from, DRIZZLE.from);
  for (const place of ['under them', 'door', 'wardrobe']) assert.ok(own.survive.includes(place) && DRIZZLE_WORDS.warning.includes(place.split(' ')[0]), place);
  texts.forEach((text) => assert.ok(text.length < 170, text));
});
