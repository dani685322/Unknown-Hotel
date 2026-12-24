import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import test from 'node:test';
import { chooseEntityEncounter, createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { planHallway } from '../src/world/hallway.js';
import { newWing, wingOf } from '../src/world/wings.js';
import { castOf, doorName, sceneOf } from '../src/world/floors.js';

// Saved runs and party guests rebuild the building from the seed: once published, these floors must never change (or BUILDING in src/data/rebuilt.js goes up). The fields are listed by hand, so that new ones may be added.
const ROOM = ['roomNum', 'roomType', 'width', 'length', 'originZ', 'endZ', 'entranceX', 'exitX', 'sealed'];
const PLAN = ['roomNum', 'roomType', 'width', 'length', 'height', 'variation', 'floor', 'kit', 'gate', 'secret', 'clock'];
const HALL = ['placements', 'props', 'colliders', 'wardrobes', 'dressers', 'lamps', 'nooks', 'numbers', 'lever', 'niche', 'clock', 'hanging', 'runner', 'height'];
const pick = (object, names) => JSON.stringify(names.map((name) => object[name] ?? null));

export function fingerprint(base, seeds = 25) {
  const hash = crypto.createHash('sha1');
  let halls = 0;
  for (let n = 1; n <= seeds; n++) {
    const seed = base + n * 131;
    for (const room of layOutHotel(seed)) {
      const plan = createRoomPlan(room.roomNum, seed);
      hash.update(pick(room, ROOM)).update(pick(plan, PLAN)).update(String(plan.rng()));
      hash.update([wingOf(room.roomNum, seed), newWing(room.roomNum, seed), doorName(room.roomNum, seed), sceneOf(room.roomType, seed), castOf('rush', seed), castOf('figure', seed)].join());
      for (const ago of [3, 5, 9]) hash.update(String(chooseEntityEncounter({ roomType: plan.roomType, variation: plan.variation, roomNum: room.roomNum, sessionSeed: seed, lastEntityRoom: room.roomNum - ago })));
      if (!['standard', 'dark', 'locked', 'dupe'].includes(room.roomType)) continue;
      halls++;
      hash.update(pick(planHallway({ ...plan, seed, entranceX: room.entranceX, exitDoors: room.roomType === 'dupe' ? [-2.4, 2.4] : [room.exitX] }), HALL));
    }
  }
  return `${halls} halls ${hash.digest('hex')}`;
}

test('the hotel, the Cellars and the Back Stairs are exactly the buildings they were when they were published', () => {
  assert.deepEqual([0, 1, 2].map((floor) => fingerprint(floor * 2 ** 32)), [
    '1904 halls 75998cfd9afebb603d044ec2537725ce17f64c9c',
    '2125 halls 6d41a6af0d7f9785d821e984b2342da3e0883191',
    '825 halls 32fcc194f877a61be85c65ed113101ffce08a8bb',
  ]); // The hotel and the Cellars were recorded again on purpose: 1.2.0.0 gives the hotel 100 doors and the Cellars 100 doors under it (BUILD 1201, BUILDING 3). The Back Stairs of 36 doors are as they were.
  // The hotel once more, before 1.2.0.0 was published: Door 100 is the Power House with the fuse box (22 x 28) instead of the lobby with the switchboard (24 x 26). Nothing else changed.
  // And again with the four newcomers (BUILD 1202): only who comes behind some doors changed, not one hall, so BUILDING stays 3 and saved runs go on. The Back Stairs keep theirs.
  // The hotel once more on December 23: Doors 040 to 049 are the Run Chase and its Key Office, the library moved to Door 050 and the Concierge's corridor to 085 (BUILD 1205, BUILDING 4).
});
