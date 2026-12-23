// Trying to break the Wake-Up Call: the places its own test does not sample, the shortest warning there is, slow pictures, a teammate who pulls it
// the wrong way, and a stop that reaches the leader late. Whoever goes for it must still press the stop before it rings.
import assert from 'node:assert/strict';
import test from 'node:test';
import { WAKEUP, createWakeup, mergeWakeup, pressStop, stepWakeup, wakeupAbout, wakeupAt, wakeupFits, wakeupHall, wakeupState } from '../src/entities/wakeupRules.js';
import { findPath, walkPath } from '../src/entities/pathing.js';
import { REACTION, WALK, WORST, cellOf, farthest, hallsOf, placeOf, walkingField } from './support/halls.mjs';

const halls = [1, 2].flatMap((floor) => hallsOf(floor, 3, (plan) => wakeupFits({ ...plan, floor })))
  .map((hall) => ({ ...hall, clock: wakeupHall({ ...hall, exitX: hall.exitX }, hall.built) }));

/** It finds `me` at once at door `start` (as after WAKEUP.waits seconds), and `me` goes for it a reaction later. `still` is a teammate who never moves. */
function chase(hall, { start, from, still = null, factor = WORST, fps = 20 }) {
  const state = createWakeup({ hall: hall.clock, seed: hall.seed, roomNum: hall.roomNum, factor, start });
  state.inside = WAKEUP.waits;
  const me = { id: 'me', x: from.x, z: from.z };
  const guests = still ? [me, { id: 'still', ...still }] : [me];
  let [react, path, plan, woke] = [Infinity, [], 0, false];
  for (let time = 0; time < 30 && wakeupAbout(state); time += 1 / fps) {
    const events = stepWakeup(state, 1 / fps, { guests: woke ? guests : [me] }); // the teammate is there from the moment it strikes seven
    if (events.includes('rings')) return { rang: true, state };
    if (events.includes('wakes')) { woke = true; react = time + REACTION; }
    if (time < react) continue;
    if (pressStop(state, me) === 'stopped') return { rang: false, state, spare: state.left };
    if (time >= plan) { path = findPath(hall.grid, me, wakeupAt(state)); plan = time + 0.25; }
    walkPath(me, path, WALK / fps);
  }
  return { rang: !['stopped', 'told'].includes(state.why), state, spare: state.left };
}

test('from the places farthest from every door of its round, at the shortest warning there is and at 20 pictures a second, the stop is pressed in time', (t) => {
  let [looked, least] = [0, Infinity];
  for (const hall of halls) for (let start = 0; start < hall.clock.doors.length; start++) {
    const door = hall.clock.doors[start];
    const field = walkingField(hall.grid, [cellOf(hall.grid, door)]);
    for (const cell of farthest(hall, field, 3)) {
      const from = placeOf(hall.grid, cell);
      const { rang, state, spare } = chase(hall, { start, from });
      assert.equal(rang, false, `from (${from.x.toFixed(1)}, ${from.z.toFixed(1)}), ${field[cell].toFixed(1)} m from door ${start} of ${hall.name}`);
      if (state.why === 'stopped') least = Math.min(least, spare);
      looked++;
    }
  }
  assert.ok(looked > 3500, `${looked}`);
  assert.ok(least > 0.5, `${least.toFixed(2)} s of its spring left at the latest stop`);
  t.diagnostic(`${looked} chases from the farthest places of ${halls.length} halls; at the latest stop ${least.toFixed(2)} s of its spring were left`);
});

test('a teammate who never moves, on the far side of it, pulls it away from the guest it found: that guest still gets there in time', () => {
  let looked = 0;
  for (const hall of halls.filter((_, i) => i % 3 === 0)) for (let start = 0; start < hall.clock.doors.length; start++) {
    const door = hall.clock.doors[start];
    const field = walkingField(hall.grid, [cellOf(hall.grid, door)]);
    const [far] = farthest(hall, field, 1);
    const from = placeOf(hall.grid, far);
    // The teammate stands close to the door, on the side away from the guest, so that the clock hops toward them and away from the guest.
    const side = hall.cells.map((cell) => placeOf(hall.grid, cell)).filter((spot) => Math.hypot(spot.x - door.x, spot.z - door.z) < 3 && Math.hypot(spot.x - from.x, spot.z - from.z) > Math.hypot(door.x - from.x, door.z - from.z));
    if (!side.length) continue;
    const { rang } = chase(hall, { start, from, still: side.at(-1) });
    assert.equal(rang, false, `${hall.name}, door ${start}`);
    looked++;
  }
  assert.ok(looked > 300, `${looked}`);
});

test('a stop pressed on a teammate\'s screen at the last moment of its spring reaches the leader 0.25 s late, and still counts', () => {
  const hall = halls[0];
  for (let k = 0; k < 20; k++) {
    const [leader, other] = [0, 1].map(() => createWakeup({ hall: hall.clock, seed: k, roomNum: hall.roomNum, factor: WORST }));
    const near = placeOf(hall.grid, hall.cells[Math.floor(hall.cells.length / 2)]);
    const me = { id: 'b', ...near };
    leader.inside = WAKEUP.waits;
    while (!stepWakeup(leader, 1 / 60, { guests: [me] }).includes('wakes'));
    let wordAt = 0.25; // the leader's word that it strikes seven takes 0.25 s to the teammate
    let [pressed, sent] = [null, null];
    for (let time = 0; time < 12 && wakeupAbout(leader); time += 1 / 60) {
      const said = stepWakeup(leader, 1 / 60, { guests: [me] });
      if (said.includes('bursts')) break;
      if (time >= wordAt && wordAt >= 0) { mergeWakeup(other, wakeupState(leader), true); wordAt = -1; } // she hears of it with the leader's clock 0.25 s behind
      if (wordAt < 0) stepWakeup(other, 1 / 60, { leads: false });
      if (!pressed && wordAt < 0 && other.mode === 'comes' && other.left < 0.05) { // at the very end of the spring on her own screen
        Object.assign(me, wakeupAt(other));
        pressed = pressStop(other, me);
        sent = { at: time + 0.25, state: JSON.parse(JSON.stringify(wakeupState(other))) };
      }
      if (sent && time >= sent.at) { assert.ok(mergeWakeup(leader, sent.state)); sent = null; }
    }
    assert.equal(pressed, 'stopped', `run ${k}`);
    assert.equal(leader.why, 'stopped', `run ${k}: the house never heard it`);
  }
});
