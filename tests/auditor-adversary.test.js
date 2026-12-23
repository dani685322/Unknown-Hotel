// Trying to break the Night Auditor: a guest backed into a corner or against the furniture, the shortest count there is, and slow pictures.
// Whoever steps out of its lane, or settles up, a reaction after it begins to count must never be touched.
import assert from 'node:assert/strict';
import test from 'node:test';
import { createAudit, laneHits, owed, settleAudit, stepAudit } from '../src/entities/auditorRules.js';
import { findPath, walkPath } from '../src/entities/pathing.js';
import { REACTION, WALK, WORST, hallsOf, placeOf } from './support/halls.mjs';

const halls = [1, 2].flatMap((floor) => hallsOf(floor, 3)).filter((_, i) => i % 2 === 0);
const FPS = 20;

/** The places where a guest is worst off: the corners of the floor, and beside each wardrobe and dresser. */
function cornered(hall) {
  const spots = hall.cells.map((cell) => placeOf(hall.grid, cell));
  const nearest = (to) => spots.reduce((best, spot) => (Math.hypot(spot.x - to.x, spot.z - to.z) < Math.hypot(best.x - to.x, best.z - to.z) ? spot : best), spots[0]);
  const corners = [[-1, -0.1], [1, -0.1], [-1, -0.9], [1, -0.9]].map(([side, share]) => nearest({ x: side * hall.width / 2, z: hall.length * -share }));
  const furniture = [...hall.built.wardrobes, ...hall.built.dressers, ...hall.built.furniture].map(({ x, z }) => nearest({ x: x - Math.sign(x) * 1.3, z: z + 1.1 }));
  return [...corners, ...furniture];
}

/** One visit of a guest with 140 gold at `from`. `pays`: they settle up a reaction after it begins to count; otherwise they step out of its lane. */
function visit(hall, from, { pays = false } = {}) {
  const me = { id: 'me', ...from, gold: 140 };
  const state = createAudit({ hall, colliders: hall.colliders, guests: [me], factor: WORST });
  let [react, path, hits, counted] = [Infinity, null, 0, 0];
  for (let time = 0; time < 40 && state.mode !== 'gone' && counted < 4; time += 1 / FPS) {
    const events = stepAudit(state, 1 / FPS, { guests: [me], me: 'me' });
    if (events.includes('hits')) hits++;
    if (events.includes('counts')) { counted++; react = time + REACTION; path = null; }
    if (time < react) continue;
    if (pays) { if (settleAudit(state, me).how) return { hits, counted, paid: true }; continue; }
    if (!path) {
      const spots = hall.cells.map((cell) => placeOf(hall.grid, cell)).filter((spot) => !laneHits(state.lane, spot, 0.25)).sort((a, b) => Math.hypot(a.x - me.x, a.z - me.z) - Math.hypot(b.x - me.x, b.z - me.z)).slice(0, 6);
      const long = (way) => way.reduce((sum, point, i) => sum + Math.hypot(point.x - (way[i - 1] ?? me).x, point.z - (way[i - 1] ?? me).z), 0);
      path = spots.map((spot) => findPath(hall.grid, me, spot)).filter((way) => way.length).sort((a, b) => long(a) - long(b))[0] ?? [];
    }
    walkPath(me, path, WALK / FPS);
  }
  return { hits, counted, owed: owed(state) };
}

test('a guest backed into a corner or against the furniture steps out of its lane in time, at the shortest count there is and at 20 pictures a second', (t) => {
  let [looked, charges] = [0, 0];
  for (const hall of halls) for (const from of cornered(hall)) {
    const { hits, counted } = visit(hall, from);
    assert.equal(hits, 0, `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}`);
    charges += counted;
    looked++;
  }
  assert.ok(looked > 1000 && charges > looked * 2, `${looked} visits, ${charges} counts`);
  t.diagnostic(`${looked} visits from corners and furniture in ${halls.length} halls, ${charges} counts stepped out of`);
});

test('a guest backed into a corner who settles up a reaction after it begins to count is never touched', () => {
  let looked = 0;
  for (const hall of halls.filter((_, i) => i % 2 === 0)) for (const from of cornered(hall)) {
    const { hits } = visit(hall, from, { pays: true });
    assert.equal(hits, 0, `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}) in ${hall.name}`);
    looked++;
  }
  assert.ok(looked > 500, `${looked}`);
});
