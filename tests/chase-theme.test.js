// Our own chase theme is made by code, a bar at a time, and plays round and round.
import test from 'node:test';
import assert from 'node:assert/strict';
import { BAR, BARS, chaseTheme, chaseThemeMaking } from '../src/audio/chaseTheme.js';
import { hotelSounds } from '../src/audio/hotelSounds.js';

const rate = 8000;

test('the theme is the same every time, never louder than full, and ends where it begins', () => {
  const samples = chaseTheme(rate);
  assert.equal(samples.length, Math.round(BARS * BAR * rate));
  assert.ok(samples.every((value) => Math.abs(value) <= 1));
  assert.ok(Math.abs(samples[0] - samples.at(-1)) < 0.3, 'no click where it goes round');
  assert.deepEqual(chaseTheme(rate).slice(0, 2000), samples.slice(0, 2000));
});

test('it is made in one step for every bar', () => {
  const steps = chaseThemeMaking(rate);
  let count = 0;
  let step = steps.next();
  while (!step.done) { count += 1; step = steps.next(); }
  assert.equal(count, BARS);
  assert.ok(step.value.length > 0);
});

test('the chase plays the theme once it is ready, and the plain beat until then', () => {
  const written = [];
  const ctx = new Proxy({}, { get: () => () => { written.push(1); return new Proxy({ connect: (to) => to, frequency: { setValueAtTime() {}, exponentialRampToValueAtTime() {}, linearRampToValueAtTime() {} }, gain: { setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {} }, detune: {}, Q: {}, start() {}, stop() {}, getChannelData: () => new Float32Array(48000), sampleRate: 48000 }, { get: (target, key) => (key in target ? target[key] : () => {}) }); } });
  const sound = { ...hotelSounds, ctx, themeSource: {} };
  assert.ok(sound.writeBar(ctx, {}, 0, 'chase', 0) > 0);
  assert.equal(written.length, 0, 'the theme is playing, so no beat is written on top');
});
