import assert from 'node:assert/strict';
import test from 'node:test';
import { CONCIERGE, conciergeStep } from '../src/entities/conciergeRules.js';
import { createSeededRng } from '../src/world/legacyRoomGeneration.js';

const LENGTH = 66;
/** Somebody walks through the corridor. `reaction` is how long they need to turn round after the bell. */
function walk({ seed = 1, reaction = 0.45, turnsRound = true, stands = false, fps = 60 }) {
  const roll = createSeededRng(seed);
  const state = {};
  const dt = 1 / fps;
  let depth = 0.6; let way = 1; let next = null; let hits = 0; let turns = 0; let lost = 0;
  const events = [];
  for (let time = 0; time < 180; time += dt) {
    if (next && time >= next.at) { way = next.way; next = null; }
    const held = state.mode === 'ahead' || state.mode === 'behind';
    const speed = stands && held ? 0 : held ? CONCIERGE.playerSpeed : 6.25;
    depth = Math.max(0.55, Math.min(LENGTH - 0.9, depth + way * speed * dt));
    const event = conciergeStep(state, dt, { depth, length: LENGTH, roll });
    if (event) events.push(event);
    if (event === 'touches') { hits += 1; next = null; way = 1; }
    if (event === 'turns') turns += 1;
    if (event === 'loses') { lost += 1; next = { at: time + 1, way: 1 }; } // it takes a moment to notice that he has gone
    if (event === 'bows') { way = 1; next = null; }
    if (turnsRound && (event === 'appears' || event === 'turns')) next = { at: time + reaction, way: state.mode === 'ahead' ? -1 : 1 };
    if (depth >= LENGTH - 0.95) return { time, hits, turns, lost, events, arrived: true };
  }
  return { time: 180, hits, turns, lost, events, arrived: false };
}

test('whoever turns round at the bell gets through untouched, in well under a minute', () => {
  for (let seed = 1; seed <= 300; seed++) {
    for (const reaction of [0.2, 0.25, 0.35, 0.45, 0.6, 0.9]) {
      const run = walk({ seed, reaction });
      assert.ok(run.arrived && run.hits === 0, `seed ${seed}, ${reaction} s to react: ${run.hits} hits after ${run.time.toFixed(0)} s, ${run.events}`);
      assert.ok(run.time < 60, `seed ${seed}: ${run.time.toFixed(0)} s`);
      assert.ok(run.lost <= 1, `seed ${seed}, ${reaction} s: sent back ${run.lost} times for being quick`);
    }
  }
});

test('he makes you turn at least four times', () => {
  const turns = Array.from({ length: 200 }, (_, i) => walk({ seed: i + 1 }).turns);
  assert.ok(Math.min(...turns) >= 4, `${Math.min(...turns)}`);
});

test('whoever ignores him or stands still is touched', () => {
  let ignored = 0; let stood = 0;
  for (let seed = 1; seed <= 100; seed++) {
    if (walk({ seed, turnsRound: false }).hits > 0) ignored += 1;
    if (walk({ seed, stands: true, turnsRound: false }).hits > 0) stood += 1;
  }
  assert.equal(ignored, 100);
  assert.equal(stood, 100);
});

test('it plays the same on slow and fast screens, and he never appears on top of you', () => {
  for (const fps of [15, 30, 144]) for (let seed = 1; seed <= 40; seed++) assert.equal(walk({ seed, fps }).hits, 0, `${fps} pictures a second, seed ${seed}`);
  const roll = createSeededRng(5);
  for (let depth = CONCIERGE.starts; depth < LENGTH - CONCIERGE.room; depth += 1) {
    const state = {};
    assert.equal(conciergeStep(state, 0.016, { depth, length: LENGTH, roll }), 'appears');
    assert.ok(Math.abs(state.at - depth) >= 8, `at ${depth}`);
  }
});

test('nobody is pushed out of the entrance', () => {
  const state = { mode: 'ahead', at: 12, time: 1, stays: 3 };
  assert.equal(conciergeStep(state, 0.016, { depth: 3, length: LENGTH, roll: () => 0.5 }), 'loses');
  assert.equal(state.mode, 'waiting');
});
