import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { CHASE_STAMINA, chaseSpeed, distanceAlong, measureRoute, placeAlong, touchesArm } from '../src/entities/chase.js';
import { lineClear } from '../src/entities/pathing.js';

for (const file of ['seek', 'railway']) {
const layout = JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${file}-layout.json`, import.meta.url), 'utf8'));
const hall = measureRoute(layout.route);
const RISE = 2.4;
const HEAD_START = 1.5; // the player stands 3 m inside the door, Seek rises at 0.9 m

/** Runs the whole hall. `pace` is how much of a full sprint is kept up while dodging. Returns the smallest gap, or null when caught. */
function run({ pace = 1, sprints = true, pauseAt = Infinity, pause = 0 }) {
  let player = HEAD_START;
  let seek = 0;
  let stamina = 100;
  let exhausted = false;
  let rest = 0;
  let closest = Infinity;
  for (let time = 0; time < 60; time += 1 / 60) {
    const waiting = player >= pauseAt && rest < pause;
    if (waiting) rest += 1 / 60;
    const sprinting = sprints && !exhausted && stamina > 0 && !waiting;
    stamina = sprinting ? stamina - (20 * CHASE_STAMINA) / 60 : Math.min(100, stamina + 13 / 60);
    if (stamina <= 0) exhausted = true;
    if (exhausted && stamina >= 30) exhausted = false;
    if (!waiting) player += ((sprinting ? 8.8 : exhausted ? 5 : 6.25) * pace) / 60;
    if (time > RISE) seek += chaseSpeed(player - seek) / 60;
    closest = Math.min(closest, time > RISE ? player - seek : Infinity);
    if (player >= hall.total - 1) return closest;
    if (player - seek < 1.55) return null;
  }
  return null;
}

test(`${file}: whoever keeps sprinting gets away from Seek, and it stays close enough to be frightening`, () => {
  const clean = run({ pace: 1 });
  const dodging = run({ pace: 0.88 });
  assert.ok(clean > 4 && clean < 20, `a clean run keeps ${clean?.toFixed(1)} m`);
  assert.ok(dodging > 2, `a run with dodging keeps ${dodging?.toFixed(1)} m`);
  assert.ok(run({ pace: 0.95, pauseAt: 30, pause: 0.7 }) > 0, 'one stumble is forgiven');
});

test(`${file}: whoever walks or stops is caught`, () => {
  assert.equal(run({ sprints: false }), null);
  assert.equal(run({ pace: 0.95, pauseAt: 30, pause: 4 }), null);
});

test(`${file}: places on the route are found again, without jumping to the stretch behind the wall`, () => {
  for (let along = 0; along <= hall.total; along += 1.5) {
    const place = placeAlong(hall, along);
    assert.ok(Math.abs(distanceAlong(hall, place, along) - along) < 0.6, `at ${along}`);
  }
  let last = 0;
  for (let along = 0; along <= hall.total; along += 0.4) { // walking it step by step never leaps
    const now = distanceAlong(hall, placeAlong(hall, along), last);
    assert.ok(Math.abs(now - last) < 2.5, `leapt from ${last.toFixed(1)} to ${now.toFixed(1)}`);
    last = now;
  }
});

test(`${file}: the way through the hall is free, and no arm closes it`, () => {
  const { route, colliders, hands, chandeliers, size } = layout;
  assert.ok(Math.hypot(route[0].x, route[0].z + 1.5) < 1 && Math.hypot(route.at(-1).x, route.at(-1).z + size.length - 1.5) < 1);
  route.slice(1).forEach((point, i) => assert.ok(lineClear(colliders, route[i], point, 0.6), `blocked after point ${i}`));
  hands.forEach(({ x, z, rotY }, i) => {
    const arm = { x, z, dx: Math.sin(rotY), dz: Math.cos(rotY) };
    // somewhere beside the middle of the way there must be room to pass
    const near = route.reduce((best, point) => (Math.hypot(point.x - x, point.z - z) < Math.hypot(best.x - x, best.z - z) ? point : best));
    const free = [0, 0.6, 1.2, 1.8, 2.4].some((more) => {
      const spot = { x: near.x + arm.dx * more, z: near.z + arm.dz * more };
      return !touchesArm(spot, arm, 2.25, 0.5) && lineClear(colliders, near, spot, 0.4);
    });
    assert.ok(free, `arm ${i} cannot be passed`);
  });
  chandeliers.forEach(({ x, z }) => assert.ok(route.some((point) => Math.hypot(point.x - x, point.z - z) < 4)));
  assert.ok(hands.length >= 6 && chandeliers.length >= 3 && layout.lights.length >= 5);
});
}
