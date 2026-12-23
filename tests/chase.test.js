// Measuring the two winding halls: the Long Way Round, where the Latchkey rolls, and the railway in the Cellars. The chase itself is in key-ring.test.js and seek-entrance.test.js.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as chase from '../src/entities/chase.js';
import { lineClear } from '../src/entities/pathing.js';

const { distanceAlong, measureRoute, placeAlong } = chase;

for (const file of ['seek', 'railway']) {
const layout = JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${file}-layout.json`, import.meta.url), 'utf8'));
const hall = measureRoute(layout.route);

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

test(`${file}: the way through the hall is free from door to door, and lit`, () => {
  const { route, colliders, size, lights } = layout;
  assert.ok(Math.hypot(route[0].x, route[0].z + 1.5) < 1 && Math.hypot(route.at(-1).x, route.at(-1).z + size.length - 1.5) < 1);
  route.slice(1).forEach((point, i) => assert.ok(lineClear(colliders, route[i], point, 0.6), `blocked after point ${i}`));
  assert.ok(lights.length >= 5);
});
}

test('nothing grasps from the walls and nothing hangs over the way any more', () => {
  const { hands, chandeliers } = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/seek-layout.json', import.meta.url), 'utf8'));
  assert.deepEqual([hands, chandeliers], [undefined, undefined]);
  assert.deepEqual(Object.keys(chase).sort(), ['CHASE_STAMINA', 'distanceAlong', 'measureRoute', 'placeAlong'], 'only measuring is left here');
});

test('sprinting costs less than half as much breath while the ring is awake', () => {
  const source = fs.readFileSync(new URL('../src/legacyGame.js', import.meta.url), 'utf8');
  assert.match(source, /this\.seekEntity \? CHASE_STAMINA : 1/);
  assert.ok(chase.CHASE_STAMINA > 0.3 && chase.CHASE_STAMINA < 0.5);
});
