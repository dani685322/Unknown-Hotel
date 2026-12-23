// Trying to break the Runner: every place near its far end, where the roll comes first, at the shortest warning there is and at slow pictures;
// and whoever runs ahead of the roll along the carpet instead of stepping off it.
import assert from 'node:assert/strict';
import test from 'node:test';
import { STAIR_RUNNER, createRunner, onRunner, runnerCatches, runnerFits, runnerStrip, runnerWarning, springRunner, stepRunner } from '../src/entities/runnerRules.js';
import { findPath, walkPath } from '../src/entities/pathing.js';
import { REACTION, WALK, WORST, hallsOf, placeOf } from './support/halls.mjs';

const halls = [1, 2].flatMap((floor) => hallsOf(floor, 3, (plan) => runnerFits(plan)));
const lengthOf = (from, path) => path.reduce((sum, point, i) => sum + Math.hypot(point.x - (path[i - 1] ?? from).x, point.z - (path[i - 1] ?? from).z), 0);
/** Both feet on the floor beside it or before a door, with a hand's breadth to spare. */
const offIt = (strip, { x, z }) => Math.abs(x) >= STAIR_RUNNER.off + 0.1 || z - strip.far < -STAIR_RUNNER.foot - 0.1 || z - strip.far > strip.length + STAIR_RUNNER.foot + 0.1;

/** Somebody at `from` when it begins to stir, who a reaction later walks along `path`. Returns how often it took them. */
function standOn(hall, from, path, { factor = WORST, fps = 20 } = {}) {
  const state = createRunner({ ...hall, factor });
  springRunner(state);
  const me = { ...from };
  const way = [...path];
  let taken = 0;
  for (let time = 0; state.mode !== 'rests' && time < 20; time += 1 / fps) {
    if (time >= REACTION) walkPath(me, way, WALK / fps);
    stepRunner(state, 1 / fps);
    if (runnerCatches(state, me)) taken++;
  }
  return taken;
}

test('from every place on its last three metres, at the shortest warning there is and at 20 pictures a second, whoever steps off is never taken', (t) => {
  let [looked, tightest] = [0, Infinity];
  for (const hall of halls) {
    const strip = runnerStrip(hall);
    const spots = hall.cells.map((cell) => placeOf(hall.grid, cell));
    const off = spots.filter((spot) => offIt(strip, spot));
    for (const from of spots.filter((spot) => onRunner(strip, spot) && spot.z - strip.far <= 3)) {
      const near = off.sort((a, b) => Math.hypot(a.x - from.x, a.z - from.z) - Math.hypot(b.x - from.x, b.z - from.z)).slice(0, 8);
      const ways = near.map((place) => ({ place, path: findPath(hall.grid, from, place) })).filter(({ place, path }) => path.length && Math.hypot(path.at(-1).x - place.x, path.at(-1).z - place.z) < 0.5);
      assert.ok(ways.length, `nowhere to step off from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}`);
      const best = ways.reduce((a, b) => (lengthOf(from, a.path) <= lengthOf(from, b.path) ? a : b));
      tightest = Math.min(tightest, runnerWarning(WORST) - REACTION - lengthOf(from, best.path) / WALK);
      assert.equal(standOn(hall, from, best.path), 0, `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}`);
      looked++;
    }
  }
  assert.ok(looked > 4000, `${looked}`);
  t.diagnostic(`${looked} places on the last three metres of ${halls.length} carpets; at the worst one ${tightest.toFixed(2)} s to spare`);
});

test('whoever runs ahead of the roll along the carpet, toward the door they came in by, is not caught up either', () => {
  let looked = 0;
  for (const hall of halls.filter((_, i) => i % 4 === 0)) {
    const strip = runnerStrip(hall);
    for (const along of [0.3, 2, strip.length / 2]) {
      const from = { x: 0, z: strip.far + along };
      const ahead = [{ x: 0, z: strip.near + STAIR_RUNNER.foot + 0.4 }]; // straight down the middle, off its near end
      if (hall.colliders.some((box) => Math.abs(box.minX + box.maxX) / 2 < 1.2 && box.minZ < strip.near && box.maxZ > strip.far)) continue;
      assert.equal(standOn(hall, from, ahead), 0, `${along.toFixed(1)} m from its far end in ${hall.name}`);
      looked++;
    }
  }
  assert.ok(STAIR_RUNNER.chase < WALK);
  assert.ok(looked > 200, `${looked}`);
});
