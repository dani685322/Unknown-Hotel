import test from 'node:test';
import assert from 'node:assert/strict';
import { dubAfter, heartSound } from '../src/audio/heartbeat.js';

test('the two sounds of the heart are clean, short and end in silence', () => {
  for (const kind of ['lub', 'dub']) {
    const samples = heartSound(kind, 22050);
    assert.ok(samples.length > 22050 * 0.15 && samples.length < 22050 * 0.3, kind);
    assert.ok(samples.every((value) => Math.abs(value) <= 1), 'never louder than full');
    assert.ok(Math.max(...samples.map(Math.abs)) > 0.7, 'loud enough to hear');
    assert.equal(Math.abs(samples.at(-1)), 0, 'no click at the end');
    assert.ok(Math.abs(samples[0]) < 0.05, 'no click at the start');
  }
});

test('the faster the heart, the closer the second sound follows', () => {
  assert.ok(dubAfter(1.15) > dubAfter(0.34));
  assert.ok(dubAfter(0.34) < 0.34 / 2 && dubAfter(5) === 0.29);
});
