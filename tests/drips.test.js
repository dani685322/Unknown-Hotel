import assert from 'node:assert/strict';
import test from 'node:test';
import { DRIP, dripSpots, dripStep } from '../src/entities/dripRules.js';
import { planHallway } from '../src/world/hallway.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { createRoomPlan, createSeededRng } from '../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../src/world/floors.js';

/** Lets one live while `away(time)` says how far you are. Returns everything that happened. */
function live(away, seconds = 8, pressing = 0) {
  const state = {}; const news = [];
  for (let time = 0; time < seconds; time += 1 / 60) {
    const what = dripStep(state, 1 / 60, { away: away(time, state) });
    if (what) news.push(what);
    if (state.mode === 'cling' && pressing && Math.floor(time * pressing) !== Math.floor((time - 1 / 60) * pressing)) state.time += DRIP.tear;
  }
  return { news, state };
}

/** Somebody who comes from far away and passes `beside` metres next to the spot at a steady speed. */
const passing = (speed, beside = 0) => live((time) => Math.hypot(6 - speed * time, beside)).news;

test('the Drip misses everybody who walks round it, sneaks or runs, and catches who simply walks on', () => {
  assert.deepEqual(live(() => DRIP.radius + 0.05).news, []);
  assert.ok(passing(6.25).includes('caught'), 'walking');
  assert.ok(passing(5).includes('caught'), 'out of breath');
  for (const [speed, beside, who] of [[6.25, 1.1, 'walking round it'], [3.25, 0, 'crouching'], [8.8, 0, 'sprinting']]) assert.ok(passing(speed, beside).includes('missed'), who);
});

test('it twitches first: whoever stops then is missed', () => {
  const stops = (time) => Math.max(1.6, 6 - 6.25 * time); // sees it twitch and stands still half a second later
  assert.deepEqual(live(stops).news, ['noticed', 'falls', 'missed', 'gone']);
  assert.deepEqual(live(() => 0.2).news, ['noticed', 'falls', 'caught', 'released', 'gone']);
});

test('pressing E gets it off much sooner', () => {
  const clings = (pressing) => { let time = 0; live((now, state) => { if (state.mode === 'cling') time += 1 / 60; return 0; }, 8, pressing); return time; };
  assert.ok(clings(0) > 3.2 && clings(5) < 1.3, `${clings(0)} and ${clings(5)}`);
});

test('they hang over the ways of some halls, the same for everyone, and always with a way round', () => {
  let halls = 0; let hung = 0; let all = 0;
  for (let n = 1; n <= 12; n++) {
    const seed = seedForFloor(n * 97, 2);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      if (!['standard', 'dark', 'locked', 'dupe'].includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed);
      const hall = planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] });
      const input = { ...hall, width: plan.width, length: plan.length, entranceX, exitX };
      const spots = dripSpots(input, createSeededRng(seed + roomNum));
      assert.deepEqual(spots, dripSpots(input, createSeededRng(seed + roomNum)));
      halls++; hung += spots.length ? 1 : 0; all += spots.length;
      for (const { x, z } of spots) {
        assert.ok(z < -4.4 && z > -plan.length + 4.4, 'not at a door');
        hall.wardrobes.forEach((spot) => assert.ok(Math.hypot(spot.x - Math.sign(spot.x) * 1.4 - x, spot.z - z) >= 1.6, 'not where people run to'));
      }
    }
  }
  assert.ok(hung / halls > 0.2 && hung / halls < 0.4, `in ${Math.round((hung / halls) * 100)}% of the halls`);
  assert.ok(all / hung > 1.3);
});
