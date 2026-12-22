import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { DUPE, HIDE, hideClock } from '../src/entities/smallOnes.js';

const seconds = (file, clip) => {
  const bytes = fs.readFileSync(new URL(`../src/assets/creatures/${file}.glb`, import.meta.url));
  const { animations, accessors } = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  const found = animations.find(({ name }) => name === clip);
  assert.ok(found, `${file} has no clip ${clip}`);
  return Math.max(...found.samplers.map(({ input }) => accessors[input].max[0]));
};

test('hiding from Rush, Ambush or Gloam is safe to the end, but nobody may live in a wardrobe', () => {
  let time = 0;
  for (let i = 0; i < 60 * 20; i++) time = hideClock(time, 1 / 60, true);
  assert.ok(time < HIDE.creeps, 'Hide does not even stir');
  let after = 0;
  while (time < HIDE.throwsOut) { time = hideClock(time, 1 / 60, false); after += 1 / 60; }
  assert.ok(after > 4.5 && after < 6, `${after.toFixed(1)} seconds to climb out once it is quiet`);
});

test('the scenes of the small ones fit their movements', () => {
  assert.ok(Math.abs(seconds('dupe', 'bite') - 0.8) < 0.06);
  assert.ok(DUPE.retreats + seconds('dupe', 'retreat') <= DUPE.ends + 0.05, 'gone before the door is shut');
  assert.ok(HIDE.creeps + seconds('hide', 'creep') <= HIDE.shoves + 0.05);
  assert.ok(HIDE.shoves + seconds('hide', 'shove') <= HIDE.throwsOut + 0.1);
  ['sit', 'jump', 'hang', 'drop'].forEach((clip) => assert.ok(seconds('timothy', clip) > 0.3));
});
