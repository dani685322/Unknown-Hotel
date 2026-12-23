import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { SCARE_SECONDS, comesTo, joltOf } from '../src/entities/scareTiming.js';

test('whoever has reached you is there at once: one leap, and no waiting in the dark', () => {
  for (let time = 0, before = Infinity; time <= SCARE_SECONDS; time += 0.01) { const now = comesTo(time); assert.ok(now <= before && now >= 1 - 1e-9); before = now; }
  assert.ok(comesTo(0) < 3.5 && Math.abs(comesTo(0.2) - 1) < 1e-9);
  assert.ok(SCARE_SECONDS < 1, 'nobody waits long for the end page');
  for (const file of ['entities/LegacyEntitySystem.js', 'ui/hud.css']) assert.doesNotMatch(fs.readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8'), /is-waiting|WAITS|waitingView/);
});

test('it trembles less and less, and its light does not flash', () => {
  for (let time = 0, before = Infinity; time <= 1.2; time += 0.01) { const now = joltOf(time); assert.ok(now <= before && now >= 0 && now <= 0.05); before = now; }
});
