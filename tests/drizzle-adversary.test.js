// Trying to break the Drizzle: a hall without a wardrobe to climb into (Single Occupancy carries every second one away, the Lodger may sit in another),
// the shortest warning there is, and slow pictures. Whoever goes to a dry place when the cord trembles must never be soaked.
import assert from 'node:assert/strict';
import test from 'node:test';
import { DRIZZLE, createDrizzle, drizzleAt, drizzleSpot, dryPlaces, shelterOf, stepDrizzle } from '../src/entities/drizzleRules.js';
import { findPath, walkPath } from '../src/entities/pathing.js';
import { REACTION, WALK, WORST, cellOf, hallsOf, placeOf, walkingField } from './support/halls.mjs';

const JITTER = 0.25; // a party's clocks lie a moment apart, as in the Drizzle's own test
const halls = [1, 2].flatMap((floor) => hallsOf(floor, 3)).map((hall) => {
  const spot = drizzleSpot(hall, hall.colliders, hall.built.hanging);
  return { ...hall, spot, places: dryPlaces(hall, spot) };
});
/** The warning before the rain at the shortest: the cord trembles, and they open. */
const warning = createDrizzle({ factor: WORST }).shiver + DRIZZLE.opens;
/** The dry cells of a hall without any wardrobe: under the umbrellas and before both end walls. */
const dryCells = (hall) => hall.cells.filter((cell) => shelterOf(placeOf(hall.grid, cell), hall.places));

test('without a single wardrobe, the umbrellas and the ends of the hall are near enough from every place, at the shortest warning there is', (t) => {
  let [places, worst] = [0, { metres: 0 }];
  for (const hall of halls) {
    assert.ok(hall.spot, `no place for it in ${hall.name}`);
    const field = walkingField(hall.grid, dryCells(hall));
    for (const cell of hall.cells) {
      assert.ok(Number.isFinite(field[cell]), `no dry place reached from (${placeOf(hall.grid, cell).x.toFixed(1)}, ${placeOf(hall.grid, cell).z.toFixed(1)}) in ${hall.name}`);
      if (field[cell] > worst.metres) worst = { metres: field[cell], hall: hall.name };
      places++;
    }
  }
  const needs = REACTION + (worst.metres + 0.3) / WALK + JITTER;
  t.diagnostic(`${places} places in ${halls.length} halls; without wardrobes the farthest is ${worst.metres.toFixed(2)} m from a dry place (${worst.hall}): ${(needs - JITTER).toFixed(2)} s, and the shortest warning is ${warning.toFixed(2)} s`);
  assert.ok(needs <= warning, `${worst.metres.toFixed(1)} m in ${worst.hall}`);
});

test('whoever walks to the nearest dry place without a wardrobe, at 20 pictures a second and the shortest warning, is never soaked through any rain', () => {
  let looked = 0;
  for (const hall of halls.filter((_, i) => i % 2 === 0)) {
    const dry = dryCells(hall);
    const field = walkingField(hall.grid, dry);
    const worst = hall.cells.reduce((best, cell) => (field[cell] > field[best] ? cell : best), hall.cells[0]);
    for (const start of [worst, hall.cells[Math.floor(hall.cells.length / 3)]]) {
      const state = createDrizzle({ seed: hall.seed, roomNum: hall.roomNum, factor: WORST });
      const me = { ...placeOf(hall.grid, start), hiding: false };
      let [react, way, soaks, rains] = [Infinity, null, 0, 0];
      for (let time = 0; time < 90 && drizzleAt(state).mode !== 'gone'; time += 1 / 20) {
        const events = stepDrizzle(state, 1 / 20, { shelter: shelterOf(me, hall.places) });
        if (events.includes('soaks')) soaks++;
        if (events.includes('rains')) rains++;
        if (events.includes('shivers')) { react = time + REACTION; way = null; }
        if (events.includes('closes')) way = findPath(hall.grid, me, placeOf(hall.grid, start)); // back to the worst place for the next rain
        if (time >= react) { way = shortestTo(hall, me, dry); react = Infinity; }
        if (way && walkPath(me, way, WALK / 20)) way = null;
      }
      assert.equal(soaks, 0, `from (${placeOf(hall.grid, start).x.toFixed(1)}, ${placeOf(hall.grid, start).z.toFixed(1)}) in ${hall.name}`);
      assert.ok(rains >= 3, `${rains} rains`);
      looked++;
    }
  }
  assert.ok(looked > 400, `${looked}`);
});

/** The way to the nearest dry cell, cell by cell down the walking field. */
function shortestTo(hall, me, dry) {
  const field = walkingField(hall.grid, dry);
  const { cols, rows, open } = hall.grid;
  let cell = cellOf(hall.grid, me);
  const path = [];
  for (let guard = 0; guard < 500 && field[cell] > 0; guard++) {
    const [col, row] = [cell % cols, Math.floor(cell / cols)];
    let next = cell;
    for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
      const [c, r] = [col + dc, row + dr];
      if (c < 0 || r < 0 || c >= cols || r >= rows) continue;
      const there = r * cols + c;
      if (open[there] && (!dr || !dc || (open[row * cols + c] && open[r * cols + col])) && field[there] < field[next]) next = there;
    }
    if (next === cell) break;
    cell = next;
    path.push(placeOf(hall.grid, cell));
  }
  return path;
}
