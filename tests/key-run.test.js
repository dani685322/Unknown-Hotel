// The Key Run of Doors 040 to 048, as pure rules (entities/keyRun.js).
import assert from 'node:assert/strict';
import test from 'node:test';
import { KEY_RUN, barricades, createKeyRun, isRunning, keyRunRoom, keyRunRoute, stepKeyRun, throwBackKeyRun, wakeKeyRun } from '../src/entities/keyRun.js';
import { distanceAlong, placeAlong } from '../src/entities/chase.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { planHallway } from '../src/world/hallway.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';

const halls = [0, 1, 2, 3].map((i) => ({ originZ: -1000 - 32.5 * i, length: 32.5, width: 10.5 }));
const route = keyRunRoute(halls);
const START = distanceAlong(route, { x: 0, z: halls[0].originZ - 32.5 / 2 });

test('corridors from 040, bare halls from 045, the Key Office at 049, and nothing else', () => {
  assert.deepEqual([39, 40, 44, 45, 48, 49, 50].map((n) => keyRunRoom(n)?.roomType ?? null), [null, 'standard', 'standard', 'keyrun', 'keyrun', 'keyoffice', null]);
});

test('the way weaves round every pile of luggage and through every door', () => {
  for (const hall of halls) {
    for (const pile of barricades(hall.length, hall.width)) {
      const z = hall.originZ + pile.z;
      const at = placeAlong(route, distanceAlong(route, { x: 0, z }, null));
      for (let along = 0; along <= route.total; along += 0.25) {
        const p = placeAlong(route, along);
        if (Math.abs(p.z - z) < 0.6) assert.ok(p.x < pile.minX - 0.5 || p.x > pile.maxX + 0.5, `through the luggage at z ${z.toFixed(1)}, x ${p.x.toFixed(2)}`);
      }
      assert.ok(at);
    }
  }
  assert.equal(route.doors.length, 4);
  assert.ok(route.doors.every((along, i) => i === 0 || along > route.doors[i - 1] + 25));
  assert.ok(route.total > 130 && route.total < 145, `${route.total}`);
});

test('every room of the run is built as a hall of its own, with a way from door to door round the luggage', () => {
  for (const seed of [1, 1203, 4242]) {
    for (let roomNum = KEY_RUN.from; roomNum <= KEY_RUN.last; roomNum++) {
      const plan = createRoomPlan(roomNum, seed);
      const hall = planHallway({ ...plan, seed, entranceX: 0, exitDoors: [0] });
      assert.equal(plan.roomType, roomNum < KEY_RUN.wakes ? 'standard' : 'keyrun');
      if (plan.roomType !== 'keyrun') continue;
      assert.deepEqual([hall.wardrobes, hall.dressers, hall.hanging.length], [[], [], 2]);
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width: plan.width, length: plan.length, colliders: hall.colliders }, 0.4);
      const end = findPath(grid, { x: 0, z: -1.2 }, { x: 0, z: -plan.length + 1.2 }).at(-1);
      assert.ok(Math.hypot(end.x, end.z + plan.length - 1.2) < 1.5, `Door ${roomNum} of seed ${seed} can be crossed`);
    }
  }
});

/** Somebody running the way at `speed` m/s, who stops for `stop` seconds once, `at` seconds after the Latchkey wakes. */
function play({ speed = 8.8, react = 0.4, stop = 0, at = 6, fps = 60 } = {}) {
  const run = createKeyRun();
  assert.ok(wakeKeyRun(run, START - KEY_RUN.behind));
  const me = { along: START, out: false, through: false };
  let time = 0; let closest = Infinity; const events = [];
  while (time < 60 && isRunning(run)) {
    time += 1 / fps;
    const control = time > KEY_RUN.gathers + react && !(time > at && time < at + stop);
    if (control) me.along = Math.min(route.total, me.along + speed / fps);
    me.through = me.along >= route.doors.at(-1) + 0.3;
    for (const event of stepKeyRun(run, route, 1 / fps, me)) { events.push(event); if (event === 'catches') me.out = true; }
    if (run.phase !== 'gathers' && !me.out && !me.through) closest = Math.min(closest, me.along - run.along);
  }
  return { run, me, events, time, closest };
}

test('he runs at nine tenths of your sprint: running gets you to the Key Office, walking does not, nor does a long stop', () => {
  assert.equal(KEY_RUN.speed, 0.9 * 8.8);
  for (const how of [{}, { speed: 8.2 }, { stop: 1.2 }, { fps: 10 }]) {
    const { me, events } = play(how);
    assert.ok(me.through && events.at(-1) === 'ends' && !events.includes('catches'), JSON.stringify(how));
  }
  assert.ok(play().closest > 8, 'a clean run stays well ahead');
  for (const how of [{ speed: 6.25 }, { stop: 2.6 }]) assert.ok(play(how).events.includes('catches'), JSON.stringify(how));
  assert.ok(play().time < 22, 'the whole chase is short');
});

test('he builds up without hurting, and your sign throws him back', () => {
  const run = createKeyRun();
  wakeKeyRun(run, 5);
  assert.equal(wakeKeyRun(run, 5), false, 'only once');
  assert.deepEqual(stepKeyRun(run, route, 3, { along: 5 }), [], 'nobody is hurt while the keys gather');
  assert.equal(run.phase, 'gathers');
  const before = { ...createKeyRun(), phase: 'rolls', along: 40 };
  throwBackKeyRun(before);
  assert.deepEqual([before.along, before.phase], [28, 'rattles']);
});

test('whoever slips back past him is not caught from across the hotel: he turns round and comes after them', () => {
  const run = createKeyRun();
  wakeKeyRun(run, 20);
  const me = { along: 0, away: 25, out: false, through: false };
  const events = [];
  for (let t = 0; t < 8; t += 1 / 60) events.push(...stepKeyRun(run, route, 1 / 60, me));
  assert.ok(!events.includes('catches'), 'he is still too far away');
  assert.ok(run.along <= KEY_RUN.reach, 'and has come back to the door of 045');
  me.away = 3;
  assert.ok(stepKeyRun(run, route, 1 / 60, me).includes('catches'), 'within reach at the door');
});
