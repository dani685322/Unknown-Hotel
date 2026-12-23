import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { CALLS, CALL_WORDS, callStep, createRound, exitOpen, guestDoors, looksAlike, mergeRound, pickCall, readRound, roundState, standsAt } from '../src/entities/callRules.js';

const layout = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/longhall-layout.json', import.meta.url), 'utf8'));
const { length } = layout.size;
const SIDE = 2.2; // nobody gets nearer to the walls

/** Walks somebody to a place, in a straight line: the corridor is empty. Returns whether they are there. */
function go(one, to, metres, near = 0) {
  const [dx, dz] = [to.x - one.x, to.z - one.z];
  const gap = Math.hypot(dx, dz);
  if (gap <= near) return true;
  const step = Math.min(metres, gap);
  one.x = Math.max(-SIDE, Math.min(SIDE, one.x + (dx / gap) * step));
  one.z = Math.max(0.4 - length, Math.min(-0.4, one.z + (dz / gap) * step));
  if (Math.abs(dz) > 0.5) one.look = Math.sign(dz);
  return false;
}

const comesPast = ({ z }, near, far) => (near.spot.z - z) * (far.spot.z - z) > 0 && Math.abs(near.spot.z - z) < Math.abs(far.spot.z - z);

/**
 * Plays the whole round. `how`: 'reads' runs to the wrong lamp first and reads its number there, unless the right one is on the way to it;
 * 'knows' goes to the right door at once; 'stands' does nothing; 'nearest' and 'farthest' run to one lamp and stay there, whatever its number is.
 */
function night({ seed = 1, guests = [{}], fps = 60, seconds = 120 }) {
  const hall = guestDoors(layout, seed);
  const round = createRound();
  const people = guests.map(({ how = 'reads', speed = 6.25, react = 0.6, z = -0.6, x = 0 }, i) => ({ id: `p${i}`, how, speed, react, x, z, look: -1, wait: 0, plan: null, hits: 0, right: 0, hitTimes: [] }));
  const calls = []; let again = 0;
  const dt = 1 / fps;
  let time = 0;
  for (; time < seconds && !exitOpen(round); time += dt) {
    for (const one of people) {
      if (one.how === 'stands' && -one.z >= CALLS.starts + 1) continue;
      if (!one.plan) { go(one, { x: 0, z: 1 - length }, one.speed * dt); continue; } // strolls toward the exit between two calls
      if (one.wait > 0) { one.wait -= dt; continue; }
      const next = one.plan[0];
      if (go(one, next.spot, one.speed * dt, one.plan.length > 1 ? CALLS.reach : 0.2) && one.plan.length > 1) { one.plan.shift(); one.wait = 0.3; } // reads the plate
    }
    for (const event of callStep(hall, round, dt, { people })) {
      if (event.type === 'calls') {
        calls.push({ ...event, from: people.map(({ x, z, look }) => ({ x, z, look })), level: round.answered });
        const [right, wrong] = [hall.doors[event.door], hall.doors[event.other]];
        for (const one of people) {
          const far = ({ spot }) => Math.hypot(spot.x - one.x, spot.z - one.z);
          const lamps = [right, wrong].filter(Boolean).sort((a, b) => (far(a) - far(b)) * (one.how === 'farthest' ? -1 : 1));
          one.plan = ['nearest', 'farthest'].includes(one.how) ? [lamps[0]] : one.how === 'reads' && wrong && !comesPast(one, right, wrong) ? [wrong, right] : [right];
          one.wait = one.react + ((one.plan[0].spot.z - one.z) * one.look < 0 ? 0.4 : 0); // and turns round, if it is behind them
        }
      } else if (event.type === 'again') again += 1;
      else if (event.id) {
        const one = people.find(({ id }) => id === event.id);
        if (event.type === 'right') one.right += 1; else { one.hits += 1; one.hitTimes.push(time); }
        one.plan = null;
      }
    }
  }
  return { hall, round, people, calls, again, time };
}

test('44 guest doors, 22 on each side, with a number of its own for every one', () => {
  for (let seed = 1; seed <= 200; seed++) {
    const { doors } = guestDoors(layout, seed);
    assert.equal(doors.length, 44);
    assert.equal(new Set(doors.map(({ number }) => number)).size, 44);
    assert.ok(doors.every(({ number }) => number >= 1 && number <= 99));
    for (const side of [-1, 1]) {
      const row = doors.filter((door) => door.side === side);
      assert.equal(row.length, 22);
      row.slice(1).forEach((door, i) => assert.equal(door.number, row[i].number + 2, 'they rise toward the exit, odd on one side and even on the other'));
      row.slice(1).forEach((door, i) => assert.ok(row[i].z - door.z > 2 * CALLS.reach, 'nobody stands at two doors at once'));
    }
    assert.deepEqual(doors, guestDoors(layout, seed).doors, 'the same for every player');
  }
  assert.ok(new Set(Array.from({ length: 60 }, (_, seed) => guestDoors(layout, seed).doors[0].number)).size > 15, 'and other numbers every night');
});

test('there is room to stand at every door', () => {
  for (const { spot, x } of guestDoors(layout, 3).doors) {
    assert.ok(Math.abs(spot.x) <= SIDE && spot.z < -0.7 && spot.z > 0.7 - length, `${spot.x}, ${spot.z}`);
    assert.ok(!layout.colliders.some((box) => spot.x > box.minX - 0.38 && spot.x < box.maxX + 0.38 && spot.z > box.minZ - 0.38 && spot.z < box.maxZ + 0.38));
    assert.ok(Math.abs(x) - SIDE > CALLS.reach, 'the door itself lies too deep in the wall to measure from there');
  }
});

test('a walker gets to all four doors in time, even by way of the wrong lamp', () => {
  for (let seed = 1; seed <= 300; seed++) {
    for (const how of ['reads', 'knows']) {
      const { people: [me], calls, time, round } = night({ seed, guests: [{ how }] });
      assert.ok(exitOpen(round) && me.hits === 0 && me.right === 4, `seed ${seed}, ${how}: ${me.hits} hits, ${me.right} right`);
      assert.equal(calls.length, 4);
      assert.ok(time < 45, `${time.toFixed(0)} s`);
    }
  }
});

test('whoever is out of breath, or meets him at the far end, still gets there', () => {
  for (let seed = 1; seed <= 150; seed++) {
    assert.equal(night({ seed, guests: [{ how: 'knows', speed: 5 }] }).people[0].hits, 0, `tired, seed ${seed}`);
    for (const z of [-20, -33, -50, 0.5 - length]) assert.equal(night({ seed, guests: [{ z }] }).people[0].hits, 0, `from ${z}, seed ${seed}`);
  }
});

test('whoever stands still is hit every time and never gets out', () => {
  for (let seed = 1; seed <= 100; seed++) {
    const { people: [me], round, again } = night({ seed, guests: [{ how: 'stands' }], seconds: 60 });
    assert.ok(me.right === 0 && !exitOpen(round) && round.answered === 0 && again === me.hits);
    assert.ok(me.hits * CALLS.damage >= 100 && me.hitTimes[2] < 40, 'three calls are more than anybody can take');
  }
});

test('running to the nearest lamp, or always to the farthest, goes wrong sooner or later: you have to read', () => {
  for (const how of ['nearest', 'farthest']) {
    const hits = Array.from({ length: 200 }, (_, i) => night({ seed: i + 1, guests: [{ how }] }).people[0].hits);
    const share = hits.filter(Boolean).length / hits.length;
    assert.ok(share > 0.6, `${how}: hit in ${share} of all nights`);
  }
});

test('the lamps: one, one, two, two; the second never has his number, nor one that looks like it', () => {
  let nearerFirst = 0; let pairs = 0;
  for (let seed = 1; seed <= 300; seed++) {
    const { calls, hall } = night({ seed });
    calls.forEach(({ door, other, number, from: [me], seconds, level }, i) => {
      assert.equal(level, i);
      const away = Math.hypot(me.x - hall.doors[door].spot.x, me.z - hall.doors[door].spot.z);
      assert.ok(away >= CALLS.near && away <= CALLS.far[i], `${away.toFixed(1)} m in call ${i + 1}`);
      assert.ok(seconds >= CALLS.seconds[i] && seconds <= CALLS.seconds[i] + CALLS.turns, `${seconds} s in call ${i + 1}`);
      assert.equal(other === null, i < 2, `seed ${seed}, call ${i + 1}`);
      if (other === null) return;
      const [right, wrong] = [hall.doors[door], hall.doors[other]];
      assert.ok(right.number === number && !looksAlike(wrong.number, number));
      assert.ok(Math.hypot(right.spot.x - wrong.spot.x, right.spot.z - wrong.spot.z) > 2 * CALLS.reach, 'nobody stands at both');
      pairs += 1;
      const toWrong = Math.hypot(wrong.spot.x - me.x, wrong.spot.z - me.z);
      assert.ok(toWrong >= CALLS.near - 1 && toWrong <= CALLS.far[i] + 3, `the distance does not give it away: ${toWrong.toFixed(1)} m`);
      if (toWrong < away) nearerFirst += 1;
    });
  }
  assert.ok(nearerFirst / pairs > 0.4 && nearerFirst / pairs < 0.65, `the wrong lamp is the nearer one in ${Math.round((nearerFirst / pairs) * 100)} of 100 calls`);
  assert.ok(looksAlike(36, 63) && looksAlike(6, 60) && !looksAlike(36, 38));
});

test('from every place in the corridor there is a door to call, and a second one for the late calls', () => {
  const hall = guestDoors(layout, 9);
  for (let z = -CALLS.starts; z > 0.5 - length; z -= 0.5) for (const x of [-SIDE, 0, SIDE]) for (const look of [-1, 1]) for (let level = 0; level < 4; level++) {
    const { door, other, seconds } = pickCall(hall, 5, level, [{ id: 'me', x, z, look }]);
    const { spot } = hall.doors[door];
    const away = Math.hypot(spot.x - x, spot.z - z);
    assert.ok(away >= CALLS.near && away <= CALLS.far[level] && (level < 2 || other !== null), `at ${x}, ${z}, call ${level + 1}`);
    assert.ok(0.6 + (away - CALLS.reach) / 6.25 < seconds - 0.3, 'with some time to spare');
  }
});

test('a party runs to the same door, and nobody is too far away for it', () => {
  for (let seed = 1; seed <= 150; seed++) {
    const together = night({ seed, guests: [{}, { react: 0.5, x: 1 }, { react: 0.7, x: -1, z: -0.4 }] });
    assert.ok(together.people.every(({ hits, right }) => hits === 0 && right === 4), `seed ${seed}`);
    const apart = night({ seed, guests: [{ how: 'knows', z: -9 }, { how: 'knows', z: -30 }, { how: 'knows', z: -62 }] });
    assert.ok(apart.people.every(({ hits }) => hits === 0), `spread out, seed ${seed}: ${apart.people.map(({ hits }) => hits)}`);
  }
  const { people: [good, lazy], round } = night({ seed: 4, guests: [{}, { how: 'stands' }] });
  assert.ok(exitOpen(round) && good.hits === 0 && lazy.hits >= 3, 'one who answers is enough for the door, but everybody is judged alone');
});

test('nobody is judged who was not there when he called', () => {
  const hall = guestDoors(layout, 2);
  const round = createRound();
  const me = { id: 'me', x: 0, z: -10, look: -1 };
  assert.deepEqual(callStep(hall, round, 0.1, { people: [{ ...me, z: -5 }] }), [], 'he waits until you are really inside');
  const [{ type, door }] = callStep(hall, round, 0.1, { people: [me] });
  assert.equal(type, 'calls');
  const late = { id: 'late', x: 0, z: -1 };
  const events = callStep(hall, round, 20, { people: [{ ...me, ...hall.doors[door].spot }, late, { id: 'down', x: 0, z: -9, out: true }] });
  assert.deepEqual(events, [{ type: 'right', id: 'me' }]);
  // Leaving the corridor saves you from him, but his round does not go on without you.
  for (let i = 0; i < 40; i++) callStep(hall, round, 1, { people: [{ ...me, z: 3 }] });
  assert.deepEqual([round.mode, round.answered, round.n], ['waits', 1, 1]);
});

test('whoever waits at one of the first doors is called again', () => {
  const hall = guestDoors(layout, 2);
  const round = createRound();
  const me = { id: 'me', x: 0, z: -10, look: -1 };
  callStep(hall, round, 0.1, { people: [me] });
  callStep(hall, round, 20, { people: [me] });
  const events = callStep(hall, round, CALLS.rests, { people: [{ ...me, z: -1.6 }] });
  assert.deepEqual([events[0]?.type, round.n], ['calls', 2]);
});

test('it plays the same on slow and fast computers', () => {
  for (const fps of [10, 30, 144]) for (let seed = 1; seed <= 40; seed++) assert.equal(night({ seed, fps }).people[0].hits, 0, `${fps} pictures a second, seed ${seed}`);
});

test('the others hear the same call, are judged by their own clock, and take over when the leader leaves', () => {
  const hall = guestDoors(layout, 11);
  const [leader, other] = [createRound(), createRound()];
  const wire = () => JSON.parse(JSON.stringify(roundState(leader)));
  const people = [{ id: 'a', x: 0, z: -12, look: -1 }, { id: 'b', x: 1, z: -11, look: -1 }];
  for (let call = 1; call <= 4; call++) {
    let told = [];
    while (!told.length) told = callStep(hall, leader, 0.1, { people });
    assert.deepEqual(callStep(hall, other, 0.1, { people, leads: false }), [], 'only the leader picks a door');
    assert.deepEqual(mergeRound(hall, other, wire()), told);
    assert.deepEqual(mergeRound(hall, other, wire()), [], 'a message that comes twice is one call');
    people.forEach((one) => Object.assign(one, hall.doors[leader.door].spot));
    const verdict = callStep(hall, leader, leader.left, { people });
    assert.ok(verdict.some(({ type, id }) => type === 'right' && id === 'b'));
    mergeRound(hall, other, wire()); // the leader's clock was a little ahead
    assert.equal(other.mode, 'calls');
    const own = callStep(hall, other, other.left, { people, leads: false });
    assert.ok(own.some(({ type, id }) => type === 'right' && id === 'b'));
    assert.equal(other.answered, call);
    assert.equal(exitOpen(other), call === 4);
  }
  const heir = createRound();
  const first = createRound();
  callStep(hall, first, 0.1, { people });
  mergeRound(hall, heir, roundState(first));
  callStep(hall, heir, 20, { people, leads: false });
  callStep(hall, heir, 5, { people, leads: false });
  assert.equal(heir.n, 1);
  assert.equal(callStep(hall, heir, 0.1, { people, leads: true })[0].type, 'calls', 'the next one goes on with the round');
});

test('nonsense from the network changes nothing', () => {
  const hall = guestDoors(layout, 1);
  const round = createRound();
  callStep(hall, round, 0.1, { people: [{ id: 'me', x: 0, z: -12, look: -1 }] });
  const good = roundState(round);
  assert.deepEqual(readRound(hall, good), good);
  const before = JSON.stringify(round);
  for (const bad of [null, 4, {}, { ...good, mode: 'dances' }, { ...good, n: 2, door: 44 }, { ...good, n: 2, door: 1.5 }, { ...good, n: 2, other: good.door }, { ...good, n: -1 }, { ...good, n: 2, left: Infinity }, { ...good, n: 2, left: 50 }, { ...good, n: 2, answered: 9 }, { ...good, n: 9, mode: 'done', answered: 1 }, { ...good, n: 0 }]) {
    assert.deepEqual(mergeRound(hall, round, bad), []);
    assert.equal(JSON.stringify(round), before);
  }
  assert.deepEqual(readRound(hall, { ...good, who: ['me', 5, '', 'x'.repeat(41)] }).who, ['me']);
  assert.equal(standsAt(hall, null, { x: 0, z: 0 }), false);
  const fresh = createRound();
  const [call] = callStep(hall, fresh, 0.1, { people: [{ id: 'me', x: 0, z: -12, look: -1 }, { id: 'odd', x: Number.NaN, z: -12 }] });
  assert.deepEqual([call.seconds >= CALLS.seconds[0], fresh.who], [true, ['me']], 'a guest without a place would have ended the call at once, for everybody');
});

test('every line can be shown', () => {
  assert.equal(CALL_WORDS.call(27), '“Number 27, if you please.”');
  for (const [name, line] of Object.entries(CALL_WORDS)) if (typeof line === 'string') assert.ok(line.length > 3 && line.length < 110, name);
});
